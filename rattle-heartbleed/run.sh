#!/bin/bash
# Runs the whole lesson, step by step. It needs cargo, and rattle/RATTLE with Rattle's compiler built.
# usage: ./run.sh, with BAZEL naming the bazel executable if it isn't on the PATH
cd "$(dirname "$0")" || exit 1
bazel=${BAZEL:-bazel}
say() { printf '\n== %s\n' "$1"; }

say "Rust: the tests pass, and the leaky version leaks"
(cd rust && cargo test -q --test replies 2>/dev/null | grep "test result" && cargo run -q) || exit 1

cd rattle || exit 1
build() { "$bazel" build --noshow_progress --ui_event_filters=-info "//$1" 2>&1 < /dev/null; }

say "Rattle, step 1: no promise. It builds, and it leaks"
build step1 || exit 1
bazel-bin/step1/step1

say "Rattle, step 2: a promise. It must not build"
if output=$(build step2); then echo "step 2 was built, which is wrong"; exit 1; fi
broken=$(grep -oE '`known\.(count\.result|args\.received)` = [0-9]+|`length known\.args\.buffer\.now` = [0-9]+' <<< "$output")
[ -n "$broken" ] || { echo "$output"; exit 1; }
printf 'Refused. Numbers that break the promise:\n%s\n' "$broken"

say "Rattle, step 3: the fix. It builds, and nothing leaks"
build step3 || exit 1
bazel-bin/step3/step3
