#!/usr/bin/env bash
set -euo pipefail

manifest=tools/dict-builder/manifest.json
source_root=/tmp
prefix=/tmp/moqi-pinned-librime
jobs=4

while (($#)); do
  case "$1" in
    --manifest) manifest=$2; shift 2 ;;
    --source-root) source_root=$2; shift 2 ;;
    --prefix) prefix=$2; shift 2 ;;
    --jobs) jobs=$2; shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

read -r librime_repo librime_commit < <(
  python3 - "$manifest" <<'PY'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
print(m["librime_repository"], m["librime_commit"])
PY
)

work=$(mktemp -d -p "$source_root" moqi-pinned-librime.XXXXXX)
trap 'rm -rf "$work"' EXIT

git init --quiet "$work/librime"
git -C "$work/librime" remote add origin "$librime_repo"
git -C "$work/librime" fetch --quiet --depth 1 origin "$librime_commit"
test "$(git -C "$work/librime" rev-parse FETCH_HEAD)" = "$librime_commit"
git -C "$work/librime" checkout --quiet --detach "$librime_commit"

rm -rf "$prefix"
mkdir -p "$prefix"

cmake_extra=()
if ! pkg-config --exists libglog yaml-cpp marisa 2>/dev/null || [ ! -d /usr/include/leveldb ]; then
  git -C "$work/librime" submodule update --init --depth 1 \
    deps/glog deps/leveldb deps/marisa-trie deps/yaml-cpp
  for dep in glog leveldb marisa-trie yaml-cpp; do
    dep_args=(
      -DCMAKE_BUILD_TYPE=Release
      -DCMAKE_INSTALL_PREFIX="$prefix/deps"
      -DCMAKE_POSITION_INDEPENDENT_CODE=ON
    )
    case "$dep" in
      glog) dep_args+=(-DBUILD_SHARED_LIBS=OFF -DBUILD_TESTING=OFF -DWITH_GFLAGS=OFF -DWITH_UNWIND=OFF) ;;
      leveldb) dep_args+=(-DLEVELDB_BUILD_BENCHMARKS=OFF -DLEVELDB_BUILD_TESTS=OFF) ;;
      marisa-trie) dep_args+=(-DBUILD_TESTING=OFF -DENABLE_TOOLS=OFF) ;;
      yaml-cpp) dep_args+=(-DYAML_CPP_BUILD_CONTRIB=OFF -DYAML_CPP_BUILD_TESTS=OFF -DYAML_CPP_BUILD_TOOLS=OFF) ;;
    esac
    cmake -S "$work/librime/deps/$dep" -B "$work/librime/deps/$dep/build" "${dep_args[@]}"
    cmake --build "$work/librime/deps/$dep/build" --parallel "$jobs" --target install
  done
  cmake_extra+=(-DCMAKE_PREFIX_PATH="$prefix/deps")
fi

cmake -S "$work/librime" -B "$work/librime-build" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$prefix" \
  -DBUILD_TEST=OFF \
  -DBUILD_SEPARATE_LIBS=OFF \
  -DENABLE_EXTERNAL_PLUGINS=OFF \
  -DBUILD_MERGED_PLUGINS=OFF \
  "${cmake_extra[@]}"
cmake --build "$work/librime-build" --parallel "$jobs" --target rime_deployer

mkdir -p "$prefix/bin" "$prefix/lib"
cp -a "$work/librime-build/bin/rime_deployer" "$prefix/bin/rime_deployer"
cp -a "$work/librime-build/lib"/librime.so* "$prefix/lib/"

deployer="$prefix/bin/rime_deployer"
test -x "$deployer"
cat > "$prefix/librime-toolchain.json" <<EOF
{
  "librime_repository": "$librime_repo",
  "librime_commit": "$librime_commit",
  "rime_deployer": "$deployer",
  "rime_deployer_sha256": "$(sha256sum "$deployer" | cut -d ' ' -f1)"
}
EOF
cat "$prefix/librime-toolchain.json"
