#!/usr/bin/env bash
# One-shot Linux (VM) build + run of the final-project NTN matrix (E0-E4).
# Run from a copy of the repository (needs final-project/ and A4-baseline/):
#     bash final-project/scripts/vm_run.sh
# Optional: JOBS=8 RUNS=30 SAMPLES=3334 ONLY=E0,E1 NS3_DIR=~/ns-3-a4
# SET=unseen runs the held-out conditions (U1, U2) into results/raw/unseen/ instead.
# Results go to final-project/results/raw/ of this copy; an interrupted run
# resumes from the part files in final-project/results/raw/parts/.
set -euo pipefail

FP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_DIR="$(cd "$FP_DIR/.." && pwd)"
NS3_DIR="${NS3_DIR:-$HOME/ns-3-a4}"
NS3_TAG="${NS3_TAG:-ns-3.44}"
RUNS="${RUNS:-30}"
SAMPLES="${SAMPLES:-3334}"
JOBS="${JOBS:-$(nproc)}"
ONLY="${ONLY:-}"
SET="${SET:-main}"
RAW=results/raw
[ "$SET" != main ] && RAW="results/raw/$SET"

echo "== 1/6 packages"
# NO_SUDO=1 (remote run without a terminal): report what is missing instead of installing it.
if [ -n "${NO_SUDO:-}" ]; then
    MISSING=""
    for t in g++ cmake git python3; do command -v "$t" >/dev/null || MISSING="$MISSING $t"; done
    echo "host $(hostname), $(nproc) CPUs, ns-3 dir: $(ls -d "$NS3_DIR" 2>/dev/null || echo 'not there yet')"
    if [ -n "$MISSING" ]; then
        echo "MISSING ON THE VM:$MISSING"
        echo "Install them in a VM terminal: sudo apt-get install -y g++ cmake ninja-build python3 git"
        exit 3
    fi
fi
if ! command -v g++ >/dev/null || ! command -v cmake >/dev/null || ! command -v git >/dev/null; then
    sudo apt-get update
    sudo apt-get install -y g++ cmake ninja-build python3 git
fi
[ -n "${NO_SUDO:-}" ] || python3 -c "import numpy" 2>/dev/null || sudo apt-get install -y python3-numpy
g++ --version | head -1

echo "== 2/6 ns-3 ($NS3_TAG) in $NS3_DIR"
if [ ! -d "$NS3_DIR" ]; then
    git clone --depth 1 --branch "$NS3_TAG" https://gitlab.com/nsnam/ns-3-dev.git "$NS3_DIR"
fi
cp "$FP_DIR/src/beam-ra-ntn-sim.cc" "$NS3_DIR/scratch/beam-ra-ntn-sim.cc"

echo "== 3/6 build (core module only)"
cd "$NS3_DIR"
./ns3 configure -d optimized --enable-modules=core --disable-examples --disable-tests \
    --disable-python-bindings
./ns3 build
EXE="$(find "$NS3_DIR/build/scratch" -maxdepth 1 -type f -name '*beam-ra-ntn-sim*' -perm -u+x | head -1)"
[ -n "$EXE" ] || { echo "beam-ra-ntn-sim executable not found"; exit 1; }
echo "executable: $EXE"

echo "== 4/6 self-test"
"$EXE" --selfTest=true

echo "== 5/6 experiment matrix ($JOBS jobs)"
cd "$FP_DIR"
ARGS=(--set "$SET" --exe "$EXE" --runs "$RUNS" --samples "$SAMPLES" --jobs "$JOBS")
[ -n "$ONLY" ] && ARGS+=(--only "$ONLY")
python3 scripts/run_ntn.py "${ARGS[@]}" --list
time python3 scripts/run_ntn.py "${ARGS[@]}"
{
    echo "ns3_tag=$NS3_TAG"
    echo "ns3_commit=$(git -C "$NS3_DIR" rev-parse --short HEAD)"
    echo "compiler=$(g++ --version | head -1)"
    echo "os=$(. /etc/os-release && echo "$PRETTY_NAME")"
    echo "cpus=$(nproc) runs=$RUNS samples=$SAMPLES jobs=$JOBS set=$SET only=${ONLY:-all} date=$(date -Iseconds)"
} > "$RAW/environment.txt"

echo "== 6/6 checks"
if python3 -c "import numpy" 2>/dev/null && [ -z "${NO_SUDO:-}" ]; then
    python3 tests/check_ntn.py "$RAW" || true
else
    echo "skipped here; run locally: python tests/check_ntn.py $RAW"
fi
echo
echo "DONE. Copy these files back to Windows final-project/$RAW/:"
ls -l "$RAW"/*.csv "$RAW/environment.txt"
