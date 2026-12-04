import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

SPEC = importlib.util.spec_from_file_location("converter", HERE / "convert.py")
converter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(converter)

BUILD_SPEC = importlib.util.spec_from_file_location("builder", HERE / "build.py")
builder = importlib.util.module_from_spec(BUILD_SPEC)
BUILD_SPEC.loader.exec_module(builder)


class ConverterTest(unittest.TestCase):
    def test_normalization_and_value_policy(self):
        rows = [
            (1, "负值", "nǜ zhi", "", "负值\tnǜ zhi\t1"),
            (2, "零值", "ling zhi", "", "零值\tling zhi\t1"),
            (3, "正值", "zhèng zhi", "", "正值\tzhèng zhi\t1"),
            (4, "新增", "xin zeng", "", "新增\txin zeng\t1"),
        ]
        official = {("负值", "nv'zhi"): -1.25, ("零值", "ling'zhi"): 0.0, ("正值", "zheng'zhi"): 2.0}
        entries, rejects, duplicates = converter.convert(rows, official)
        self.assertEqual(rejects, [])
        self.assertEqual(duplicates, 0)
        self.assertEqual(entries[("负值", "nv'zhi")], -1.25)
        self.assertEqual(entries[("零值", "ling'zhi")], 0.0)
        self.assertEqual(entries[("正值", "zheng'zhi")], 0.0)
        self.assertEqual(entries[("新增", "xin'zeng")], 0.0)

    def test_rejects_and_deduplicates(self):
        rows = [
            (1, "好", "hao", "", "好\thao"),
            (2, "好", "hao", "", "好\thao"),
            (3, "坏", "bad code!", "", "坏\tbad code!"),
            (4, "坏", "", "FIELDS", "坏"),
        ]
        entries, rejects, duplicates = converter.convert(rows, {})
        self.assertEqual(len(entries), 1)
        self.assertEqual(duplicates, 1)
        self.assertEqual([(r[0], r[1]) for r in rejects], [(3, "PINYIN"), (4, "FIELDS")])

    def test_pinyin_syllable_nan_is_not_a_numeric_weight(self):
        self.assertFalse(converter.numeric("nan"))
        self.assertFalse(converter.numeric("inf"))

    def test_output_is_sorted_and_stable(self):
        entries = {("乙", "yi"): 0.0, ("甲", "jia"): -1.0}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "out.txt"
            converter.write_text(path, entries)
            first = path.read_bytes()
            converter.write_text(path, entries)
            self.assertEqual(first, path.read_bytes())
            self.assertEqual(path.read_text(), "乙 yi 0\n甲 jia -1\n")

    def test_rime_imports_are_followed_once(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "top.dict.yaml").write_text(
                "name: top\nimport_tables:\n- child\n...\n", encoding="utf-8"
            )
            (root / "child.dict.yaml").write_text(
                "name: child\n---\n...\n子\tzi\n", encoding="utf-8"
            )
            rows = list(converter.parse_rime_tree(root, Path("top.dict.yaml")))
            entries, rejects, _ = converter.convert(rows, {})
            self.assertEqual(entries, {("子", "zi"): 0.0})
            self.assertEqual(rejects, [])

    def test_rime_imports_and_current_table_entries_are_both_parsed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "top.dict.yaml").write_text(
                "name: top\nimport_tables:\n- child\n...\n顶\tding\n", encoding="utf-8"
            )
            (root / "child.dict.yaml").write_text(
                "name: child\n...\n子\tzi\n", encoding="utf-8"
            )
            rows = list(converter.parse_rime_tree(root, Path("top.dict.yaml")))
            entries, rejects, _ = converter.convert(rows, {})
            self.assertEqual(entries, {("子", "zi"): 0.0, ("顶", "ding"): 0.0})
            self.assertEqual(rejects, [])

    def test_charmap_uses_highest_weight_single_character_reading(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "8105.dict.yaml"
            path.write_text("---\n重\tzhong\t1\n重\tchong\t2\n", encoding="utf-8")
            self.assertEqual(converter.read_charmap(path), {"重": "chong"})

    def test_missing_rime_code_can_use_character_annotation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "x.dict.yaml"
            path.write_text("---\n...\n两个火\n", encoding="utf-8")
            rows = list(converter.parse_rime(path, {"两": "liang", "个": "ge", "火": "huo"}))
            entries, rejects, _ = converter.convert(rows, {})
            self.assertEqual(entries, {("两个火", "liang'ge'huo"): 0.0})
            self.assertEqual(rejects, [])

    def test_parse_rime_table_reads_materialized_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rime_ice.table.txt"
            path.write_text("# comment\n李敏镐\tli min hao\t100\n血脉偾张\txue mai fen zhang\t100\n", encoding="utf-8")
            rows = list(converter.parse_rime_table(path))
            entries, rejects, duplicates = converter.convert(rows, {})
            self.assertEqual(rejects, [])
            self.assertEqual(duplicates, 0)
            self.assertEqual(entries, {("李敏镐", "li'min'hao"): 0.0, ("血脉偾张", "xue'mai'fen'zhang"): 0.0})


class ManifestV3Test(unittest.TestCase):
    def test_manifest_v3_contract(self):
        manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema"], "fcitx5-moqi-dictionary-index-v3")
        self.assertEqual(set(manifest["min_client_versions"].keys()), {"android", "windows"})
        self.assertEqual(manifest["fcitx5_commit"], "a7f2528773ebfec98a20c49b6eea2333110b1c88")
        self.assertEqual(manifest["libime_commit"], "171edcf137001e8eb8274f53ec010058cda70b09")

        expected_zh = {
            "rime-frost": ("白霜", "general"),
            "rime-wanxiang": ("万象", "general"),
            "custom-pinyin": ("自定义拼音词库", "general"),
            "zhwiki": ("中文维基", "proper_noun"),
            "rime-ice": ("雾凇", "general"),
        }
        released = {k: v for k, v in manifest["sources"].items() if v.get("release")}
        self.assertEqual(set(released.keys()), set(expected_zh.keys()))
        for key, (zh, cat) in expected_zh.items():
            src = released[key]
            self.assertEqual(src["display_name_zh"], zh)
            self.assertEqual(src["category"], cat)
            self.assertTrue(src["distribution_approved"])
            self.assertTrue(src["limitations"])
            self.assertTrue(src["attribution"])
            self.assertTrue(src["modification_statement"])

    def test_rime_ice_notice_lists_all_source_tables(self):
        manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
        notice = builder.render_notice(manifest["sources"]["rime-ice"], manifest["official"])
        for token in ("8105", "base", "ext", "tencent", "others", "Huayu", "indiejoseph", "THUOCL", "rime-essay-simp"):
            self.assertIn(token, notice)

    def test_derive_sha256sums_from_index(self):
        sample_index = {
            "dictionaries": [
                {
                    "artifact": "b.dict",
                    "sha256": "11" * 32,
                    "license_file": "b.LICENSE",
                    "license_sha256": "22" * 32,
                    "notice_file": "b.NOTICE",
                    "notice_sha256": "33" * 32,
                }
            ]
        }
        sums = builder.derive_sha256sums_from_index(sample_index)
        self.assertEqual(
            sums,
            f"{'22'*32}  b.LICENSE\n{'33'*32}  b.NOTICE\n{'11'*32}  b.dict\n",
        )


if __name__ == "__main__":
    unittest.main()
