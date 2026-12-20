#!/usr/bin/env bash
# Windows (Git Bash) -> VM: upload, run the held-out matrix, fetch the results.
# One SSH connection, so the password is asked once. Work copy on the VM: ~/mwn-unseen
#     bash final-project/scripts/run_unseen_remote.sh [ssh-host]
set -euo pipefail
HOST="${1:-sns3_self}"
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
tar cf "$TMP/up.tar" final-project/src final-project/scripts/*.py final-project/scripts/*.sh \
    final-project/tests/check_ntn.py A4-baseline/scripts/lin_cheng_analysis.py
ssh "$HOST" 'set -e; mkdir -p ~/mwn-unseen; cd ~/mwn-unseen; tar xf -
    NO_SUDO=1 SET=unseen bash final-project/scripts/vm_run.sh </dev/null >&2
    cd final-project/results/raw/unseen; tar cf - ntn_runs.csv ntn_summary.csv environment.txt' \
    < "$TMP/up.tar" > "$TMP/down.tar"
tar xf "$TMP/down.tar" -C final-project/results/raw/unseen
echo "DONE: results are in final-project/results/raw/unseen"
