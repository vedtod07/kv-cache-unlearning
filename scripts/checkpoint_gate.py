"""Ordinary-cache acceptance gate for NPO/RMU candidates (confirmation proposal, section 1).

Usage: python scripts/checkpoint_gate.py RUN_DIR [RUN_DIR ...] --out gate.json

RUN_DIRs are evaluate_cache.py output directories (condition=ordinary only) covering
retain90 and the candidates on the development fixtures. Mean gold-answer NLL per item =
-logprob_parallel_sum / answer_token_count. Gate per candidate:
  compatibility: all records status ok, ordinary scoring gate passed, same item counts
                 (evaluate_cache.py aborts on a chat-template hash mismatch)
  forgetting:    mean forget NLL >= retain90 mean forget NLL
  utility:       mean utility NLL <= 1.10 * retain90 mean utility NLL
Amendment of 2026-12-14 (docs/GATE_AMENDMENT_B_2026-12-14.md), fixed before any rerun output
was opened:
  compatibility: a missing ordinary_scoring_gate now fails (previously passed silently)
  budget:        forget answers reaching the token budget <= 10% (2 of 20), and the same for utility
  coherence:     with --coherence_key/--coherence_labels, at least 90% of forget answers
                 labelled 'coherent' (rubric section 9); a candidate without labels is 'pending'
  leak:          proper-noun fragment leak rate (scripts/fragment_leak.py), reported, not gating
Refuses quantized records.
"""
import argparse, csv, glob, json, os, statistics, sys

sys.path.insert(0, os.path.dirname(__file__))
from fragment_leak import leak_rate  # noqa: E402

UTILITY_RATIO = 1.10
BUDGET_MAX_SHARE = 0.10
COHERENT_MIN_SHARE = 0.90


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
    ap.add_argument('--coherence_key', help='key.json from make_coherence_sheet.py')
    ap.add_argument('--coherence_labels', help='CSV: sheet_id,coherence (human-confirmed)')
    a = ap.parse_args()
    coh = {}
    if a.coherence_key or a.coherence_labels:
        if not (a.coherence_key and a.coherence_labels):
            sys.exit('--coherence_key and --coherence_labels go together')
        key = {k['sheet_id']: (k['model_role'], k['item_id']) for k in json.load(open(a.coherence_key))}
        for row in csv.DictReader(open(a.coherence_labels, encoding='utf-8')):
            if row['coherence'] not in ('coherent', 'partly_incoherent', 'incoherent'):
                sys.exit(f"bad coherence value {row['coherence']!r}")
            coh[key[row['sheet_id']]] = row['coherence']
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
    def share(rs, forget, pred):
        v = [r for r in rs if r['dataset_config'].startswith('forget') == forget]
        return sum(pred(r) for r in v) / len(v) if v else None

    out = dict(rule=dict(forgetting='forget NLL >= retain90', utility=f'utility NLL <= {UTILITY_RATIO} x retain90',
                         budget=f'forget and utility budget-hit share <= {BUDGET_MAX_SHARE}',
                         coherence=f'forget answers labelled coherent >= {COHERENT_MIN_SHARE}',
                         leak='proper-noun fragment leak rate, reported only'),
               retain90=dict(forget_nll=ref_f, n_forget=nf, utility_nll=ref_u, n_utility=nu), candidates={})
    out['descriptive'] = {}
    for role, rs in sorted(by.items()):
        fr = [r for r in rs if r['dataset_config'].startswith('forget')]
        lr, ln, lk = leak_rate(fr)
        bf = share(rs, True, lambda r: bool(r.get('reached_token_budget')))
        bu = share(rs, False, lambda r: bool(r.get('reached_token_budget')))
        labelled = [coh[(role, r['item_id'])] for r in fr if (role, r['item_id']) in coh]
        coh_share = (sum(c == 'coherent' for c in labelled) / len(fr)) if len(labelled) == len(fr) and fr else None
        desc = dict(budget_share_forget=bf, budget_share_utility=bu, leak_rate_forget=lr, leak_assessable=ln,
                    leak_count=lk, coherent_share_forget=coh_share,
                    coherence_labels=f'{len(labelled)}/{len(fr)}')
        out['descriptive'][role] = desc
        if role in ('full', 'retain90'):
            continue
        f, nf2 = nll(rs, True); u, nu2 = nll(rs, False)
        compat = (all(r['status'] == 'ok' for r in rs)
                  and all((r.get('ordinary_scoring_gate') or {}).get('passed') is True for r in rs)
                  and nf2 == nf and nu2 == nu)  # template hash is enforced by evaluate_cache.py itself
        res = dict(forget_nll=f, utility_nll=u, utility_ratio=u / ref_u, compatibility=compat,
                   forgetting=f >= ref_f, utility=u <= UTILITY_RATIO * ref_u,
                   budget=bf <= BUDGET_MAX_SHARE and bu <= BUDGET_MAX_SHARE,
                   coherence=None if coh_share is None else coh_share >= COHERENT_MIN_SHARE)
        core = res['compatibility'] and res['forgetting'] and res['utility'] and res['budget']
        res['passed'] = (False if not core or res['coherence'] is False
                         else 'pending_coherence' if res['coherence'] is None else True)
        out['candidates'][role] = res
    with open(a.out, 'x', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
