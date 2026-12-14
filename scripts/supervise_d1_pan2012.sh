#!/bin/sh
# Keep the PAN-2012 d1 run going (TASK-13; decisions 106, 111, 126). Run from the repo root:
#
#     caffeinate -dims scripts/supervise_d1_pan2012.sh 2>&1 | tee -a results/private/d1_pan2012.log
#
# Exit codes of run_d1_pan2012.py run, and what this does next:
#   0   the run is over (end of order, or decision-106's clock): stop with 0.
#   75  a session's 2-hour window ended: start a fresh process at once; it frees the GPU memory
#       MPS built up and retries failed conversations first.
#   76  5 failures in a row: start one fresh process; if it also stops on 5 in a row before any
#       session ends normally, stop with 2, for a person to look at.
#   any other: a crash. Start again after a minute, at most 5 times in a row; the 6th crash in
#       a row stops with 1.
# A session that ends normally (75) resets both counts. ``uv`` and ``sleep`` are looked up on PATH.
export HF_HUB_OFFLINE=1
crashes=0
streaks=0
while :; do
    uv run --project envs/spike-b --locked python scripts/run_d1_pan2012.py run
    code=$?
    case $code in
        0) exit 0 ;;
        75) crashes=0; streaks=0 ;;
        76)
            streaks=$((streaks + 1))
            echo "5 failures in a row; fresh process $streaks of 1" >&2
            [ "$streaks" -gt 1 ] && exit 2
            ;;
        *)
            crashes=$((crashes + 1))
            echo "run exited with $code; crash $crashes of 5" >&2
            [ "$crashes" -gt 5 ] && exit 1
            sleep 60
            ;;
    esac
done
