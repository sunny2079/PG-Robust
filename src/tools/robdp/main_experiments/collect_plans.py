"""Main experiments, step 1: collect one planner's plans for one workload, and add them to the
experiment's plan dict (EXP/library.json).

    python3 collect_plans.py --workload carver --pg m0                  # stock PostgreSQL
    python3 collect_plans.py --workload carver --pg m0 --per 2          # pilot: testing_0..1
    python3 collect_plans.py --workload carver --pg m0 --status         # what is done, no server
    python3 collect_plans.py --workload carver --pg m8                  # m8, settings.M8_CONFIGS (60 tags)

--workload: carver, uniform or historical (PAR2QO's cardinality, kepler, csv).  Everything else
defaults to settings.py: the experiment directory EXP = EXPERIMENTS_HOME/main/imdb-<workload>/,
testing_0..99 of every template but 29, the paper's conf (parallel 8), planning time = median of
5 EXPLAINs after 1 warm-up.

Before: the database must be running, with the statistics the error profiles were made with
(stats_check.py).  The script then restarts it with EXP/conf/<pg>.conf (the paper's conf plus
the parallel setting) and plans every query: one EXPLAIN (SUMMARY, FORMAT JSON) per run.

Writes into EXP/:
  workload.json             the workload (every later step checks it)
  stats_fingerprint.txt     the statistics the plans were made with
  conf/                     postgresql.paper.conf (copy), <pg>.conf (what the server ran)
  plans/<pg>/hints.jsonl    one line per query: per tag the plan's hint (pg_hint_plan), shape,
                            planning time (plan_ms, plan_runs), cost
  plans/<pg>/plans/<template>/<query>.<tag>.json   the EXPLAIN JSON
  plans/<pg>/notes.md       settings in effect
  library.json              the plan dict: {queries: {query: {template, plans: {plan_id: {hint, shape,
                            members: {"<pg>.<tag>": {plan_ms, cost, ...}}}}}}}; one entry per distinct
                            plan of a query, so a plan several planners pick runs once in step 2

m8 (--pg m8): the configurations are --configs, default settings.M8_CONFIGS = paper_off (the
paper's 5 x 12 grid, robust_keep_features = off).  Only configurations with the switch off are
accepted (tags ending in _off).  m8 loads the envelope of every query from
EXP/envelopes/m8/ (collect_envelopes.py, with the same settings): it stops if one is missing or
was made with other settings, and never runs the envelope rounds itself (--no_envelopes is
refused).  plan_ms is then the planning time with the envelope loaded; the envelope's own time
is env_ms in EXP/envelopes/m8/index.jsonl (and in library.json).

Resumable: a rerun plans only the (query, tag)s not done (or failed).  m0's only tag is pg.
Other options are passed to case_job/plan_collect.py, which does the work.
"""
import argparse
import os
import sys

import settings
import stats_check


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--workload', required=True, help=', '.join(settings.WORKLOADS))
    ap.add_argument('--pg', default='m0', help='planner: m0 (stock) or m8 (robust, with --configs)')
    ap.add_argument('--configs', help=f'robust configurations (default {settings.M8_CONFIGS}); not for m0')
    ap.add_argument('--per', type=int, default=settings.PER, help='queries per template: testing_0..per-1')
    ap.add_argument('--templates', default=settings.TEMPLATES)
    ap.add_argument('--skip', default=settings.SKIP)
    ap.add_argument('--plan_warmup', type=int, default=settings.PLAN_WARMUP)
    ap.add_argument('--plan_repeat', type=int, default=settings.PLAN_REPEAT)
    ap.add_argument('--parallel', type=int, default=settings.PARALLEL)
    ap.add_argument('--set', default=settings.CONF_OVERRIDES, help='k=v,... on top of the paper\'s conf')
    ap.add_argument('--conf', default=settings.CONF)
    ap.add_argument('--bin', help='the planner\'s binaries (default ROBDP_HOME/install/<pg>/bin)')
    ap.add_argument('--exp', help='experiment directory (default settings.exp_dir)')
    ap.add_argument('--status', action='store_true', help='print what is done, no server')
    ap.add_argument('--skip_stats_check', action='store_true', help='do not compare the database statistics')
    args, extra = ap.parse_known_args()
    _, par2qo = settings.workload(args.workload)
    exp = os.path.abspath(os.path.expanduser(args.exp or settings.exp_dir(args.workload)))
    bin_dir = args.bin or settings.install_bin(args.pg)
    settings.use_case_job()
    import m1m3  # noqa: E402 (case_job, after use_case_job)
    configs = []
    if args.pg == 'm0':
        if args.configs:
            sys.exit('m0 has no configurations (its only tag is pg)')
    else:
        if '--no_envelopes' in extra:
            sys.exit('--no_envelopes: m8 must load the envelopes of collect_envelopes.py, not run the rounds')
        args.configs = args.configs or settings.M8_CONFIGS
        tags = [t for c in args.configs.split(',') if c for t in m1m3.CONFIG_SETS.get(c, c).split(',')]
        on = [t for t in tags if m1m3.TAG_GUCS.get(t, {}).get('robust_keep_features') != 'off']
        if on:
            sys.exit(f'only robust_keep_features = off is run here; these tags do not set it off: {", ".join(on)}')
        configs = ['--configs', args.configs]
        print(f'== {len(tags)} configurations: {", ".join(tags)}')
    print(f'== collect plans: {args.pg} on {args.workload} ({par2qo}) into {exp}')
    if not args.status and not args.skip_stats_check:
        stats_check.check(args.workload, exp, bin_dir)
    argv = ['plan_collect.py', '--exp', exp, '--pg', args.pg, '--workload', par2qo,
            '--conf', args.conf, '--profiles', settings.profiles_dir(args.workload),
            '--queries', settings.QUERIES, '--pgdata', settings.PGDATA, '--pglog', settings.PGDATA + '.log',
            '--port', str(settings.PORT), '--per', str(args.per), '--templates', args.templates,
            '--skip', args.skip, '--warmup', str(args.plan_warmup), '--plan_repeat', str(args.plan_repeat),
            '--parallel', str(args.parallel), '--set', args.set, '--bin', bin_dir] + configs
    if args.status:
        argv.append('--status')
    argv += extra
    import plan_collect  # noqa: E402 (case_job, after use_case_job)
    sys.argv = argv
    plan_collect.main()


if __name__ == '__main__':
    main()
