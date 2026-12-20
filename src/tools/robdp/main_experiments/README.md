# Main experiments

The paper's main experiments on IMDB/JOB: every planner plans the same test queries, and every
plan is executed on stock PostgreSQL (m0) with pg_hint_plan. This folder has the scripts. The
work is done by `../case_job/` (plan collection, hint fitting, execution), which these scripts
call with fixed settings.

| file | what it does |
|---|---|
| `settings.py` | all settings and directories, in one place (`python3 settings.py` prints them) |
| `collect_plans.py` | step 1: one planner's plans for one workload, into the plan dict |
| `execute_plans.py` | step 2: execute the plan dict's plans on m0; `--status`, `--report` |
| `m0_collect_and_execute.sh` | m0 (stock, no envelope): step 1 and step 2 for each workload |
| `collect_envelopes.py` | step 0 for m8: the envelope of every test query, saved as files that step 1 loads |
| `m8_collect_envelopes.sh` | m8's envelopes for each workload |
| `stats_check.py` | the database statistics must be the error profiles' (no ANALYZE since) |

## Workloads

| name here | PAR2QO's name | experiment directory | error profiles |
|---|---|---|---|
| carver | cardinality | `~/experiments/main/imdb-carver/` | `~/experiments/error-prof-imdb-carver/cardinality/` |
| uniform | kepler | `~/experiments/main/imdb-uniform/` | `~/experiments/error-prof-imdb-uniform/kepler/` |
| historical | csv | `~/experiments/main/imdb-historical/` | `~/experiments/error-prof-imdb-historical/csv/` |

Each workload has its own directory: the query names are the same in every workload
(`22-0_testing_1`), their SQL is not. Every step records and checks the workload
(`workload.json`).

## Settings (`settings.py`)

- Queries: testing_0..99 of every template but 29 (32 templates, 3200 queries), no leak filter.
- Server: the paper's `postgresql.conf` unchanged (`~/experiments/conf/postgresql.paper.conf`):
  parallel 8, shared_buffers 8GB, work_mem 4GB, bitmap/material/memoize/tidscan off, geqo off.
- Planning time: 1 warm-up EXPLAIN, then the median of 5.
- Execution: 1 warm-up run, then the median of 5 EXPLAIN ANALYZE runs, 60 s timeout per run.
- The database `~/robdp/data/par2qo-ep/pgdata` (port 55503), the one the error profiles were
  made on. Its statistics must not change: no ANALYZE. Each run compares the pg_stats
  fingerprint with the profiles' and the experiment's.

## Experiment directory

```
~/experiments/main/imdb-<workload>/
  workload.json, stats_fingerprint.txt
  conf/                      postgresql.paper.conf (copy), m0.conf (what the server ran)
  plans/m0/                  hints.jsonl (per query: hint, shape, plan_ms, cost), plans/<t>/<q>.pg.json, notes.md
  envelopes/m8/              meta.json (what the envelopes depend on), <t>/<q>.jsonl, index.jsonl (env_ms, same_plan)
  library.json               the plan dict: per query its distinct plans and the planners that picked each
  runs/                      tasks.jsonl, results.jsonl (exec_ms = median, runs, timeout), plans/, notes.md
  logs/                      the driver's logs
```

`library.json` is shared by all planners of the workload. A plan that several planners pick
runs once, and later planners only execute their new plans.

## m0 on the server

Run it in tmux. Nothing else may use the database (the driver checks), and the database must be
running.

```bash
cd ~/robdp/PG-Robust-v2 && git fetch && git checkout exp/main_experiments && git pull --ff-only
cd ~/robdp/PG-Robust-v2/src/tools/robdp/main_experiments
python3 settings.py                                  # check the paths
PER=2 bash m0_collect_and_execute.sh carver          # pilot: 2 queries per template
bash m0_collect_and_execute.sh                       # all three workloads, one after the other
```

A rerun of the same command continues where it stopped. Afterwards:

```bash
python3 execute_plans.py --workload carver --status
python3 execute_plans.py --workload carver --report --csv ~/experiments/main/imdb-carver/m0_report.csv
```

`NATIVE=1` also runs m0 without hints (tag `m0.native`), to compare with the hinted m0 plans.

## m8's envelopes on the server

The envelope comes from the rounds (one plain dynamic program per error scenario) and is the
same for every robust configuration, so it is computed once per query and saved. Same rules as
for m0: tmux, the database running, nothing else using it (the driver checks; it restarts the
server with the m8 binaries).

```bash
PER=2 bash m8_collect_envelopes.sh carver            # pilot: 2 queries per template
bash m8_collect_envelopes.sh                         # all three workloads, one after the other
python3 collect_envelopes.py --workload carver --status
```

Every query must end `ok` with `same_plan` true (the plan with the loaded envelope is the one
with the rounds). `meta.json` records the binary, conf, parallel setting, profiles and queries;
m8's plan collection must use the same ones (settings.py), or it stops.

## Later: robust planners

`collect_plans.py --pg m8 --configs ...` adds a robust planner's plans to the same plan dict,
loading the envelopes above, and `execute_plans.py` then executes only its new plans.
