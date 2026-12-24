#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
pin=3237c1496bb7566637d2bacf51c67d8c984d4e56
for tool in git gcc curl rustup make; do
    command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done
[[ $(uname -sm) == "Linux x86_64" ]] && grep -qw avx2 /proc/cpuinfo || {
    echo 'Rattle requires x86-64 Linux with AVX2.' >&2
    exit 1
}
mkdir -p .tools/bin
if [[ ! -d .tools/rattle/.git ]]; then
    git init -q .tools/rattle
    git -C .tools/rattle remote add origin https://github.com/anthropics/rattle.git
    git -C .tools/rattle fetch --depth=1 origin "$pin"
    git -C .tools/rattle checkout --detach "$pin"
fi
[[ $(git -C .tools/rattle rev-parse HEAD) == "$pin" ]] || {
    echo "Existing checkout differs from $pin. Leaving it untouched." >&2
    exit 1
}
bazel=.tools/bin/bazel
sha=37c6c243a5a0d2cb6a16a74012c108c47ae9eb5c0455251881e66e7f393a4ce1
if [[ ! -f $bazel ]]; then
    curl -fLsS --retry 3 https://github.com/bazelbuild/bazelisk/releases/download/v1.31.0/bazelisk-linux-amd64 -o "$bazel.download"
    echo "$sha  $bazel.download" | sha256sum -c -
    mv "$bazel.download" "$bazel"
fi
echo "$sha  $bazel" | sha256sum -c -
chmod +x "$bazel"
"$bazel" --version
(cd .tools/rattle/antt && rustup target add x86_64-unknown-linux-musl)
ln -sfn ../rattle/rattle/build/cargo/release/antt .tools/bin/antt
ln -sfn ../rattle/rattle/build/rattle .tools/bin/rattle
