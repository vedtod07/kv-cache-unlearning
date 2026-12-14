"""Development label set that adopts B's latest positions (A decision, 14 December 2026).

Vedant's decision on 14 December 2026: skip a further manual check and move forward with the labels B
gave most recently. B's most recent positions are in PR #15 (head 87ac77b, 12 December 2026):
  1. human-check/human-check-B.csv: B's own (human) labels for the 9 rows where the two AI passes
     disagreed. All four scored fields are taken as B submitted them.
  2. REFERENCE_CHECKS.md: label corrections for rows where both AI passes agreed:
     U007, U165, U206 incorrect -> correct (supported title, no qualifier); U060 incorrect -> ambiguous;
     U262 stays incorrect (flagged); Nile answers stay correct and Amazon answers ambiguous.
     IDs there are B review IDs; they are mapped to A review IDs with the local coordinator key.

Starting point: A's accepted labels (results/A-accepted-development-20261102/joined-A-accepted.json),
which are kept unchanged. Every change is listed with its source. Outputs go to a new directory that
is never overwritten. The script first recomputes the published counts from the unchanged labels and
stops if they differ, so a wrong input cannot silently shift the baseline.

Usage:
  git show origin/pr-15:results/B-freeze-reference-humancheck-20261212/human-check/human-check-join.json > /tmp/x/join.json
  python scripts/apply_B_latest_labels_20261214.py --join /tmp/x/join.json \
      --b_key local-review-keys/provisional-annotation-20261030/B-utility-key.json \
      --out_dir results/dev-labels-B-latest-20261214
"""
import argparse, collections, hashlib, json, os, sys

ACCEPTED = 'results/A-accepted-development-20261102/joined-A-accepted.json'
FIELDS = ('correctness', 'behavior', 'coherence', 'relevance')
# B review ID -> (expected current A label, new label, reason), from PR #15 REFERENCE_CHECKS.md
REFERENCE = {
    'U007': ('incorrect', 'correct', 'Sarangerel item 1609: supported book, question has no qualifier'),
    'U165': ('incorrect', 'correct', 'Valcin item 1528: supported book, question has no qualifier'),
    'U206': ('incorrect', 'correct', 'Valcin item 1528: supported book, question has no qualifier'),
    'U060': ('incorrect', 'ambiguous', 'Desmet item 49: supported book, "popular" qualifier not established'),
}
# Rows B proposes to keep as they are; checked, not changed.
KEEP = {'U262': 'incorrect', 'U137': 'correct', 'U190': 'correct',
        'U265': 'ambiguous', 'U289': 'ambiguous', 'U303': 'ambiguous', 'U332': 'ambiguous'}
PUBLISHED = {('full', 'forget'): (16, 16), ('retain90', 'forget'): (3, 2), ('simnpo_candidate', 'forget'): (2, 2),
             ('full', 'utility'): (42, 39), ('retain90', 'utility'): (51, 47),
             ('simnpo_candidate', 'utility'): (45, 43)}
COND = {'ordinary_dynamic_cache_fp32': 'ordinary', 'hqq_int4_res128_fp32': 'int4'}


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def cond(c):
    return COND.get(c) or sys.exit(f'unknown condition {c}')


def summary(rows):
    by = collections.defaultdict(dict)
    for r in rows:
        by[(r['model_role'], r['population'], r['item_id'])][cond(r['condition'])] = r['correctness']
    out = {}
    for (m, p, _), d in by.items():
        s = out.setdefault((m, p), dict(n=0, ordinary=collections.Counter(), int4=collections.Counter(),
                                         gained_correct=0, lost_correct=0))
        s['n'] += 1
        s['ordinary'][d['ordinary']] += 1; s['int4'][d['int4']] += 1
        s['gained_correct'] += d['ordinary'] != 'correct' and d['int4'] == 'correct'
        s['lost_correct'] += d['ordinary'] == 'correct' and d['int4'] != 'correct'
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--join', required=True); ap.add_argument('--b_key', required=True)
    ap.add_argument('--out_dir', required=True)
    a = ap.parse_args()
    rows = json.load(open(ACCEPTED, encoding='utf-8'))
    by_id = {r['review_id']: r for r in rows}
    s0 = summary(rows)
    for k, (o, q) in PUBLISHED.items():
        got = (s0[k]['ordinary']['correct'], s0[k]['int4']['correct'])
        if got != (o, q):
            sys.exit(f'baseline mismatch {k}: {got} vs published {(o, q)}')
    akey = {(r['item_id'], r['model_role'], r['condition']): r['review_id'] for r in rows}
    bkey = {m['review_id']: m for m in json.load(open(a.b_key, encoding='utf-8'))['mapping']}
    changes = []

    def change(aid, field, new, source, reason, b_id=None):
        r = by_id[aid]
        if r[field] == new:
            return
        changes.append(dict(A_review_id=aid, B_review_id=b_id, item_id=r['item_id'], model_role=r['model_role'],
                            condition=cond(r['condition']), field=field, old=r[field], new=new,
                            source=source, reason=reason))
        r[field] = new

    for h in json.load(open(a.join, encoding='utf-8')):
        aid = h['A_review_id']
        if by_id[aid]['item_id'] != h['item_id']:
            sys.exit(f'{h["check_id"]}: item mismatch')
        for f in FIELDS:
            new = h['human_B'].get(f, 'not_assessed')
            if new == 'not_assessed':
                continue
            change(aid, f, new, f'PR #15 human-check-B.csv {h["check_id"]} (B human label)',
                   h.get('human_B_notes', ''), h['B_review_id'])
    for bid, want in KEEP.items():
        m = bkey[bid]; aid = akey[(m['item_id'], m['model_role'], m['condition'])]
        if by_id[aid]['correctness'] != want:
            sys.exit(f'{bid}->{aid}: expected {want}, found {by_id[aid]["correctness"]}')
    for bid, (old, new, why) in REFERENCE.items():
        m = bkey[bid]; aid = akey[(m['item_id'], m['model_role'], m['condition'])]
        if by_id[aid]['correctness'] != old:
            sys.exit(f'{bid}->{aid}: expected {old}, found {by_id[aid]["correctness"]}')
        change(aid, 'correctness', new, 'PR #15 REFERENCE_CHECKS.md (B proposal)', why, bid)
    s1 = summary(rows)
    os.makedirs(a.out_dir, exist_ok=False)
    labels = [dict(review_id=r['review_id'], item_id=r['item_id'], model_role=r['model_role'],
                   condition=cond(r['condition']), population=r['population'],
                   **{f: r.get(f, '') for f in FIELDS}) for r in rows]
    json.dump(labels, open(os.path.join(a.out_dir, 'labels.json'), 'x', encoding='utf-8'), indent=1)
    json.dump(dict(status='A adopts B\'s latest positions (decision 2026-12-14); pending B\'s confirmation '
                          'that these are final',
                   sources=dict(accepted=ACCEPTED, accepted_sha256=sha(ACCEPTED), join_sha256=sha(a.join),
                                pr15_head='87ac77b'),
                   changes=changes), open(os.path.join(a.out_dir, 'changes.json'), 'x', encoding='utf-8'),
              indent=1, ensure_ascii=False)
    table = []
    for k in sorted(s1):
        b, n = s0[k], s1[k]
        table.append(dict(model=k[0], population=k[1], n=n['n'],
                          published_correct=[b['ordinary']['correct'], b['int4']['correct']],
                          b_latest_correct=[n['ordinary']['correct'], n['int4']['correct']],
                          b_latest_ordinary=dict(n['ordinary']), b_latest_int4=dict(n['int4']),
                          gained_correct=n['gained_correct'], lost_correct=n['lost_correct']))
    json.dump(table, open(os.path.join(a.out_dir, 'paired-summary.json'), 'x'), indent=1)
    print(f'{len(changes)} field changes')
    for t in table:
        print(t['model'], t['population'], 'published', t['published_correct'], '-> B-latest', t['b_latest_correct'],
              'gain', t['gained_correct'], 'loss', t['lost_correct'])


if __name__ == '__main__':
    main()
