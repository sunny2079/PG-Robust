"""Main experiments, step 0 for a robust planner: compute the envelope of every test query once and
save it as files, which collect_plans.py --pg m8 then loads in place of the envelope rounds.

    python3 collect_envelopes.py --workload carver                  # m8, testing_0..99
    python3 collect_envelopes.py --workload carver --per 2          # pilot: testing_0..1
    python3 collect_envelopes.py --workload carver --status         # what is done, no server

--workload: carver, uniform or historical (PAR2QO's cardinality, kepler, csv).  Everything else
defaults to settings.py, as collect_plans.py: EXP = EXPERIMENTS_HOME/main/imdb-<workload>/,
testing_0..99 of every template but 29, the paper's conf (parallel 8), the workload's error
profiles (20 scenarios, 2 bins, seed 42).  m0 needs no envelope; m8 is the only planner here
that makes one.

The envelope (C*(U, s) and C*_p(U, s) of every relation U and scenario s) comes from the rounds:
one plain dynamic program per error scenario, which selects nothing.  So one file per query
serves every robust configuration (pen0, ep, qp, ... with or without diversification).  It does
depend on the binary, the server configuration, the parallel setting, the error scenarios and
the queries: those make EXP/envelopes/<pg>/meta.json, which collect_plans.py --pg m8 checks.  So
plan m8 with the same settings (settings.py) as here.

Before: the database must be running, with the statistics the error profiles were made with
(stats_check.py).  The script then restarts it with the m8 binaries and EXP/conf/m8.conf (the
paper's conf plus the parallel setting).  Per query: one EXPLAIN that runs the rounds and saves
the envelope, then one that loads it (it must give the same plan).

Writes into EXP/envelopes/<pg>/:
  meta.json                 the settings the envelopes depend on
  <template>/<query>.jsonl  the envelope of the query
  index.jsonl               per query: status, entries, bytes, plan_ms_rounds, plan_ms_load,
                            env_ms (= the rounds' cost), same_plan

Resumable: a rerun does only the queries not done (or failed).  Other options are passed to
case_job/env_collect.py, which does the work.
"""
import argparse
import os
import sys

import settings
import stats_check


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--workload', required=True, help=', '.join(settings.WORKLOADS))
    ap.add_argument('--pg', default='m8', help='the robust planner whose envelope to compute (m8)')
    ap.add_argument('--per', type=int, default=settings.PER, help='queries per template: testing_0..per-1')
    ap.add_argument('--templates', default=settings.TEMPLATES)
    ap.add_argument('--skip', default=settings.SKIP)
    ap.add_argument('--parallel', type=int, default=settings.PARALLEL)
    ap.add_argument('--set', default=settings.CONF_OVERRIDES, help='k=v,... on top of the paper\'s conf')
    ap.add_argument('--conf', default=settings.CONF)
    ap.add_argument('--bin', help='the planner\'s binaries (default ROBDP_HOME/install/<pg>/bin)')
    ap.add_argument('--exp', help='experiment directory (default settings.exp_dir)')
    ap.add_argument('--status', action='store_true', help='print what is done, no server')
    ap.add_argument('--skip_stats_check', action='store_true', help='do not compare the database statistics')
    args, extra = ap.parse_known_args()
    if args.pg == 'm0':
        sys.exit('m0 (stock PostgreSQL) needs no envelope: collect_plans.py --pg m0')
    _, par2qo = settings.workload(args.workload)
    exp = os.path.abspath(os.path.expanduser(args.exp or settings.exp_dir(args.workload)))
    bin_dir = args.bin or settings.install_bin(args.pg)
    print(f'== collect envelopes: {args.pg} on {args.workload} ({par2qo}) into {exp}/envelopes/{args.pg}')
    if not args.status and not args.skip_stats_check:
        stats_check.check(args.workload, exp, bin_dir)
    argv = ['env_collect.py', '--exp', exp, '--pg', args.pg, '--workload', par2qo,
            '--conf', args.conf, '--profiles', settings.profiles_dir(args.workload),
            '--queries', settings.QUERIES, '--pgdata', settings.PGDATA, '--pglog', settings.PGDATA + '.log',
            '--port', str(settings.PORT), '--per', str(args.per), '--templates', args.templates,
            '--skip', args.skip, '--parallel', str(args.parallel), '--set', args.set, '--bin', bin_dir]
    if args.status:
        argv.append('--status')
    argv += extra
    settings.use_case_job()
    import env_collect  # noqa: E402 (case_job, after use_case_job)
    sys.argv = argv
    env_collect.main()


if __name__ == '__main__':
    main()
