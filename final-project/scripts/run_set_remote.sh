#!/usr/bin/env bash
# Windows (Git Bash) -> VM: upload, run one matrix set, fetch the results.
# One SSH connection, so the password is asked once. Work copy on the VM: ~/mwn-<set>
#     bash final-project/scripts/run_set_remote.sh <set> [ssh-host]      e.g. set = geometry
set -euo pipefail
SET="${1:?usage: run_set_remote.sh <set> [ssh-host]}"
HOST="${2:-sns3_self}"
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
tar cf "$TMP/up.tar" final-project/src final-project/scripts/*.py final-project/scripts/*.sh \
    final-project/tests/check_ntn.py A4-baseline/scripts/lin_cheng_analysis.py
ssh "$HOST" "set -e; mkdir -p ~/mwn-$SET; cd ~/mwn-$SET; tar xf -
    NO_SUDO=1 SET=$SET bash final-project/scripts/vm_run.sh </dev/null >&2
    cd final-project/results/raw/$SET; tar cf - ntn_runs.csv ntn_summary.csv environment.txt" \
    < "$TMP/up.tar" > "$TMP/down.tar"
mkdir -p "final-project/results/raw/$SET"
tar xf "$TMP/down.tar" -C "final-project/results/raw/$SET"
echo "DONE: results are in final-project/results/raw/$SET"
