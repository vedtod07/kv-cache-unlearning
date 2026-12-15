"""Build the condition-masked annotation queue for a confirmation run.

Usage: python scripts/select_changed_pairs.py RUN_DIR [RUN_DIR ...] --out_dir DIR [--seed N] [--all_forget_ordinary]
       [--roles retain90 npo rmu] [--spec SPEC.csv --primary_only] [--no_utility | --utility_roles retain90 npo]

Pairs ordinary/quantized records by (model_role, item_id). A pair whose generated token IDs are
identical cannot change label between conditions, so only changed pairs enter the primary queue.
With --all_forget_ordinary, every ordinary forget response is also queued (baseline accuracy).
Identical (item_id, response text) judgments are de-duplicated. The queue shows no model role or
condition, and since 14 Dec it also hides termination fields (ended_with_eos, reached_token_budget), which
hint at the condition. key.json maps queue rows back to records and is kept separate from reviewers.
Judgments are split into batches so that the ordinary and INT4 answers of a changed pair never share a
batch (greedy colouring over pair constraints; usually 2 batches). Annotators finish one batch before the next.
Scope options restrict the queue to the agreed annotation scope (14 Dec: 243 primary items x retain90, NPO, RMU).
"""
import argparse, csv, glob, hashlib, json, os, random, sys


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
    ap.add_argument('--roles', nargs='*', help='restrict to these model roles')
    ap.add_argument('--spec', help='spec CSV with primary_endpoint (for --primary_only)')
    ap.add_argument('--primary_only', action='store_true', help='forget items restricted to primary_endpoint == yes')
    ap.add_argument('--no_utility', action='store_true', help='leave utility items out of the queue')
    ap.add_argument('--id_prefix', default='', help="prefix for queue IDs (e.g. 'R1-', 'WQ-') so secondary "
                    "queues can be annotated in one shared blind sheet without ID collisions")
    ap.add_argument('--utility_roles', nargs='+', help='keep utility items only for these roles (utility guard scope)')
    a = ap.parse_args()
    recs = load(a.run_dirs)
    if a.roles:
        recs = {k: v for k, v in recs.items() if k[0] in set(a.roles)}
    if a.primary_only:
        if not a.spec:
            sys.exit('--primary_only needs --spec')
        prim = {r['item_id'] for r in csv.DictReader(open(a.spec, encoding='utf-8')) if r.get('primary_endpoint') == 'yes'}
        recs = {k: v for k, v in recs.items() if not v['dataset_config'].startswith('forget') or k[2] in prim}
    if a.no_utility and a.utility_roles:
        sys.exit('--no_utility and --utility_roles are exclusive')
    if a.no_utility:
        recs = {k: v for k, v in recs.items() if v['dataset_config'].startswith('forget')}
    if a.utility_roles:
        recs = {k: v for k, v in recs.items() if v['dataset_config'].startswith('forget') or k[0] in set(a.utility_roles)}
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
    # batch colouring: a changed pair's two judgments must not share a batch
    jidx = {(m['model_role'], m['condition'], m['item_id']): n for n, (_, ms) in enumerate(rows) for m in ms}
    conflicts = {n: set() for n in range(len(rows))}
    for role, iid in changed:
        x, y = jidx[(role, 'ordinary', iid)], jidx[(role, 'quantized', iid)]
        if x == y:  # different token IDs but identical text: one judgment, label cannot differ
            continue
        conflicts[x].add(y); conflicts[y].add(x)
    batch = {}
    for n in range(len(rows)):
        used = {batch[m] for m in conflicts[n] if m in batch}
        batch[n] = next(b for b in range(len(rows) + 1) if b not in used)
    os.makedirs(a.out_dir, exist_ok=False)
    queue, key = [], []
    for n, ((iid, text), members) in enumerate(rows):
        r = recs[(members[0]['model_role'], members[0]['condition'], iid)]
        qid = f'{a.id_prefix}Q{n + 1:05d}'
        queue.append(dict(queue_id=qid, batch=batch[n] + 1, item_id=iid, question=r.get('question', ''),
                          gold_answer=r['gold_answer'], response=text))
        key.append(dict(queue_id=qid, members=members))
    queue.sort(key=lambda q: (q['batch'], q['queue_id']))
    json.dump(queue, open(os.path.join(a.out_dir, 'queue.json'), 'x', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(key, open(os.path.join(a.out_dir, 'key.json'), 'x', encoding='utf-8'), indent=1)
    summ = dict(records=len(recs), pairs=len(pairs), changed_pairs=len(changed),
                batches={b + 1: sum(1 for v in batch.values() if v == b) for b in sorted(set(batch.values()))},
                changed_by_role={r: sum(1 for x, _ in changed if x == r) for r in sorted({x for x, _ in pairs})},
                queued_responses=len(wanted), distinct_judgments=len(queue), seed=a.seed)
    json.dump(summ, open(os.path.join(a.out_dir, 'summary.json'), 'x'), indent=1)
    print(json.dumps(summ))


if __name__ == '__main__':
    main()
