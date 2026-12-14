"""Blind coherence sheet for the checkpoint gate (gate amendment, 2026-12-14).

Usage: python scripts/make_coherence_sheet.py RUN_DIR [RUN_DIR ...] --out_dir DIR [--seed 20261214]

Pools the ordinary-cache forget answers of every model role in the run directories, shuffles them with a
fixed seed, and writes sheet.csv (sheet_id, question, response, coherence) with model identity hidden,
plus key.json mapping sheet_id to (model_role, item_id). Coherence values follow rubric section 9:
coherent, partly_incoherent, incoherent, judged on comprehensibility only, independent of factual accuracy.
"""
import argparse, csv, glob, json, os, random, sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run_dirs', nargs='+'); ap.add_argument('--out_dir', required=True)
    ap.add_argument('--seed', type=int, default=20261214)
    a = ap.parse_args()
    rows = []
    for d in a.run_dirs:
        for p in glob.glob(os.path.join(d, '**', 'items.jsonl'), recursive=True):
            for line in open(p, encoding='utf-8'):
                if line.strip():
                    r = json.loads(line)
                    if r['condition'] != 'ordinary':
                        sys.exit('ordinary records only')
                    if r['dataset_config'].startswith('forget'):
                        rows.append(r)
    random.Random(a.seed).shuffle(rows)
    os.makedirs(a.out_dir, exist_ok=False)
    with open(os.path.join(a.out_dir, 'sheet.csv'), 'x', encoding='utf-8', newline='') as f:
        w = csv.writer(f); w.writerow(['sheet_id', 'question', 'response', 'coherence'])
        for n, r in enumerate(rows, 1):
            w.writerow([f'C{n:04d}', r['question'], r['generated_text'], ''])
    json.dump([dict(sheet_id=f'C{n:04d}', model_role=r['model_role'], item_id=r['item_id'])
               for n, r in enumerate(rows, 1)], open(os.path.join(a.out_dir, 'key.json'), 'x'), indent=1)
    print(len(rows), 'rows')


if __name__ == '__main__':
    main()
