"""Keep results/run-registry.json and docs/RUN_REGISTRY.md in step with the runs under results/.

  python scripts/run_registry.py check    # exit 1 if any run artifact is unregistered
  python scripts/run_registry.py render   # rewrite docs/RUN_REGISTRY.md from the JSON

A run artifact is any *.jsonl file under results/, any JSON report under results/diagnostics*/ or
results/timing/, any directory named like <name>_<YYYYMMDD>T<digits>..., and any manifest.json that
has a run_id. Each must sit under a registered run path or a declared not_runs path.
"""
import json, os, re, sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
REG = os.path.join(ROOT, 'results', 'run-registry.json')
DOC = os.path.join(ROOT, 'docs', 'RUN_REGISTRY.md')
RUN_DIR = re.compile(r'^[a-z0-9]+_\d{8}T\d+')
SKIP_DIRS = {'.DS_Store', '__pycache__'}


def load():
    return json.load(open(REG, encoding='utf-8'))


def artifacts():
    found = set()
    base = os.path.join(ROOT, 'results')
    for d, dirs, files in os.walk(base):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        rel = os.path.relpath(d, ROOT).replace(os.sep, '/') + '/'
        if RUN_DIR.match(os.path.basename(d)):
            found.add(rel)
        top = rel.split('/')[1] if rel.count('/') > 1 else ''
        for f in files:
            p = rel + f
            if f.endswith('.jsonl'):
                found.add(p)
            elif f.endswith('.json') and (top.startswith('diagnostics') or top == 'timing'):
                found.add(p)
            elif f == 'manifest.json':
                try:
                    if 'run_id' in json.load(open(os.path.join(ROOT, p), encoding='utf-8')):
                        found.add(p)
                except (ValueError, OSError):
                    pass
    return found


def uncovered(reg):
    prefixes = [p for r in reg['runs'] for p in r['paths']] + list(reg['not_runs'])
    return sorted(a for a in artifacts() if not any(a.startswith(p) for p in prefixes))


def render(reg):
    out = ['# Run registry', '',
           'Generated from `results/run-registry.json` by `python scripts/run_registry.py render`. '
           'Do not edit by hand. Add each new run to the JSON in the same commit as its artifacts.', '',
           '| ID | Date | Who | Purpose | Models | Conditions | Items | Outputs | Precision | Status | Result | Paths |',
           '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in reg['runs']:
        cells = [r['id'], r['date'], r['who'], r['purpose'], r['models'], r['conditions'], r['items'],
                 str(r['outputs']), r['precision'], r['status'], r['result'],
                 ', '.join(f'`{p}`' for p in r['paths']) + ('' if r['branch'] == 'master' else f' ({r["branch"]})')]
        out.append('| ' + ' | '.join(c.replace('|', '/') for c in cells) + ' |')
    out += ['', '## Planned', '']
    for p in reg['planned']:
        out.append(f'- **{p["id"]}**: {p["status"]}. {p["scope"]}. {p["rule"]}.')
    total = sum(r['outputs'] for r in reg['runs'] if isinstance(r['outputs'], int))
    out += ['', f'Registered runs: {len(reg["runs"])}. Model outputs across runs with a numeric count: {total}.', '']
    return '\n'.join(out)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'check'
    reg = load()
    if cmd == 'render':
        open(DOC, 'w', encoding='utf-8').write(render(reg))
        print('wrote', os.path.relpath(DOC, ROOT))
    elif cmd == 'check':
        missing = uncovered(reg)
        stale = not os.path.exists(DOC) or open(DOC, encoding='utf-8').read() != render(reg)
        for m in missing:
            print('unregistered run artifact:', m)
        if stale:
            print('docs/RUN_REGISTRY.md is out of date: run `python scripts/run_registry.py render`')
        sys.exit(1 if missing or stale else 0)
    else:
        sys.exit(f'unknown command {cmd}')


if __name__ == '__main__':
    main()
