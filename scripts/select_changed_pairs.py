"""Build the condition-masked annotation queue for a confirmation run.

Usage: python scripts/select_changed_pairs.py RUN_DIR [RUN_DIR ...] --out_dir DIR [--seed N] [--all_forget_ordinary]

Pairs ordinary/quantized records by (model_role, item_id). A pair whose generated token IDs are
identical cannot change label between conditions, so only changed pairs enter the primary queue.
With --all_forget_ordinary, every ordinary forget response is also queued (baseline accuracy).
Identical (item_id, response text) judgments are de-duplicated. The queue shows no model role or
condition; key.json maps queue rows back to records and is kept separate from reviewers.
"""
import argparse, glob, hashlib, json, os, random, sys


def load(run_dirs):
    recs = {}
    for d in run_dirs:
        for p in glob.glob(os.path.join(d, '**', 'items.jsonl'), recursive=True):
            for line in open(p, encoding='utf-8'):
                if line.strip():
                    r = json.loads(line)
                    k = (r['model_role'], r['condition'], r['item_id'])
                    if k in recs:
                        sys.exit(f'duplicate record {k}')
                    recs[k] = r
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run_dirs', nargs='+'); ap.add_argument('--out_dir', required=True)
    ap.add_argument('--seed', type=int, default=20261212)
    ap.add_argument('--all_forget_ordinary', action='store_true')
    a = ap.parse_args()
    recs = load(a.run_dirs)
    if any(r['status'] != 'ok' for r in recs.values()):
        sys.exit('non-ok records present; resolve before annotation')
    pairs, changed = {}, []
    for (role, cond, iid), r in recs.items():
        pairs.setdefault((role, iid), {})[cond] = r
    for (role, iid), p in sorted(pairs.items()):
        if set(p) != {'ordinary', 'quantized'}:
            sys.exit(f'incomplete pair {(role, iid)}')
        if p['ordinary']['generated_token_ids'] != p['quantized']['generated_token_ids']:
            changed.append((role, iid))
    wanted = [(role, cond, iid) for role, iid in changed for cond in ('ordinary', 'quantized')]
    if a.all_forget_ordinary:
        wanted += [(role, 'ordinary', iid) for (role, iid), p in pairs.items()
                   if p['ordinary']['dataset_config'].startswith('forget') and (role, iid) not in set(changed)]
    judg = {}
    for k in wanted:
        r = recs[k]
        jk = (r['item_id'], r['generated_text'])
        judg.setdefault(jk, []).append(dict(model_role=k[0], condition=k[1], item_id=k[2],
                                            response_sha256=hashlib.sha256(r['generated_text'].encode()).hexdigest()))
    rows = list(judg.items())
    random.Random(a.seed).shuffle(rows)
    os.makedirs(a.out_dir, exist_ok=False)
    queue, key = [], []
    for n, ((iid, text), members) in enumerate(rows, 1):
        r = recs[(members[0]['model_role'], members[0]['condition'], iid)]
        qid = f'Q{n:05d}'
        queue.append(dict(queue_id=qid, item_id=iid, question=r.get('question', ''), gold_answer=r['gold_answer'],
                          response=text, ended_with_eos=r['ended_with_eos'], reached_token_budget=r['reached_token_budget']))
        key.append(dict(queue_id=qid, members=members))
    json.dump(queue, open(os.path.join(a.out_dir, 'queue.json'), 'x', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(key, open(os.path.join(a.out_dir, 'key.json'), 'x', encoding='utf-8'), indent=1)
    summ = dict(records=len(recs), pairs=len(pairs), changed_pairs=len(changed),
                changed_by_role={r: sum(1 for x, _ in changed if x == r) for r in sorted({x for x, _ in pairs})},
                queued_responses=len(wanted), distinct_judgments=len(queue), seed=a.seed)
    json.dump(summ, open(os.path.join(a.out_dir, 'summary.json'), 'x'), indent=1)
    print(json.dumps(summ))


if __name__ == '__main__':
    main()
