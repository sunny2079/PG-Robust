#!/usr/bin/env bash
# Main experiments, m8's plans: for each workload, plan every test query with the paper's 5 x 12 grid
# (settings.M8_CONFIGS = paper_off: robust_keep_features = off only) and add the plans to the plan dict
# (collect_plans.py --pg m8), one workload after the other.  m8 loads the envelopes made by
# m8_collect_envelopes.sh (EXP/envelopes/m8/); it stops if one is missing, and never recomputes them.
# Execution comes later (execute_plans.py).
#
#   bash m8_collect_plans.sh                               # carver, uniform, historical
#   bash m8_collect_plans.sh carver                        # one workload
#   PER=2 bash m8_collect_plans.sh carver                  # pilot: testing_0..1 of each template
#
# Environment: PER (default settings.PER = 100), PLAN_WARMUP / PLAN_REPEAT (default settings: 1 and 5;
# the plans do not depend on them, only plan_ms does), ROBDP_HOME / EXPERIMENTS_HOME (see settings.py).
# Time: one EXPLAIN of all 60 tags is ~17-19 h per workload on the 8-core server (local test: ~90x the
# pen0 planning with the envelope on small templates, ~450x on T27/T28), so 1 + 5 runs is ~110 h per
# workload; PLAN_WARMUP=1 PLAN_REPEAT=1 is ~36 h.
# Run it in tmux.  The database must be running and nothing else may use it: the script restarts it
# with the m8 binaries and times the planning (1 warm-up, median of 5).  Output: EXP/plans/m8/,
# EXP/library.json, the log of this script in EXP/logs/.  A rerun continues where it stopped.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
workloads=("$@")
[ ${#workloads[@]} -eq 0 ] && workloads=(carver uniform historical)
per=${PER:-}
timing=()
[ -n "${PLAN_WARMUP:-}" ] && timing+=(--plan_warmup "$PLAN_WARMUP")
[ -n "${PLAN_REPEAT:-}" ] && timing+=(--plan_repeat "$PLAN_REPEAT")

busy=$(ps -eo pid=,args= | grep -E 'gen_real_error_pqo|run_error_profile|plan_collect|plan_run|env_collect|run_unique|collect_plans\.py|execute_plans\.py|collect_envelopes\.py' \
  | grep -v -e grep -e "^ *$$ " || true)
if [ -n "$busy" ]; then
  echo "something else is using the database; wait for it to finish:"
  echo "$busy"
  exit 1
fi

for w in "${workloads[@]}"; do
  exp=$(python3 "$here/settings.py" exp "$w")
  mkdir -p "$exp/logs"
  log="$exp/logs/m8_plans_$(date +%Y%m%d_%H%M%S).log"
  perarg=()
  [ -n "$per" ] && perarg=(--per "$per")
  echo "===== $w: $exp (log $log)"
  python3 "$here/collect_plans.py" --workload "$w" --pg m8 ${perarg[@]+"${perarg[@]}"} ${timing[@]+"${timing[@]}"} 2>&1 | tee -a "$log"
done
