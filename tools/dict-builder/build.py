#!/usr/bin/env python3
"""Reproducible Fusion dictionary builder and release-index validator."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

import convert

HERE = Path(__file__).resolve().parent
VALID_CATEGORIES = ("general", "proper_noun")
LIBIME_DICT_HEADER_LEN = 8
ZSTD_MAGIC = b"\x28\xb5\x2f\xfd"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def download(url: str, path: Path) -> None:
    with urlopen(Request(url, headers={"User-Agent": "fcitx5-moqi-dict-builder"})) as src, path.open("wb") as dst:
        shutil.copyfileobj(src, dst)


def run(*args: str, cwd: Path | None = None, output: Path | None = None, env: dict[str, str] | None = None) -> str:
    if output:
        with output.open("w", encoding="utf-8") as stream:
            subprocess.run(args, cwd=cwd, env=env, check=True, stdout=stream, stderr=subprocess.STDOUT, text=True)
        return output.read_text(encoding="utf-8")
    return subprocess.check_output(args, cwd=cwd, env=env, text=True).strip()


def check_conversion(log: str, expected: dict, name: str) -> None:
    fields = dict(item.split("=") for item in log.strip().split() if "=" in item)
    for key in ("accepted", "rejected", "duplicates"):
        if int(fields.get(key, -1)) != expected[key]:
            raise RuntimeError(f"{name} {key} count changed: {fields.get(key)} != {expected[key]}")


def check_expected(value: int, expected: dict, key: str, name: str) -> None:
    if key in expected and value != expected[key]:
        raise RuntimeError(f"{name} {key} count changed: {value} != {expected[key]}")


def consumed_source(root: Path, top: str) -> tuple[str, list[dict]]:
    files = sorted(convert.rime_tree_files(root, Path(top)), key=lambda path: str(path.relative_to(root)))
    digest = hashlib.sha256()
    evidence = []
    for path in files:
        relative = str(path.relative_to(root))
        data = path.read_bytes()
        digest.update(relative.encode("utf-8") + b"\0" + str(len(data)).encode("ascii") + b"\0" + data)
        evidence.append({"path": relative, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    return digest.hexdigest(), evidence


def fetch_source(source: dict, root: Path) -> Path:
    checkout = root / source["display_name"].lower().replace(" ", "-")
    run("git", "init", "--quiet", str(checkout))
    run("git", "-C", str(checkout), "remote", "add", "origin", source["repository"])
    run("git", "-C", str(checkout), "fetch", "--quiet", "--depth", "1", "origin", source["commit"])
    actual = run("git", "-C", str(checkout), "rev-parse", "FETCH_HEAD")
    if actual != source["commit"]:
        raise RuntimeError(f"source revision mismatch: expected {source['commit']}, got {actual}")
    run("git", "-C", str(checkout), "checkout", "--quiet", "--detach", actual)
    return checkout


def verify_license(source: dict, root: Path) -> tuple[Path, str]:
    path = root / (source["display_name"].replace(" ", "-") + ".LICENSE")
    if source.get("license_local_file"):
        local_src = (HERE / source["license_local_file"]).resolve()
        if not local_src.is_file():
            raise RuntimeError(f"missing pinned local license file: {local_src}")
        shutil.copyfile(local_src, path)
    else:
        download(source["license_url"], path)
    actual = sha256(path)
    if actual != source["license_sha256"]:
        raise RuntimeError(f"license hash mismatch for {source['display_name']}: {actual} != {source['license_sha256']}")
    return path, actual


def render_notice(source: dict, official: dict) -> str:
    lines = [
        "Dictionary provenance and modification notice",
        "",
        f"Source project: {source['repository']}",
        f"Source revision: {source.get('commit', source.get('artifact_revision'))}",
        f"License: {source['license']}",
        f"License information: {source['license_url']}",
        f"Attribution: {source.get('attribution', '')}",
        f"Modification: {source.get('modification_statement', '')}",
        f"Official Base: {official.get('revision', 'dict-20260907')}",
        f"Normalization: {official['normalization']}",
    ]
    if source.get("notice_sources"):
        lines.append("")
        lines.append("Included source tables and basis:")
        for item in source["notice_sources"]:
            lines.append(f"- {item}")
    return "\n".join(lines) + "\n"


def decompressed_dict_payload_sha256(path: Path) -> tuple[bytes, str]:
    """Return (header_bytes, sha256_of_uncompressed_datrie_payload)."""
    raw = path.read_bytes()
    if len(raw) <= LIBIME_DICT_HEADER_LEN + len(ZSTD_MAGIC):
        raise RuntimeError(f"dictionary file too short: {path}")
    header = raw[:LIBIME_DICT_HEADER_LEN]
    body = raw[LIBIME_DICT_HEADER_LEN:]
    if not body.startswith(ZSTD_MAGIC):
        return header, hashlib.sha256(body).hexdigest()
    proc = subprocess.run(
        ["zstd", "-d", "-c"],
        input=body,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    return header, hashlib.sha256(proc.stdout).hexdigest()


def verify_carry_forward_dict(carried: Path, rebuilt: Path, name: str) -> None:
    c_hdr, c_sha = decompressed_dict_payload_sha256(carried)
    r_hdr, r_sha = decompressed_dict_payload_sha256(rebuilt)
    if c_hdr != r_hdr or c_sha != r_sha:
        raise RuntimeError(
            f"carry-forward payload mismatch for {name}: "
            f"carried=({c_hdr.hex()},{c_sha}) != rebuilt=({r_hdr.hex()},{r_sha})"
        )


def derive_sha256sums_from_index(index: dict) -> str:
    """Derive SHA256SUMS entries directly from the authoritative index.json."""
    entries: list[tuple[str, str]] = []
    for item in index["dictionaries"]:
        entries.append((item["artifact"], item["sha256"]))
        entries.append((item["license_file"], item["license_sha256"]))
        entries.append((item["notice_file"], item["notice_sha256"]))
    return "".join(f"{digest}  {name}\n" for name, digest in sorted(entries))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=HERE / "manifest.json")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pinyindict", default="libime_pinyindict")
    parser.add_argument("--toolchain-manifest", type=Path, required=True)
    parser.add_argument("--rime-deployer", type=Path)
    parser.add_argument("--librime-toolchain-manifest", type=Path)
    parser.add_argument("--carry-forward-dir", type=Path, help="Optional dir of existing .dict artifacts to preserve byte-identically after verifying identical decompressed payload")
    parser.add_argument("--source-root", type=Path)
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    toolchain = json.loads(args.toolchain_manifest.read_text(encoding="utf-8"))
    if (
        toolchain["fcitx5_commit"] != manifest["fcitx5_commit"]
        or toolchain["kenlm_commit"] != manifest["kenlm_commit"]
        or toolchain["libime_commit"] != manifest["libime_commit"]
    ):
        raise RuntimeError("pinned Fcitx5/LibIME toolchain revision mismatch")
    if Path(toolchain["pinyindict"]).resolve() != Path(args.pinyindict).resolve():
        raise RuntimeError("toolchain manifest does not describe --pinyindict")
    if sha256(Path(args.pinyindict)) != toolchain["pinyindict_sha256"]:
        raise RuntimeError("libime_pinyindict hash mismatch")

    needs_librime = any(
        src.get("release") and src.get("kind") == "rime-table"
        for src in manifest["sources"].values()
    )
    librime_toolchain = None
    if needs_librime:
        if not args.librime_toolchain_manifest or not args.rime_deployer:
            raise RuntimeError("rime-table source requires --librime-toolchain-manifest and --rime-deployer")
        librime_toolchain = json.loads(args.librime_toolchain_manifest.read_text(encoding="utf-8"))
        if librime_toolchain["librime_commit"] != manifest["librime_commit"]:
            raise RuntimeError("pinned Librime toolchain revision mismatch")
        if Path(librime_toolchain["rime_deployer"]).resolve() != args.rime_deployer.resolve():
            raise RuntimeError("librime toolchain manifest does not describe --rime-deployer")
        if sha256(args.rime_deployer) != librime_toolchain["rime_deployer_sha256"]:
            raise RuntimeError("rime_deployer hash mismatch")

    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="moqi-dict-build-", dir=args.source_root) as temp:
        temp_root = Path(temp)
        official_archive = temp_root / "official.tar.zst"
        download(manifest["official"]["url"], official_archive)
        if sha256(official_archive) != manifest["official"]["sha256"]:
            raise RuntimeError("official dictionary archive hash mismatch")
        official_dir = temp_root / "official"
        official_dir.mkdir()
        run("tar", "--use-compress-program=unzstd", "-xf", str(official_archive), "-C", str(official_dir))
        official = official_dir / manifest["official"]["file"]
        if sha256(official) != manifest["official"]["sha256_unpacked"]:
            raise RuntimeError("official dictionary input hash mismatch")

        source_root = temp_root / "sources"
        source_root.mkdir()
        build_meta = {
            "converter": manifest["converter"],
            "rule_version": manifest["rule_version"],
            "fcitx5_commit": manifest["fcitx5_commit"],
            "kenlm_commit": manifest["kenlm_commit"],
            "libime_commit": manifest["libime_commit"],
            "official": manifest["official"],
            "pinyindict_sha256": toolchain["pinyindict_sha256"],
        }
        if librime_toolchain:
            build_meta["librime_commit"] = manifest["librime_commit"]
            build_meta["rime_deployer_sha256"] = librime_toolchain["rime_deployer_sha256"]

        index = {
            "schema": manifest["schema"],
            "min_client_versions": manifest["min_client_versions"],
            "build": build_meta,
            "dictionaries": [],
        }
        audit_sources = []

        for key, source in manifest["sources"].items():
            if not source.get("release"):
                continue
            category = source.get("category")
            if category not in VALID_CATEGORIES:
                raise RuntimeError(f"invalid category for {key}: {category!r}")
            if not source.get("display_name_zh"):
                raise RuntimeError(f"missing display_name_zh for {key}")

            kind = source.get("kind", "rime")
            checkout: Path | None = None
            if kind == "native":
                native_input = temp_root / f"{key}.upstream.dict"
                download(source["asset_url"], native_input)
                input_sha256 = sha256(native_input)
                if input_sha256 != source["asset_sha256"]:
                    raise RuntimeError(f"source artifact hash mismatch for {key}")
                source_files = [{"path": native_input.name, "bytes": native_input.stat().st_size, "sha256": input_sha256}]
            else:
                checkout = fetch_source(source, source_root)
                input_sha256, source_files = consumed_source(checkout, source["top"])
                if input_sha256 != source["input_sha256"]:
                    raise RuntimeError(f"source input hash mismatch for {key}: {input_sha256} != {source['input_sha256']}")

            license_tmp, license_hash = verify_license(source, temp_root)
            license_file = args.output / f"{key}.LICENSE"
            shutil.copyfile(license_tmp, license_file)

            notice_file = args.output / f"{key}.NOTICE"
            notice_file.write_text(render_notice(source, manifest["official"]), encoding="utf-8", newline="\n")
            notice_hash = sha256(notice_file)

            text = args.output / f"{key}.txt"
            rejects = args.output / f"{key}.rejected.tsv"
            binary = args.output / f"{key}.dict"
            roundtrip = args.output / f"{key}.roundtrip.txt"

            if kind == "native":
                native_dump = temp_root / f"{key}.native.txt"
                run(args.pinyindict, "-d", str(native_input), str(native_dump))
                conversion_kind = "native"
                conversion_input = native_dump
            elif kind == "rime-table":
                assert checkout is not None
                stage_dir = temp_root / f"{key}.librime-stage"
                stage_dir.mkdir()
                deployer_env = os.environ.copy()
                lib_dir = args.rime_deployer.resolve().parent.parent / "lib"
                deployer_env["LD_LIBRARY_PATH"] = (
                    f"{lib_dir}:{deployer_env['LD_LIBRARY_PATH']}"
                    if deployer_env.get("LD_LIBRARY_PATH")
                    else str(lib_dir)
                )
                run(
                    str(args.rime_deployer),
                    "--compile",
                    str(checkout / source["schema"]),
                    str(checkout),
                    str(checkout),
                    str(stage_dir),
                    env=deployer_env,
                    output=args.output / f"{key}.materialize.log",
                )
                table_dump = stage_dir / source["table_dump"]
                if table_dump.stat().st_size != source["materialized_table_size"]:
                    raise RuntimeError(f"materialized table size mismatch for {key}")
                if sha256(table_dump) != source["materialized_table_sha256"]:
                    raise RuntimeError(f"materialized table hash mismatch for {key}")
                conversion_kind = "rime-table"
                conversion_input = table_dump
            else:
                assert checkout is not None
                conversion_kind = "rime"
                conversion_input = checkout / source["top"]

            conversion_log = run(
                "python3",
                str(HERE / "convert.py"),
                "--kind",
                conversion_kind,
                "--root",
                str(checkout) if conversion_kind == "rime" else str(temp_root),
                "--input",
                str(conversion_input),
                "--official",
                str(official),
                "--text",
                str(text),
                "--rejects",
                str(rejects),
                output=args.output / f"{key}.convert.log",
            )
            check_conversion(conversion_log, source.get("expected", {}), key)
            run(args.pinyindict, str(text), str(binary), output=args.output / f"{key}.compile.log")

            carried_forward = False
            if args.carry_forward_dir:
                carried = args.carry_forward_dir / f"{key}.dict"
                if carried.is_file():
                    verify_carry_forward_dict(carried, binary, key)
                    shutil.copyfile(carried, binary)
                    carried_forward = True

            run(args.pinyindict, "-d", str(binary), str(roundtrip), output=args.output / f"{key}.roundtrip.log")
            if not binary.stat().st_size or not roundtrip.stat().st_size:
                raise RuntimeError(f"empty LibIME output for {key}")
            roundtrip_rows = sum(1 for _ in roundtrip.open(encoding="utf-8"))
            check_expected(roundtrip_rows, source.get("expected", {}), "roundtrip_rows", key)
            binary_sha256 = sha256(binary)

            index["dictionaries"].append(
                {
                    "id": key,
                    "display_name": source["display_name"],
                    "canonical_name": source.get("canonical_name", source["display_name"]),
                    "display_name_zh": source["display_name_zh"],
                    "category": category,
                    "artifact": binary.name,
                    "version": source.get("commit", source.get("artifact_revision")),
                    "source_repository": source["repository"].removesuffix(".git"),
                    "source_revision": source.get("commit", source.get("artifact_revision")),
                    "source_input_sha256": input_sha256,
                    "sha256": binary_sha256,
                    "size": binary.stat().st_size,
                    "entry_count": roundtrip_rows,
                    "license": source["license"],
                    "license_url": source["license_url"],
                    "license_file": license_file.name,
                    "license_sha256": license_hash,
                    "notice_file": notice_file.name,
                    "notice_sha256": notice_hash,
                    "limitations": source.get("limitations", ""),
                    "attribution": source.get("attribution", ""),
                    "modification_statement": source.get("modification_statement", ""),
                    "technical_approved": source.get("technical_approved", True),
                    "distribution_approved": source.get("distribution_approved", True),
                    "compatibility": {
                        "format": "LibIME pinyindict",
                        "official_dictionary": manifest["official"].get("revision", "dict-20260907"),
                        "converter_rule": manifest["rule_version"],
                    },
                }
            )
            fields = dict(item.split("=") for item in conversion_log.strip().split() if "=" in item)
            audit_sources.append(
                {
                    "id": key,
                    "source_revision": source.get("commit", source.get("artifact_revision")),
                    "source_input_sha256": input_sha256,
                    "source_files": source_files,
                    "accepted": int(fields["accepted"]),
                    "rejected": int(fields["rejected"]),
                    "duplicates": int(fields["duplicates"]),
                    "roundtrip_rows": roundtrip_rows,
                    "entry_count": roundtrip_rows,
                    "carried_forward": carried_forward,
                    "conversion_log": f"{key}.convert.log",
                    "rejected_rows": rejects.name,
                    "compile_log": f"{key}.compile.log",
                    "roundtrip_log": f"{key}.roundtrip.log",
                    "artifact": binary.name,
                    "artifact_sha256": binary_sha256,
                    "notice_sha256": notice_hash,
                    "technical_approved": source.get("technical_approved", True),
                    "distribution_approved": source.get("distribution_approved", True),
                }
            )
            roundtrip.unlink()

        index_path = args.output / "index.json"
        index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        for item in index["dictionaries"]:
            if item["sha256"] != sha256(args.output / item["artifact"]) or item["size"] != (args.output / item["artifact"]).stat().st_size:
                raise RuntimeError(f"index dict mismatch for {item['id']}")
            if item["license_sha256"] != sha256(args.output / item["license_file"]):
                raise RuntimeError(f"index license_sha256 mismatch for {item['id']}")
            if item["notice_sha256"] != sha256(args.output / item["notice_file"]):
                raise RuntimeError(f"index notice_sha256 mismatch for {item['id']}")

        sums = args.output / "SHA256SUMS"
        sums.write_text(derive_sha256sums_from_index(index), encoding="utf-8")
        run("sha256sum", "-c", str(sums), cwd=args.output)

        audit = {
            "schema": "fcitx5-moqi-dictionary-audit-v3",
            "build": index["build"],
            "official": manifest["official"],
            "dictionaries": audit_sources,
            "checksums": sums.name,
            "index": index_path.name,
        }
        (args.output / "audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(index, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
