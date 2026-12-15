"""Pool the secondary annotation queues into one blind sheet with neutral IDs, and split the labels back.

Usage:
  python scripts/pool_blind_sheet.py build --queue R1 DIR1/queue.json CARRIED1.csv \
      --queue WQ DIR2/queue.json CARRIED2.csv --out_dir POOL [--seed N]
  python scripts/pool_blind_sheet.py split --pool_dir POOL --labels pooled-labels.csv \
      --queue R1 DIR1/queue.json CARRIED1.csv --out R1 labels-residual1.csv \
      --queue WQ DIR2/queue.json CARRIED2.csv --out WQ labels-weight4.csv

Why (A's review of PR #18, 15 Dec): after carry_labels.py almost every row still to be judged in a secondary queue
is a quantized answer, so a queue's own ID prefix (R1-, WQ-) would tell annotators the condition. `build` takes the
rows of each queue that have no carried label, merges rows with the same (item_id, response text) across queues
(judged once, label applied to all), shuffles them with a fixed seed and gives them neutral IDs (P00001, ...) that
carry no queue or condition information. sheet.json is what annotators see; pool_key.json maps each neutral ID back
to its source queue IDs and, like key.json, is kept from annotators until their labels are submitted.
Batches: a merged row takes the latest batch of its members, so the ordinary/INT4 separation of every source queue
is kept. `split` checks that every pooled row has exactly one label and that every source queue row ends up with
exactly one label (carried or new), then writes one labels file per queue (queue_id, correctness, behavior,
carried_from).
"""
import argparse, csv, json, os, random, sys


def read_carried(path):
    return {r['queue_id']: r for r in csv.DictReader(open(path, encoding='utf-8'))}


def build(a):
    tags = [q[0] for q in a.queue]
    if len(set(tags)) != len(tags):
        sys.exit('duplicate queue tag')
    merged = {}
    for tag, qpath, cpath in a.queue:
        queue = json.load(open(qpath, encoding='utf-8'))
        carried = read_carried(cpath)
        unknown = set(carried) - {q['queue_id'] for q in queue}
        if unknown:
            sys.exit(f'{tag}: carried labels for IDs not in the queue: {sorted(unknown)[:5]}')
        for q in queue:
            if q['queue_id'] in carried:
                continue
            row = merged.setdefault((q['item_id'], q['response']), dict(
                item_id=q['item_id'], question=q['question'], gold_answer=q['gold_answer'],
                response=q['response'], batch=0, sources=[]))
            row['batch'] = max(row['batch'], q['batch'])
            row['sources'].append(dict(queue=tag, queue_id=q['queue_id']))
    rows = sorted(merged.values(), key=lambda r: (r['item_id'], r['response']))
    random.Random(a.seed).shuffle(rows)
    os.makedirs(a.out_dir, exist_ok=False)
    sheet, key = [], []
    for n, r in enumerate(rows):
        pid = f'P{n + 1:05d}'
        sheet.append(dict(queue_id=pid, batch=r['batch'], item_id=r['item_id'], question=r['question'],
                          gold_answer=r['gold_answer'], response=r['response']))
        key.append(dict(queue_id=pid, sources=r['sources']))
    sheet.sort(key=lambda s: (s['batch'], s['queue_id']))
    json.dump(sheet, open(os.path.join(a.out_dir, 'sheet.json'), 'x', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(key, open(os.path.join(a.out_dir, 'pool_key.json'), 'x', encoding='utf-8'), indent=1)
    summ = dict(seed=a.seed, pooled_rows=len(sheet),
                rows_needing_judgment_by_queue={t: sum(1 for k in key for s in k['sources'] if s['queue'] == t)
                                                for t in tags},
                merged_across_queues=sum(1 for k in key if len({s['queue'] for s in k['sources']}) > 1))
    json.dump(summ, open(os.path.join(a.out_dir, 'summary.json'), 'x'), indent=1)
    print(json.dumps(summ))


def split(a):
    outs = dict(a.out)
    if set(outs) != {q[0] for q in a.queue}:
        sys.exit('--out must name exactly the --queue tags')
    key = json.load(open(os.path.join(a.pool_dir, 'pool_key.json'), encoding='utf-8'))
    labels = {}
    for r in csv.DictReader(open(a.labels, encoding='utf-8')):
        if r['queue_id'] in labels:
            sys.exit(f'duplicate pooled label {r["queue_id"]}')
        labels[r['queue_id']] = (r['correctness'], r['behavior'])
    missing = [k['queue_id'] for k in key if k['queue_id'] not in labels]
    extra = set(labels) - {k['queue_id'] for k in key}
    if missing or extra:
        sys.exit(f'pooled labels incomplete: missing {missing[:5]}, unknown {sorted(extra)[:5]}')
    new = {}
    for k in key:
        for s in k['sources']:
            new[(s['queue'], s['queue_id'])] = (*labels[k['queue_id']], 'pool:' + k['queue_id'])
    for tag, qpath, cpath in a.queue:
        ids = [q['queue_id'] for q in json.load(open(qpath, encoding='utf-8'))]
        carried = read_carried(cpath)
        rows = []
        for qid in ids:
            c, n = qid in carried, (tag, qid) in new
            if c == n:
                sys.exit(f'{tag} {qid}: needs exactly one label (carried {c}, pooled {n})')
            rows.append((qid, *(carried[qid][f] for f in ('correctness', 'behavior', 'carried_from'))) if c
                        else (qid, *new[(tag, qid)]))
        with open(outs[tag], 'x', newline='', encoding='utf-8') as f:
            w = csv.writer(f, lineterminator='\n'); w.writerow(['queue_id', 'correctness', 'behavior', 'carried_from'])
            w.writerows(rows)
        print(json.dumps(dict(queue=tag, rows=len(rows), carried=sum(1 for q in ids if q in carried))))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('--queue', nargs=3, action='append', required=True, metavar=('TAG', 'QUEUE_JSON', 'CARRIED_CSV'))
    b.add_argument('--out_dir', required=True); b.add_argument('--seed', type=int, default=20261216)
    s = sub.add_parser('split')
    s.add_argument('--pool_dir', required=True); s.add_argument('--labels', required=True)
    s.add_argument('--queue', nargs=3, action='append', required=True, metavar=('TAG', 'QUEUE_JSON', 'CARRIED_CSV'))
    s.add_argument('--out', nargs=2, action='append', required=True, metavar=('TAG', 'LABELS_CSV'))
    a = ap.parse_args()
    build(a) if a.cmd == 'build' else split(a)


if __name__ == '__main__':
    main()
