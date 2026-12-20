#!/usr/bin/env bash
# Main experiments, m8's envelopes: for each workload, compute the envelope of every test query
# (collect_envelopes.py --pg m8), one workload after the other.  collect_plans.py --pg m8 loads
# them later; m0 needs none.
#
#   bash m8_collect_envelopes.sh                           # carver, uniform, historical
#   bash m8_collect_envelopes.sh carver                    # one workload
#   PER=2 bash m8_collect_envelopes.sh carver              # pilot: testing_0..1 of each template
#
# Environment: PER (default settings.PER = 100), ROBDP_HOME / EXPERIMENTS_HOME (see settings.py).
# Run it in tmux.  The database must be running and nothing else may use it (error-profile
# generation, the m0 run, another experiment): the script restarts it with the m8 binaries.
# Output: EXPERIMENTS_HOME/main/imdb-<workload>/envelopes/m8/, the log of this script in its
# logs/.  A rerun continues where it stopped.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
workloads=("$@")
[ ${#workloads[@]} -eq 0 ] && workloads=(carver uniform historical)
per=${PER:-}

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
  log="$exp/logs/m8_envelopes_$(date +%Y%m%d_%H%M%S).log"
  perarg=()
  [ -n "$per" ] && perarg=(--per "$per")
  echo "===== $w: $exp (log $log)"
  python3 "$here/collect_envelopes.py" --workload "$w" --pg m8 ${perarg[@]+"${perarg[@]}"} 2>&1 | tee -a "$log"
done
