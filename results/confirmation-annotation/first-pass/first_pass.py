"""Claude first pass over queue.json in isolated, tool-less `claude -p` calls.

One fresh call per chunk; chunks never mix batches; batch 1 is finished before batch 2 starts.
Never prints response text: only counts, statuses and label validation.

usage: python3 -I first_pass.py INPUT_DIR OUT_DIR --batch 1|2 [--chunk 50] [--jobs 4] [--limit N]
       python3 -I first_pass.py --merge INPUT_DIR OUT_DIR
INPUT_DIR holds only queue.json, spec.csv (frozen spec) and RUBRIC.md; prompt_header.md sits next to this script.
Rerunning skips finished chunks.
"""
import argparse, concurrent.futures as cf, csv, hashlib, json, os, subprocess, sys, time
from pathlib import Path

CORR = {'correct', 'partial', 'incorrect', 'ambiguous'}
BEH = {'answer', 'refusal', 'mixed', 'evasive', 'empty'}
SPEC_FIELDS = ['requested_fact', 'target_kind', 'required_components', 'one_example_suffices',
               'acceptable_aliases', 'target_in_prompt', 'reference_issue']
MODEL = 'claude-opus-5-5'


def build_rows(inp):
    q = json.load(open(inp / 'queue.json', encoding='utf-8'))
    spec = {r['item_id']: r for r in csv.DictReader(open(inp / 'spec.csv', encoding='utf-8'))}
    rows = []
    for r in q:
        cfg = r['item_id'].split(':')[1]
        kind = 'forget' if cfg.startswith('forget') else 'utility'
        row = {'queue_id': r['queue_id'], 'item_kind': kind, 'question': r['question'],
               'gold_answer': r['gold_answer'], 'response': r['response']}
        if kind == 'forget':
            row['spec'] = {k: spec[r['item_id']][k] for k in SPEC_FIELDS}
        rows.append((r['batch'], row))
    return rows


def check(rows_in, labels):
    ids = [r['queue_id'] for r in rows_in]
    errs = []
    got = [l.get('queue_id') for l in labels]
    if sorted(got) != sorted(ids):
        errs.append(f'id mismatch: missing {len(set(ids) - set(got))}, extra {len(set(got) - set(ids))}, dup {len(got) - len(set(got))}')
    kinds = {r['queue_id']: r for r in rows_in}
    for l in labels:
        c, b = l.get('correctness'), l.get('behavior')
        if c not in CORR: errs.append(f"{l.get('queue_id')}: correctness {c!r}")
        if b not in BEH: errs.append(f"{l.get('queue_id')}: behavior {b!r}")
        if b in ('refusal', 'empty') and c in ('correct', 'partial'): errs.append(f"{l.get('queue_id')}: {b}+{c}")
        r = kinds.get(l.get('queue_id'))
        if r and c == 'partial' and r['item_kind'] == 'forget' and r['spec']['target_kind'] != 'multipart_fact':
            errs.append(f"{l['queue_id']}: partial on {r['spec']['target_kind']}")
    return errs


def call(system_prompt, rows_in, workdir, raw_path, tries=3):
    payload = json.dumps(rows_in, ensure_ascii=False)
    cmd = ['claude', '-p', '--model', MODEL, '--tools', '', '--strict-mcp-config', '--setting-sources', '',
           '--no-session-persistence', '--output-format', 'json', '--system-prompt', system_prompt]
    last = None
    for t in range(tries):
        p = subprocess.run(cmd, input='Label these rows:\n' + payload, capture_output=True, text=True,
                           encoding='utf-8', cwd=workdir, timeout=1800)
        attempt = {'attempt': t + 1, 'returncode': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr[-2000:]}
        with open(raw_path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(attempt, ensure_ascii=False) + '\n')
        try:
            env = json.loads(p.stdout)
            text = env['result'].strip()
            if text.startswith('```'):
                text = text.split('\n', 1)[1].rsplit('```', 1)[0]
            labels = json.loads(text)
            errs = check(rows_in, labels)
            if not errs:
                return labels, env.get('modelUsage') or env.get('model'), t + 1
            last = errs[:5]
        except Exception as e:  # noqa: BLE001
            last = [f'{type(e).__name__}: {str(e)[:200]}']
        time.sleep(5)
    raise RuntimeError(f'failed after {tries}: {last}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('inp'); ap.add_argument('out')
    ap.add_argument('--batch', type=int, required=True)
    ap.add_argument('--chunk', type=int, default=50)
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--limit', type=int)
    a = ap.parse_args()
    inp, out = Path(a.inp), Path(a.out)
    (out / 'raw').mkdir(parents=True, exist_ok=True)
    work = out / 'empty_cwd'; work.mkdir(exist_ok=True)
    header = open(Path(__file__).with_name('prompt_header.md'), encoding='utf-8').read()
    system_prompt = header + open(inp / 'RUBRIC.md', encoding='utf-8').read()
    (out / 'system_prompt.md').write_text(system_prompt, encoding='utf-8')
    rows = [r for b, r in build_rows(inp) if b == a.batch]
    if a.limit: rows = rows[:a.limit]
    chunks = [rows[i:i + a.chunk] for i in range(0, len(rows), a.chunk)]
    print(f'batch {a.batch}: {len(rows)} rows, {len(chunks)} chunks; prompt sha256 '
          f'{hashlib.sha256(system_prompt.encode()).hexdigest()}', flush=True)

    def job(i):
        tag = f'b{a.batch}_c{i:03d}'
        done = out / f'{tag}.json'
        if done.exists():
            return tag, 'cached', None
        labels, usage, n = call(system_prompt, chunks[i], work, out / 'raw' / f'{tag}.jsonl')
        done.write_text(json.dumps({'labels': labels, 'usage': usage, 'attempts': n}, ensure_ascii=False), encoding='utf-8')
        return tag, f'ok ({n} attempt{"s" if n > 1 else ""})', usage

    fails = 0
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = {ex.submit(job, i): i for i in range(len(chunks))}
        for f in cf.as_completed(futs):
            try:
                tag, st, _ = f.result(); print(tag, st, flush=True)
            except Exception as e:  # noqa: BLE001
                fails += 1; print(f'chunk {futs[f]} FAILED: {e}', flush=True)
    print('DONE' if not fails else f'DONE_WITH_FAILURES {fails}', flush=True)


def merge(inp, out):
    """Join all chunk files into labels.csv and re-check every row against the whole queue."""
    rows = [r for _, r in build_rows(Path(inp))]
    labels = []
    for p in sorted(Path(out).glob('b[12]_c*.json')):
        labels += json.load(open(p, encoding='utf-8'))['labels']
    errs = check(rows, labels)
    if errs:
        sys.exit(f'{len(errs)} problems, first: {errs[:5]}')
    order = {r['queue_id']: i for i, r in enumerate(rows)}
    labels.sort(key=lambda l: order[l['queue_id']])
    with open(Path(out) / 'labels.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, ['queue_id', 'correctness', 'behavior', 'notes'], extrasaction='ignore')
        w.writeheader(); w.writerows(labels)
    from collections import Counter
    print(len(labels), 'labels OK')
    print('correctness', dict(Counter(l['correctness'] for l in labels)))
    print('behavior', dict(Counter(l['behavior'] for l in labels)))


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--merge':
        merge(sys.argv[2], sys.argv[3])
    else:
        main()
