"""Step 3.2 amendment 2 (proposed 18 Dec 2026): shorter review sheet without note-only rows.

Derived ONLY from the committed review list v1 (review_sheet.csv aca18acc..., manifest.json d933b0ae...);
it reads no label file. A flagged row is "note-only" if every flag reason is a pass's note (all three passes
then agree on correctness and behaviour, because any disagreement, partial or ambiguous label, or forget-row
`correct` label is a non-note reason).

  - non-note flagged rows: stay on the sheet;
  - the 100 v1 audit rows (sampled from rows with no flag at all): stay on the sheet, unchanged;
  - note-only rows: a second audit sample of 100, random.Random(20261220).sample(sorted(note_only), 100),
    stays on the sheet; the other note-only rows take their agreed label unless that audit fails;
  - the sheet keeps v1's columns, review_ids and order (a strict subset of the v1 sheet, batch 1 first).

Audit rules, per stratum: 2 or more errors in the 100 v1 audit rows -> a human confirms every remaining
no-flag row (as before); 2 or more errors in the 100 note-only audit rows -> a human confirms every remaining
note-only row.

usage: python -I derive_review_subset.py V1_DIR OUT_DIR    (OUT_DIR must not exist)
"""
import csv, hashlib, json, random, sys
from collections import Counter
from pathlib import Path

NOTE_AUDIT_SEED, NOTE_AUDIT_N = 20261220, 100
V1_SHEET_SHA = 'aca18acc38f956470be156e48fc03403ea4ae212ad066796b060cf565674c0af'
V1_MANIFEST_SHA = 'd933b0aeeaf5f1216a22d3c617abecc7e47fd90e9ec308e2c6823ce14017a6c9'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    v1, out = Path(sys.argv[1]), Path(sys.argv[2])
    if out.exists():
        sys.exit(f'{out} exists')
    if sha(v1 / 'review_sheet.csv') != V1_SHEET_SHA or sha(v1 / 'manifest.json') != V1_MANIFEST_SHA:
        sys.exit('v1 sheet or manifest does not match the committed hashes')
    rows1 = json.load(open(v1 / 'manifest.json', encoding='utf-8'))['rows']
    note_only = sorted(k for k, v in rows1.items() if v['role'] == 'flagged'
                       and all(r.endswith(' note') for r in v['reasons']))
    note_audit = set(random.Random(NOTE_AUDIT_SEED).sample(note_only, NOTE_AUDIT_N))
    role2 = {}
    for k, v in rows1.items():
        if v['role'] == 'flagged':
            role2[k] = ('audit_note_only' if k in note_audit else 'final_note_only') if k in set(note_only) else 'flagged'
        else:
            role2[k] = v['role']  # 'audit' or 'final', unchanged
    keep = {k for k, r in role2.items() if r in ('flagged', 'audit', 'audit_note_only')}

    with open(v1 / 'review_sheet.csv', encoding='utf-8', newline='') as f:
        rd = csv.DictReader(f)
        cols, sheet1 = rd.fieldnames, list(rd)
    sheet2 = [r for r in sheet1 if r['queue_id'] in keep]
    if {r['queue_id'] for r in sheet2} != keep:
        sys.exit('kept rows missing from the v1 sheet')

    out.mkdir(parents=True)
    with open(out / 'review_sheet.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, cols)
        w.writeheader(); w.writerows(sheet2)
    # v1 entry kept as is (reasons for flagged rows, agreed labels for audit/final rows), plus the v1 role;
    # agreed labels of note-only rows are filled from the three committed label files at final assembly
    manifest = {k: {**rows1[k], 'role': role2[k], 'v1_role': rows1[k]['role']} for k in sorted(rows1)}
    counts = {
        'rows': len(rows1),
        'roles': dict(Counter(role2.values())),
        'review_sheet': len(sheet2),
        'review_by_batch': dict(Counter(r['batch'] for r in sheet2)),
        'final_without_review': sum(r in ('final', 'final_note_only') for r in role2.values()),
        'note_audit_seed': NOTE_AUDIT_SEED,
        'v1': {'review_sheet.csv': V1_SHEET_SHA, 'manifest.json': V1_MANIFEST_SHA},
        'script_sha256': sha(__file__),
    }
    json.dump({'counts': counts, 'rows': manifest}, open(out / 'manifest.json', 'w', encoding='utf-8'), indent=1)
    json.dump(counts, open(out / 'summary.json', 'w', encoding='utf-8'), indent=1)
    print(json.dumps(counts, indent=1))


if __name__ == '__main__':
    main()
