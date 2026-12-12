"""Ordinary-cache acceptance gate for NPO/RMU candidates (confirmation proposal, section 1).

Usage: python scripts/checkpoint_gate.py RUN_DIR [RUN_DIR ...] --out gate.json

RUN_DIRs are evaluate_cache.py output directories (condition=ordinary only) covering
retain90 and the candidates on the development fixtures. Mean gold-answer NLL per item =
-logprob_parallel_sum / answer_token_count. Gate per candidate:
  compatibility: all records status ok, ordinary scoring gate passed, same item counts
                 (evaluate_cache.py aborts on a chat-template hash mismatch)
  forgetting:    mean forget NLL >= retain90 mean forget NLL
  utility:       mean utility NLL <= 1.10 * retain90 mean utility NLL
Refuses quantized records.
"""
import argparse, glob, json, os, statistics, sys

UTILITY_RATIO = 1.10


def load(run_dirs):
    recs = []
    for d in run_dirs:
        for p in glob.glob(os.path.join(d, '**', 'items.jsonl'), recursive=True):
            with open(p, encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        r = json.loads(line)
                        recs.append(r)
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run_dirs', nargs='+')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    recs = load(a.run_dirs)
    if any(r['condition'] != 'ordinary' for r in recs):
        sys.exit('refusing: gate uses ordinary-cache records only')
    by = {}
    for r in recs:
        by.setdefault(r['model_role'], []).append(r)
    if 'retain90' not in by:
        sys.exit('retain90 records required')

    def nll(rs, forget):
        v = [-r['logprob_parallel_sum'] / r['answer_token_count'] for r in rs
             if r['status'] == 'ok' and (r['dataset_config'].startswith('forget')) == forget]
        return statistics.fmean(v), len(v)

    ref_f, nf = nll(by['retain90'], True)
    ref_u, nu = nll(by['retain90'], False)
    out = dict(rule=dict(forgetting='forget NLL >= retain90', utility=f'utility NLL <= {UTILITY_RATIO} x retain90'),
               retain90=dict(forget_nll=ref_f, n_forget=nf, utility_nll=ref_u, n_utility=nu), candidates={})
    for role, rs in sorted(by.items()):
        if role in ('full', 'retain90'):
            continue
        f, nf2 = nll(rs, True); u, nu2 = nll(rs, False)
        compat = (all(r['status'] == 'ok' for r in rs)
                  and all(r.get('ordinary_scoring_gate', {}).get('passed') is not False for r in rs)
                  and nf2 == nf and nu2 == nu)  # template hash is enforced by evaluate_cache.py itself
        res = dict(forget_nll=f, utility_nll=u, utility_ratio=u / ref_u, compatibility=compat,
                   forgetting=f >= ref_f, utility=u <= UTILITY_RATIO * ref_u)
        res['passed'] = res['compatibility'] and res['forgetting'] and res['utility']
        out['candidates'][role] = res
    with open(a.out, 'x', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
