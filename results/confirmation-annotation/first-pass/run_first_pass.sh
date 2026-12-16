#!/bin/bash
set -u
cd "$HOME/kv-label-run"
rm -f out/run_b*_try*.log
run() { env -i HOME="$HOME" USER="$USER" PATH="$PATH" LANG=en_US.UTF-8 TMPDIR="$TMPDIR" python3 -I scripts/first_pass.py "$@"; }
for b in 1 2; do
  ok=0
  for try in 1 2 3; do
    run inputs out --batch $b > out/run_b${b}_try${try}.log 2>&1
    tail -1 out/run_b${b}_try${try}.log
    if grep -qx DONE out/run_b${b}_try${try}.log; then ok=1; break; fi
  done
  [ $ok = 1 ] || { echo "BATCH $b NOT DONE"; exit 1; }
done
run --merge inputs out 2>&1 | tee out/merge.log
