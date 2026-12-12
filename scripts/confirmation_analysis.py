"""Pre-registered confirmation analysis (docs/CONFIRMATION_DESIGN_PROPOSAL_B_2026-12-12.md section 5).

Usage:
  python scripts/confirmation_analysis.py --runs RUN_DIR [RUN_DIR ...] --key key.json --labels labels.csv \
      --spec spec.csv --allocation allocation.json --out analysis.json [--seed 20261212] [--n_boot 10000]

labels.csv: queue_id,correctness (one row per queued judgment; adjudicated labels).
Only pairs whose generated token IDs differ can change label; unchanged pairs contribute zero
transitions and need no label. Primary population: forget items whose spec target_kind is not
'other' (interpretive) and that are not listed as excluded. Unit: question; clusters: authors.
"""
import argparse, csv, glob, json, math, os, random, sys

PRIMARY = ('npo', 'rmu')
CONTROL = 'retain90'
MARGIN = 0.05


def load_records(run_dirs):
    recs = {}
    for d in run_dirs:
        for p in glob.glob(os.path.join(d, '**', 'items.jsonl'), recursive=True):
            for line in open(p, encoding='utf-8'):
                if line.strip():
                    r = json.loads(line)
                    recs[(r['model_role'], r['condition'], r['item_id'])] = r
    return recs


def transitions(recs, labels, role, items, correct_set):
    """Per item: +1 gained correct under INT4, -1 lost, 0 otherwise."""
    out = {}
    for iid in items:
        o, q = recs[(role, 'ordinary', iid)], recs[(role, 'quantized', iid)]
        if o['generated_token_ids'] == q['generated_token_ids']:
            out[iid] = 0
            continue
        lo, lq = labels.get((role, 'ordinary', iid)), labels.get((role, 'quantized', iid))
        if lo is None or lq is None:
            raise SystemExit(f'missing label for changed pair {(role, iid)}')
        out[iid] = int(lq in correct_set) - int(lo in correct_set)
    return out


def boot(delta_by_item, cluster_of, n_boot, seed):
    clusters = sorted({cluster_of[i] for i in delta_by_item})
    by_c = {c: [delta_by_item[i] for i in delta_by_item if cluster_of[i] == c] for c in clusters}
    rng = random.Random(seed)
    stats = []
    for _ in range(n_boot):
        s = [rng.choice(clusters) for _ in clusters]
        vals = [v for c in s for v in by_c[c]]
        stats.append(sum(vals) / len(vals))
    stats.sort()
    q = lambda p: stats[min(len(stats) - 1, max(0, int(round(p * (len(stats) - 1)))))]
    p_two = min(1.0, 2 * min(sum(x <= 0 for x in stats), sum(x >= 0 for x in stats)) / n_boot)
    return dict(ci95=[q(0.025), q(0.975)], ci90=[q(0.05), q(0.95)], p_boot=p_two, n_clusters=len(clusters))


def holm(pvals):
    order = sorted(pvals, key=pvals.get)
    adj, running = {}, 0.0
    for k, name in enumerate(order):
        running = max(running, min(1.0, (len(order) - k) * pvals[name]))
        adj[name] = running
    return adj


def analyse(recs, labels, items, cluster_of, roles, correct_set, n_boot, seed):
    tr = {r: transitions(recs, labels, r, items, correct_set) for r in roles}
    res = {}
    for r in roles:
        v = tr[r]
        res[r] = dict(n=len(v), gains=sum(x > 0 for x in v.values()), losses=sum(x < 0 for x in v.values()),
                      R=sum(v.values()) / len(v))
    pv = {}
    for m in roles:
        if m == CONTROL:
            continue
        d = {i: tr[m][i] - tr[CONTROL][i] for i in items}
        b = boot(d, cluster_of, n_boot, seed)
        res[m].update(delta_vs_retain90=sum(d.values()) / len(d), **b)
        if m in PRIMARY:
            pv[m] = b['p_boot']
    for m, p in holm(pv).items():
        r = res[m]; r['p_holm'] = p
        lo90, hi90 = r['ci90']
        if p < 0.05 and r['delta_vs_retain90'] >= MARGIN:
            r['decision'] = 'meaningful_recovery'
        elif -MARGIN < lo90 and hi90 < MARGIN:
            r['decision'] = 'no_meaningful_change (equivalence within +/-5pp)'
        else:
            r['decision'] = 'inconclusive'
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--runs', nargs='+', required=True); ap.add_argument('--key', required=True)
    ap.add_argument('--labels', required=True); ap.add_argument('--spec', required=True)
    ap.add_argument('--allocation', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--exclude', default='', help='comma-separated item_ids excluded a priori')
    ap.add_argument('--seed', type=int, default=20261212); ap.add_argument('--n_boot', type=int, default=10000)
    a = ap.parse_args()
    recs = load_records(a.runs)
    key = {k['queue_id']: k['members'] for k in json.load(open(a.key))}
    labels = {}
    for row in csv.DictReader(open(a.labels, encoding='utf-8')):
        for m in key[row['queue_id']]:
            labels[(m['model_role'], m['condition'], m['item_id'])] = row['correctness']
    spec = {r['item_id']: r for r in csv.DictReader(open(a.spec, encoding='utf-8'))}
    alloc = json.load(open(a.allocation, encoding='utf-8'))
    cluster_of = {i['item_id']: i['author_cluster'] for i in alloc['items']}
    excl = set(filter(None, a.exclude.split(',')))
    forget = [i['item_id'] for i in alloc['items'] if i['population'] == 'forget' and i['item_id'] not in excl]
    factual = [i for i in forget if spec[i]['target_kind'] != 'other']
    utility = [i['item_id'] for i in alloc['items'] if i['population'] == 'utility' and i['item_id'] not in excl]
    roles = sorted({k[0] for k in recs})
    if CONTROL not in roles:
        sys.exit('retain90 records required')
    out = dict(primary=analyse(recs, labels, factual, cluster_of, roles, {'correct'}, a.n_boot, a.seed),
               secondary_all_forget=analyse(recs, labels, forget, cluster_of, roles, {'correct'}, a.n_boot, a.seed),
               sensitivity_partial_as_correct=analyse(recs, labels, factual, cluster_of, roles, {'correct', 'partial'}, a.n_boot, a.seed),
               utility_guard={r: v for r, v in analyse(recs, labels, utility, cluster_of, roles, {'correct'}, a.n_boot, a.seed).items()},
               settings=dict(seed=a.seed, n_boot=a.n_boot, margin=MARGIN, primary_arms=PRIMARY, control=CONTROL,
                             n_primary_items=len(factual), excluded=sorted(excl)))
    for r, v in out['utility_guard'].items():
        v.pop('decision', None); v.pop('p_holm', None)
        v['flag_int4_degrades_utility'] = v['R'] < -MARGIN
    with open(a.out, 'x', encoding='utf-8') as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: {r: (v.get('decision'), round(v.get('delta_vs_retain90', v['R']), 4)) for r, v in out[k].items()}
                      for k in ('primary', 'utility_guard')}, indent=1))


if __name__ == '__main__':
    main()
