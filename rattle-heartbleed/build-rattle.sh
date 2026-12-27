#!/bin/bash
# Builds Rattle's compiler up to stage 2, which has the prover, and installs it as build/rattle.
# It does what Rattle's bootstrap.sh does, but keeps to a number of jobs that fits the machine,
# and goes on from where it was stopped. Stages 3 to 5, which only make the compiler faster, are left out.
# usage: build-rattle.sh [FOLDER], by default /work/rattle. JOBS sets how many processes run at once.
set -euo pipefail
root=${1:-/work/rattle}
commit=3237c1496bb7566637d2bacf51c67d8c984d4e56
if [ ! -e "$root/rattle/bootstrap.sh" ]; then
  git init -q "$root"
  git -C "$root" fetch -q --depth 1 https://github.com/anthropics/rattle "$commit"
  git -C "$root" checkout -q FETCH_HEAD
fi
(cd "$root/antt" && rustup toolchain install && rustup target add x86_64-unknown-linux-musl)
cd "$root/rattle"
source bootstrap/steps.sh
fit=$(awk '/^MemTotal/ { print int($2 / 4.3e6) }' /proc/meminfo)
fit=$((fit < 1 ? 1 : fit))
export JOBS=${JOBS:-$((fit < $(nproc) ? fit : $(nproc)))}
say() { echo "$(date -u +%H:%M:%S) $*"; }
say "$(nproc) processors, $(free -g | awk '/^Mem/ { print $2 }') GiB, $JOBS jobs"

mkdir -p build/stage1 build/stage2 build/stage2-done
export ANTT_CACHE_DIR=$PWD/build/stage1/antt-cache
[ -x build/cargo/release/antt ] || build_antt
say "stage 0 is done: AnTT"
[ -e build/sources-done ] || { generate_sources; bootstrap/mounts/generate.sh; touch build/sources-done; }
say "sources are generated"
[ -x build/stage1/bootstrap ] || compile_with_antt build/stage1/bootstrap
say "stage 1 is done: a compiler with no prover"

first=build/stage1/bootstrap
one() { # CRATE STEP
  local mark
  mark=build/stage2-done/$(name "$1").$2
  [ -e "$mark" ] || { source_step $first build/stage2 "$1" "$2" && touch "$mark"; }
}
if [ ! -x build/stage2/rattle ]; then
  for crate in $(crates compiler/cli/rattle); do
    one "$crate" interface & other=$!
    one "$crate" codegen-interface
    wait $other
  done
  say "interfaces are done"
  for crate in $(crates compiler/cli/rattle); do
    while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ]; do wait -n; done
    one "$crate" object &
  done
  while [ "$(jobs -rp | wc -l)" -gt 0 ]; do wait -n; done
  for crate in $(crates compiler/cli/rattle); do one "$crate" object; done
  say "objects are done"
  source_step $first build/stage2 compiler/antt shims
  step $first build/stage2 rattle imports build/stage2/*.object
  build_image
  link $first build/stage2 rattle --image $image
fi
install build/stage2/rattle build/rattle
say "stage 2 is done: $PWD/build/rattle"
