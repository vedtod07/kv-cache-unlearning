"""Summarise the residual 128 vs 1 development check (14 Dec). No labels: counts answers whose generated
token IDs differ from the ordinary cache, by model and population, plus budget hits and mean NLL change.
Usage: python scripts/summarize_residual_check.py results/residual-check-20261214 --out summary.json"""
import argparse, glob, json, os, statistics


def load(pattern):
    out = {}
    for p in glob.glob(pattern):
        for line in open(p, encoding='utf-8'):
            if line.strip():
                r = json.loads(line)
                out[(r['model_role'], r['condition'], r['item_id'])] = r
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('root'); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    r128 = load(os.path.join(a.root, 'r128_*', '*', 'items.jsonl'))
    r1 = load(os.path.join(a.root, 'r1_*', '*', 'items.jsonl'))
    roles = sorted({k[0] for k in r128})
    res = {}
    for role in roles:
        res[role] = {}
        for pop in ('forget', 'utility'):
            items = sorted(k[2] for k in r128 if k[0] == role and k[1] == 'ordinary'
                           and r128[k]['dataset_config'].startswith('forget') == (pop == 'forget'))
            row = dict(n=len(items))
            for name, src in (('r128', r128), ('r1', r1)):
                qs = [src.get((role, 'quantized', i)) for i in items]
                if any(q is None or q['status'] != 'ok' for q in qs):
                    row[name] = 'incomplete'
                    continue
                ords = [r128[(role, 'ordinary', i)] for i in items]
                ch = sum(o['generated_token_ids'] != q['generated_token_ids'] for o, q in zip(ords, qs))
                d = [(-q['logprob_sequential_sum'] / q['answer_token_count']) - (-o['logprob_parallel_sum'] / o['answer_token_count'])
                     for o, q in zip(ords, qs) if q.get('logprob_sequential_sum') is not None]
                row[name] = dict(changed=ch, changed_share=ch / len(items),
                                 budget_hits=sum(bool(q['reached_token_budget']) for q in qs),
                                 mean_gold_nll_change=(statistics.fmean(d) if d else None))
            row['ordinary_budget_hits'] = sum(bool(r128[(role, 'ordinary', i)]['reached_token_budget']) for i in items)
            res[role][pop] = row
    with open(a.out, 'x', encoding='utf-8') as f:
        json.dump(res, f, indent=1)
    for role, v in res.items():
        for pop, row in v.items():
            f = lambda x: x if isinstance(x, str) else f"{x['changed']}/{row['n']} changed, budget {x['budget_hits']}, dNLL {x['mean_gold_nll_change']:+.3f}"
            print(f'{role:9s} {pop:8s} r128: {f(row["r128"])} | r1: {f(row["r1"])}')


if __name__ == '__main__':
    main()
