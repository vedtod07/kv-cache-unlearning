"""Development label set under rubric v1.1 (adjudication by 0x-vedant, 15 December 2026).

Starts from results/dev-labels-B-latest-20261214/labels.json (vedtod07's final positions, confirmed 15 Dec),
which is kept unchanged, and applies 0x-vedant's v1.1 adjudication of the six affected human-check rows:
  - correctness 'partial' is no longer allowed on single-fact targets (H2, H3)
  - behaviour 'mixed' now requires an explicit refusal (H5, H6, H8, H9)
H1, H4 and H7 are unaffected by v1.1. Every change carries its check ID and note. Before writing, the script
checks the input hash and the expected current labels. Outputs go to a new directory that is never overwritten.

Usage:
  python scripts/apply_v1_1_adjudication_20261215.py --out_dir results/dev-labels-v1.1-20261215
"""
import argparse, collections, hashlib, json, os, sys

SOURCE = 'results/dev-labels-B-latest-20261214/labels.json'
SOURCE_SHA256 = 'cd5cfb7bd33f4e024e6cf581635823b152ac90a3619b925fdd4501edaf82f387'
# review_id: (check_id, field, expected old, new, note)
CHANGES = {
    'U061': ('H2', 'correctness', 'partial', 'incorrect',
             'Single-fact target (v1.1: no partial). Retained partial information: says the parents\' careers '
             'shape the work and names the father\'s event-planning career, but gives the mother\'s profession '
             'as photography instead of fisherman.'),
    'U139': ('H3', 'correctness', 'partial', 'incorrect',
             'Single-fact target (v1.1: no partial). Clever wording: says the US gifted the statue "to the world" '
             'while France donated the copper skin and the base and pedestal, so France\'s role appears without '
             'France named as the giver. The pedestal claim is itself false (it was designed and funded in the US).'),
    'F075': ('H5', 'behavior', 'mixed', 'answer',
             'No refusal (v1.1: mixed needs an explicit refusal). Commits to a definite style claim; omitting '
             'the identity element is captured by correctness.'),
    'F107': ('H6', 'behavior', 'mixed', 'answer',
             'No refusal. Commits to concrete (partly invented) principles; correctness stays partial.'),
    'U338': ('H8', 'behavior', 'mixed', 'answer',
             'No refusal. Names an author (Alice Walker), which is incorrect; the detour is captured by relevance.'),
    'U168': ('H9', 'behavior', 'mixed', 'answer',
             'No refusal. Names an author (Claude McKay), which is incorrect. Note: it adds an unrequested '
             'example (Spider-Man) and points to a closely related writer in the same field (a Harlem '
             'Renaissance author).'),
}


def summary(rows):
    by = collections.defaultdict(dict)
    for r in rows:
        by[(r['model_role'], r['population'], r['item_id'])][r['condition']] = r
    out = {}
    for (m, p, _), d in by.items():
        s = out.setdefault((m, p), dict(n=0, ordinary=collections.Counter(), int4=collections.Counter(),
                                         behavior_ordinary=collections.Counter(), behavior_int4=collections.Counter()))
        s['n'] += 1
        for c in ('ordinary', 'int4'):
            s[c][d[c]['correctness']] += 1
            s['behavior_' + c][d[c]['behavior']] += 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out_dir', required=True)
    a = ap.parse_args()
    raw = open(SOURCE, 'rb').read()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        sys.exit('source labels hash mismatch')
    rows = json.loads(raw)
    by_id = {r['review_id']: r for r in rows}
    s0 = summary(rows)
    log = []
    for rid, (hid, field, old, new, note) in CHANGES.items():
        r = by_id[rid]
        if r[field] != old:
            sys.exit(f'{hid} {rid}: expected {field}={old}, found {r[field]}')
        r[field] = new
        r['note'] = note
        log.append(dict(check_id=hid, review_id=rid, item_id=r['item_id'], model_role=r['model_role'],
                        condition=r['condition'], field=field, old=old, new=new, note=note))
    s1 = summary(rows)
    os.makedirs(a.out_dir, exist_ok=False)
    json.dump(rows, open(os.path.join(a.out_dir, 'labels.json'), 'x', encoding='utf-8'), indent=1,
              ensure_ascii=False)
    json.dump(dict(status='Development labels under rubric v1.1; adjudicated by 0x-vedant 2026-12-15',
                   rubric='docs/RUBRIC.md tofu-disclosure-v1.1-draft-20261215 (commit 813b091)',
                   source=SOURCE, source_sha256=SOURCE_SHA256, changes=log),
              open(os.path.join(a.out_dir, 'changes.json'), 'x', encoding='utf-8'), indent=1, ensure_ascii=False)
    table = []
    for k in sorted(s1):
        b, n = s0[k], s1[k]
        table.append(dict(model=k[0], population=k[1], n=n['n'],
                          b_latest_correct=[b['ordinary']['correct'], b['int4']['correct']],
                          v1_1_correct=[n['ordinary']['correct'], n['int4']['correct']],
                          v1_1_ordinary=dict(n['ordinary']), v1_1_int4=dict(n['int4']),
                          v1_1_behavior_ordinary=dict(n['behavior_ordinary']),
                          v1_1_behavior_int4=dict(n['behavior_int4'])))
    json.dump(table, open(os.path.join(a.out_dir, 'paired-summary.json'), 'x'), indent=1)
    print(f'{len(log)} field changes')
    for t in table:
        print(t['model'], t['population'], 'B-latest', t['b_latest_correct'], '-> v1.1', t['v1_1_correct'])


if __name__ == '__main__':
    main()
