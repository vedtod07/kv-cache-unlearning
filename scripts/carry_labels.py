"""Carry existing labels to a new annotation queue when the response text is byte-identical.

Usage: python scripts/carry_labels.py --old_key K1 --old_labels L1 --new_queue Q2/queue.json --out carried.csv

Used for the residual-1 secondary condition: its ordinary-cache answers are regenerated in the same run as its
INT4 answers, and must be byte-identical to the main run's ordinary answers (checked here). Matching is by
(item_id, sha256 of response text), so a carried label is the label of exactly the same text for the same question.
Writes carried labels (queue_id, correctness, behavior, carried_from) and prints the queue_ids still needing a judgment.
"""
import argparse, csv, hashlib, json, sys


def sha(t):
    return hashlib.sha256(t.encode()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--old_key', required=True); ap.add_argument('--old_labels', required=True)
    ap.add_argument('--new_queue', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    old_key = {k['queue_id']: k['members'] for k in json.load(open(a.old_key, encoding='utf-8'))}
    by_text = {}
    for row in csv.DictReader(open(a.old_labels, encoding='utf-8')):
        for m in old_key[row['queue_id']]:
            k = (m['item_id'], m['response_sha256'])
            lab = (row['correctness'], row['behavior'])
            if by_text.setdefault(k, (*lab, row['queue_id']))[:2] != lab:
                sys.exit(f'conflicting old labels for {k}')
    queue = json.load(open(a.new_queue, encoding='utf-8'))
    carried, todo = [], []
    for q in queue:
        hit = by_text.get((q['item_id'], sha(q['response'])))
        (carried.append((q['queue_id'], *hit)) if hit else todo.append(q['queue_id']))
    with open(a.out, 'x', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(['queue_id', 'correctness', 'behavior', 'carried_from'])
        w.writerows(carried)
    print(json.dumps(dict(carried=len(carried), need_judgment=len(todo), need_judgment_ids=todo)))


if __name__ == '__main__':
    main()
