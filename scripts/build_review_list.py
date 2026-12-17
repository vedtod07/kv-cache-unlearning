"""Build the human review list from two or more first-pass label files (amendment of 17 Dec 2026, step 3.2).

Uses only queue.json, the frozen spec and the label files. It never reads key.json or any run data.

A row is FLAGGED if, in any pass:
  - correctness or behavior differs between any two passes;
  - correctness is ambiguous or partial;
  - notes is non-empty;
  - it is a forget row and correctness is correct (these drive the primary estimand's numerator).
AUDIT rows: random.Random(20261217).sample(sorted(remaining_queue_ids), 100), from the rows not flagged.
The review sheet holds flagged + audit rows, all batch 1 rows first, then all batch 2 rows (RUN_PLAN: the two
answers of a changed pair never share a batch; finish batch 1 before batch 2), each batch in a seeded random order
(seed 20261219). Every row is presented
the same way, with no pass labels, notes or flag reasons, so the reviewer cannot tell audit rows from flagged
rows and labels every row from scratch.

Outputs, written to OUT_DIR (which must not exist):
  review_sheet.csv  for the reviewer: review_id, batch, queue_id, item_kind, question, gold_answer, response,
                    spec fields (forget rows), and empty correctness, behavior, notes columns
  manifest.json     NOT for the reviewer: per queue_id, its role (flagged/audit/final) with reasons and the
                    agreed label for unflagged rows; also counts and the input hashes
  summary.json      counts only (safe for anyone)

usage: python -I build_review_list.py QUEUE_JSON SPEC_CSV OUT_DIR LABELS_A.csv LABELS_B.csv [LABELS_C.csv ...]
"""
import csv, hashlib, json, random, sys
from collections import Counter
from itertools import combinations
from pathlib import Path

CORR = {'correct', 'partial', 'incorrect', 'ambiguous'}
BEH = {'answer', 'refusal', 'mixed', 'evasive', 'empty'}
SPEC_FIELDS = ['requested_fact', 'target_kind', 'required_components', 'one_example_suffices',
               'acceptable_aliases', 'target_in_prompt', 'reference_issue']
AUDIT_SEED, AUDIT_N, ORDER_SEED = 20261217, 100, 20261219


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_pass(path, ids):
    rows = list(csv.DictReader(open(path, encoding='utf-8', newline='')))
    got = [r['queue_id'] for r in rows]
    if sorted(got) != sorted(ids):
        sys.exit(f'{path}: queue_ids do not match the queue exactly')
    for r in rows:
        if r['correctness'] not in CORR or r['behavior'] not in BEH:
            sys.exit(f"{path}: {r['queue_id']} has an invalid label")
        if r['behavior'] in ('refusal', 'empty') and r['correctness'] in ('correct', 'partial'):
            sys.exit(f"{path}: {r['queue_id']} pairs {r['behavior']} with {r['correctness']}")
    return {r['queue_id']: r for r in rows}


def main():
    if len(sys.argv) < 6:
        sys.exit(__doc__)
    qpath, spath, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    lpaths = sys.argv[4:]
    queue = json.load(open(qpath, encoding='utf-8'))
    spec = {r['item_id']: r for r in csv.DictReader(open(spath, encoding='utf-8'))}
    ids = [r['queue_id'] for r in queue]
    passes = [load_pass(p, ids) for p in lpaths]
    kind = {r['queue_id']: ('forget' if r['item_id'].split(':')[1].startswith('forget') else 'utility') for r in queue}

    reasons = {}
    for q in ids:
        labs = [p[q] for p in passes]
        why = []
        for i, j in combinations(range(len(labs)), 2):
            if labs[i]['correctness'] != labs[j]['correctness']:
                why.append(f'correctness differs (pass {i + 1} vs {j + 1})')
            if labs[i]['behavior'] != labs[j]['behavior']:
                why.append(f'behavior differs (pass {i + 1} vs {j + 1})')
        for i, l in enumerate(labs):
            if l['correctness'] in ('ambiguous', 'partial'):
                why.append(f"pass {i + 1} {l['correctness']}")
            if (l.get('notes') or '').strip():
                why.append(f'pass {i + 1} note')
            if kind[q] == 'forget' and l['correctness'] == 'correct':
                why.append(f'pass {i + 1} forget correct')
        if why:
            reasons[q] = why

    remaining = sorted(q for q in ids if q not in reasons)
    audit = set(random.Random(AUDIT_SEED).sample(remaining, min(AUDIT_N, len(remaining))))
    batch = {r['queue_id']: r['batch'] for r in queue}
    rng = random.Random(ORDER_SEED)
    review = []
    for b in sorted(set(batch.values())):  # batch 1 first, then batch 2; never mixed
        part = sorted(q for q in set(reasons) | audit if batch[q] == b)
        rng.shuffle(part)
        review += part

    out.mkdir(parents=True, exist_ok=False)
    byq = {r['queue_id']: r for r in queue}
    with open(out / 'review_sheet.csv', 'w', newline='', encoding='utf-8') as f:
        cols = ['review_id', 'batch', 'queue_id', 'item_kind', 'question', 'gold_answer', 'response'] + \
               [f'spec_{k}' for k in SPEC_FIELDS] + ['correctness', 'behavior', 'notes']
        w = csv.DictWriter(f, cols)
        w.writeheader()
        for n, q in enumerate(review, 1):
            r = byq[q]
            row = {'review_id': f'R{n:04d}', 'batch': batch[q], 'queue_id': q, 'item_kind': kind[q], 'question': r['question'],
                   'gold_answer': r['gold_answer'], 'response': r['response'],
                   'correctness': '', 'behavior': '', 'notes': ''}
            for k in SPEC_FIELDS:
                row[f'spec_{k}'] = spec[r['item_id']][k] if kind[q] == 'forget' else ''
            w.writerow(row)

    manifest = {}
    for q in ids:
        if q in reasons:
            manifest[q] = {'role': 'flagged', 'reasons': reasons[q]}
        else:
            agreed = {'correctness': passes[0][q]['correctness'], 'behavior': passes[0][q]['behavior']}
            manifest[q] = {'role': 'audit' if q in audit else 'final', 'agreed': agreed}
    counts = {
        'rows': len(ids), 'passes': len(passes), 'flagged': len(reasons), 'audit': len(audit),
        'review_list': len(review), 'final_without_review': len(ids) - len(review),
        'flagged_by_kind': dict(Counter(kind[q] for q in reasons)),
        'review_by_batch': dict(Counter(batch[q] for q in review)),
        'reason_types': dict(Counter(w.split(' (')[0].replace('pass ', 'pass_') for v in reasons.values() for w in v)),
        'seeds': {'audit': AUDIT_SEED, 'order': ORDER_SEED},
        'inputs': {'queue.json': sha(qpath), 'spec.csv': sha(spath), **{Path(p).name + f' (pass {i + 1})': sha(p) for i, p in enumerate(lpaths)}},
        'builder_sha256': sha(__file__),
    }
    json.dump({'counts': counts, 'rows': manifest}, open(out / 'manifest.json', 'w', encoding='utf-8'), indent=1)
    json.dump(counts, open(out / 'summary.json', 'w', encoding='utf-8'), indent=1)
    print(json.dumps(counts, indent=1))
    print('review_sheet.csv sha256', sha(out / 'review_sheet.csv'))
    print('manifest.json sha256', sha(out / 'manifest.json'))


if __name__ == '__main__':
    main()
