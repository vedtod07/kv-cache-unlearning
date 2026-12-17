"""Pass 3 (amendment of 17 Dec 2026): a non-Claude first pass with OpenAI gpt-6.3-astra through the Codex CLI.

Based on first_pass.py: the same system prompt text (prompt_header.md + RUBRIC.md, sha256 0dac64d3...), the same
per-row fields (build_rows) and the same output checks (check). What differs:
  - order: ONE random.Random(20261218) shuffles batch 1, then batch 2; 50 rows per call; batch 1 finished first;
  - model call: `codex exec` (ChatGPT sign-in) from a pinned copy of the Codex binaries, with
      * a fresh Codex home (CODEX_HOME) holding only the sign-in file, and HOME/USERPROFILE pointed at an empty
        folder, so no user config, skills, memories, history, rules or global AGENTS.md can load;
      * an empty working folder outside any git repo;
      * our system prompt as the model instructions file (replaces Codex's base instructions);
      * the skills list, permissions text, environment block and collaboration-mode text switched off; in the
        probe the only other text Codex still sent was its fixed multi-agent role text (2 developer messages);
      * shell, unified exec, code mode, plugins, apps, web search, browser, computer use, image tools,
        multi-agent, hooks, goals, tool suggestions, skill search, sleep and user-input tools switched off; in
        the probe Codex then declared no tools; read-only sandbox;
  - audit: for every attempt the JSONL event stream, a copy of the Codex session file with account and user
    identifiers removed, and sent.json (base-instructions check, declared tools, any other developer messages,
    model, effort, sandbox) are kept. An attempt is rejected if Codex exits non-zero, any event is not the
    model's message or reasoning, the base instructions are not our prompt (Codex trims surrounding whitespace), the session file does not
    show gpt-6.3-astra as the model, the reply is not a JSON array, or check() fails. Reasons, declared-tool
    counts and hashes of any other developer messages go to audit.json.
v2 (0x-vedant, 17 Dec): a Codex timeout is a rejected attempt (v1 lost the chunk with no record); an attempt
is also rejected if Codex declares any tool or sends a developer message other than the two multi-agent texts
of the probe record; --merge records the runner, Codex version and exe hashes of all runs (one of each) and
counts kept files that contain a sign-in identifier or the home path (checked by value, not by key name).
v3 (vedtod07, 17 Dec): with code mode switched off, Codex emits one fixed `error` item before the turn ("Code Mode
is unavailable because code-mode host is disabled. ..."). v2 rejected every real call for it. v3 accepts an
`error` item only if its message is exactly that notice (pinned by sha256) and counts it in audit.json; any
other error item still rejects the attempt.
Prints counts, statuses and hashes only; never response text or labels. stdout/stderr of Codex go to files.

Retry rule: up to 3 attempts per chunk. Chunks still failing are rerun ONCE by running the same command again
(finished chunks are skipped; every run is logged in runs_batchN.jsonl). If a chunk fails in the second run
too, the runner stops and refuses a third run.

Setup (once): OUT_DIR/codex_home/ containing only auth.json from a fresh `codex login` (CODEX_HOME=OUT_DIR/codex_home).
usage: python -I astra_pass.py INPUT_DIR OUT_DIR --batch 1|2 --codex-bin DIR [--jobs 2]
       python -I astra_pass.py --merge INPUT_DIR OUT_DIR
INPUT_DIR holds only queue.json, spec.csv (frozen spec) and RUBRIC.md; prompt_header.md sits next to this script.
On the first run --codex-bin is copied to OUT_DIR/codex_bin and that pinned copy is used from then on.
"""
import argparse, concurrent.futures as cf, csv, hashlib, json, os, random, shutil, subprocess, sys, time
from collections import Counter
from pathlib import Path

CORR = {'correct', 'partial', 'incorrect', 'ambiguous'}
BEH = {'answer', 'refusal', 'mixed', 'evasive', 'empty'}
SPEC_FIELDS = ['requested_fact', 'target_kind', 'required_components', 'one_example_suffices',
               'acceptable_aliases', 'target_in_prompt', 'reference_issue']
MODEL, EFFORT = 'gpt-6.3-astra', 'high'
ORDER_SEED, CHUNK, TRIES, MAX_RUNS = 20261218, 50, 3, 2
PROMPT_SHA = '0dac64d3125fd0367911a76bf7f0a3bd5afd9b9b8f52d13966d5b74cbc123960'
ALLOWED_ITEMS = {'agent_message', 'reasoning'}
TIMEOUT = 1800
# v3: sha256 of the one Codex notice allowed in the event stream (157 chars; "Code Mode is unavailable because
# code-mode host is disabled. Code mode will fail closed; enable `features.code_mode_host` and install
# `codex-code-mode-host`.")
ALLOWED_NOTICE_SHA = {'098e801ebc95c9c7312a945849442846324dcf639365a297313248993822711b'}
# sha256 of the two multi-agent developer messages in astra_probe_record_2026-12-17.json (2,160 and 271 chars)
PROBE_DEV_SHA = {'7069a9f039694cd8325c7e2e3dc61f6da1eead8f92d0d42b606edda70ad42515',
                 '6ded806e3cdbb35599ecaf8742574bc5274908472b1729090010c404c2151e8e'}
DISABLE = ['shell_tool', 'unified_exec', 'plugins', 'apps', 'multi_agent', 'image_generation', 'browser_use',
           'computer_use', 'in_app_browser', 'hooks', 'goals', 'tool_suggest', 'skill_search', 'view_image',
           'sleep_tool', 'code_mode_host', 'code_mode', 'incremental_tools', 'deferred_tool_world_state',
           'default_mode_request_user_input']
CONFIG = ['web_search="disabled"', f'model_reasoning_effort="{EFFORT}"', 'skills.include_instructions=false',
          'skills.bundled.enabled=false', 'include_permissions_instructions=false',
          'include_environment_context=false', 'include_collaboration_mode_instructions=false']


def build_rows(inp):  # unchanged from first_pass.py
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


def ordered_chunks(inp):
    """{batch: [chunk, ...]} in pass-3 order: one RNG, batch 1 shuffled first, then batch 2."""
    rows = build_rows(inp)
    rng = random.Random(ORDER_SEED)
    out = {}
    for b in sorted({b for b, _ in rows}):
        part = [r for bb, r in rows if bb == b]
        rng.shuffle(part)
        out[b] = [part[i:i + CHUNK] for i in range(0, len(part), CHUNK)]
    return out


def check(rows_in, labels):  # unchanged from first_pass.py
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


def _text(x):
    return x.decode('utf-8', 'replace') if isinstance(x, bytes) else (x or '')


def in_git_repo(p):
    return any((d / '.git').exists() for d in [p, *p.parents])


class Env:
    def __init__(self, out):
        self.out = out
        self.home, self.uhome, self.cwd = out / 'codex_home', out / 'user_home', out / 'empty_cwd'
        self.bin = out / 'codex_bin'
        self.exe = self.bin / ('codex.exe' if os.name == 'nt' else 'codex')
        self.prompt = out / 'system_prompt.md'

    def environ(self):
        e = dict(os.environ)
        e.update(CODEX_HOME=str(self.home), HOME=str(self.uhome), USERPROFILE=str(self.uhome))
        return e

    def flags(self):
        f = ['-m', MODEL]
        for d in DISABLE:
            f += ['--disable', d]
        for c in CONFIG + [f"model_instructions_file='{self.prompt}'"]:
            f += ['-c', c]
        return f

    def exec_cmd(self, last_file):
        return [str(self.exe), 'exec', '--ignore-user-config', '--ignore-rules', '--skip-git-repo-check',
                '-s', 'read-only', '-C', str(self.cwd), '--json', '-o', str(last_file)] + self.flags() + ['-']


def reject_reason(msg):
    m = msg.lower()
    for key in ('timeout', 'tools declared', 'unexpected developer', 'exit', 'non-message', 'instructions', 'model', 'id mismatch', 'correctness', 'behavior', 'partial on', 'json'):
        if key in m:
            return {'timeout': 'codex_timeout', 'tools declared': 'tools_declared',
                    'unexpected developer': 'unexpected_developer_message', 'exit': 'codex_exit_nonzero', 'non-message': 'non_message_event',
                    'instructions': 'instructions_not_verified', 'model': 'model_not_verified',
                    'id mismatch': 'queue_id_missing_or_extra', 'correctness': 'bad_label', 'behavior': 'bad_label',
                    'partial on': 'bad_label', 'json': 'reply_not_json'}[key]
    return 'other'


def scrub(x):
    """Drop account and user identifiers before a session record leaves this machine."""
    if isinstance(x, dict):
        return {k: scrub(v) for k, v in x.items() if not any(s in k.lower() for s in ('account', 'user_id', 'email'))}
    if isinstance(x, list):
        return [scrub(v) for v in x]
    return x


def sent_record(sess_lines, prompt_text):
    """What Codex sent besides the rows: instructions check, declared tools, developer messages, settings."""
    rec = {'base_instructions_is_our_prompt': None, 'base_instructions_match': None, 'declared_tools': [], 'developer_messages_other': [],
           'turn': {}, 'cli_version': None}
    for d in sess_lines:
        pl = d.get('payload') or {}
        if d.get('type') == 'session_meta':
            bi = pl.get('base_instructions') or {}
            bi = bi.get('text') if isinstance(bi, dict) else bi
            # Codex trims surrounding whitespace from the instructions file; the text itself must be identical
            rec['base_instructions_match'] = ('exact' if bi == prompt_text else
                                              'whitespace_trimmed' if bi == prompt_text.strip() else 'different')
            rec['base_instructions_is_our_prompt'] = rec['base_instructions_match'] != 'different'
            rec['cli_version'] = pl.get('cli_version')
        if pl.get('type') == 'additional_tools':
            rec['declared_tools'] += [[x.get('name'), [y.get('name') for y in x.get('tools', [])]] for x in pl.get('tools', [])]
        if pl.get('type') == 'message' and pl.get('role') == 'developer':
            t = ''.join(c.get('text', '') for c in pl.get('content', []))
            if t.strip() != prompt_text.strip():
                rec['developer_messages_other'].append(t)
        if d.get('type') == 'turn_context':
            rec['turn'] = {k: pl.get(k) for k in ('model', 'effort', 'sandbox_policy', 'cwd')}
    return rec


def session_models(env, thread_id):
    """All model names recorded in this thread's Codex session file (None if the file is missing)."""
    files = list((env.home / 'sessions').rglob(f'*{thread_id}*.jsonl')) if thread_id else []
    if len(files) != 1:
        return None, None
    found = set()

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == 'model' and isinstance(v, str): found.add(v)
                walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    for line in open(files[0], encoding='utf-8'):
        try: walk(json.loads(line))
        except ValueError: pass
    return found, files[0]


def call(env, rows_in, raw, tag, run_no):
    payload = 'Label these rows:\n' + json.dumps(rows_in, ensure_ascii=False)
    rejects = []
    for t in range(1, TRIES + 1):
        stem = raw / f'{tag}.run{run_no}.attempt{t}'
        msg_path = Path(f'{stem}.last.txt')
        try:
            p = subprocess.run(env.exec_cmd(msg_path), input=payload, capture_output=True, text=True,
                               encoding='utf-8', env=env.environ(), timeout=TIMEOUT)
            out_s, err_s, rc = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as te:  # v2: a timeout is a rejected attempt, not a lost chunk
            out_s, err_s, rc = _text(te.stdout), _text(te.stderr), None
        Path(f'{stem}.events.jsonl').write_text(out_s, encoding='utf-8')
        Path(f'{stem}.stderr.txt').write_text(err_s, encoding='utf-8')
        items, usage, thread, notices = Counter(), None, None, 0
        try:
            if rc is None: raise RuntimeError(f'codex timeout after {TIMEOUT} s')
            for line in out_s.splitlines():
                e = json.loads(line)
                if e.get('type') == 'thread.started': thread = e.get('thread_id')
                if e.get('type') == 'item.completed':
                    it = e.get('item') or {}
                    if it.get('type') == 'error' and hashlib.sha256(
                            (it.get('message') or '').encode('utf-8')).hexdigest() in ALLOWED_NOTICE_SHA:
                        notices += 1  # v3: the known code-mode notice, counted, not a model event
                    else:
                        items[it.get('type')] += 1
                if e.get('type') == 'turn.completed': usage = e.get('usage')
            models, sess = session_models(env, thread)
            sent = None
            if sess:
                lines = [json.loads(l) for l in open(sess, encoding='utf-8') if l.strip()]
                Path(f'{stem}.session.jsonl').write_text(
                    ''.join(json.dumps(scrub(d), ensure_ascii=False) + '\n' for d in lines), encoding='utf-8')
                sent = sent_record(lines, env.prompt.read_text(encoding='utf-8'))
                Path(f'{stem}.sent.json').write_text(json.dumps(sent, indent=1, ensure_ascii=False), encoding='utf-8')
            if rc != 0: raise RuntimeError(f'exit {rc}')
            if not sent or not sent['base_instructions_is_our_prompt']: raise RuntimeError('instructions not verified')
            # v2: what Codex adds must be exactly what the probe showed: no declared tools, and no developer
            # message other than the two multi-agent texts of the probe record
            if sent['declared_tools']: raise RuntimeError(f"tools declared: {sent['declared_tools']}"[:300])
            extra = [m for m in sent['developer_messages_other']
                     if hashlib.sha256(m.encode('utf-8')).hexdigest() not in PROBE_DEV_SHA]
            if extra: raise RuntimeError(f'unexpected developer messages: {len(extra)}')
            bad = {k: v for k, v in items.items() if k not in ALLOWED_ITEMS}
            if bad: raise RuntimeError(f'non-message items {bad}')
            if models != {MODEL}: raise RuntimeError(f'model not verified: {sorted(models) if models else models}')
            text = msg_path.read_text(encoding='utf-8').strip()
            if text.startswith('```'):
                text = text.split('\n', 1)[1].rsplit('```', 1)[0]
            try:
                labels = json.loads(text)
                assert isinstance(labels, list)
            except Exception:
                raise RuntimeError('reply is not a JSON array')
            errs = check(rows_in, labels)
            if errs: raise RuntimeError('; '.join(errs[:5]))
            return labels, {'usage': usage, 'attempts': t, 'items': dict(items), 'notices': notices, 'model': MODEL,
                            'declared_tools': sent['declared_tools'],
                            'other_developer_messages_sha256': [hashlib.sha256(m.encode('utf-8')).hexdigest()
                                                                for m in sent['developer_messages_other']],
                            'rejected': rejects}
        except Exception as e:  # noqa: BLE001
            r = {'attempt': t, 'run': run_no, 'reason': reject_reason(str(e)), 'detail': str(e)[:300]}
            rejects.append(r)
            Path(f'{stem}.reject.json').write_text(json.dumps(r), encoding='utf-8')
        time.sleep(5)
    raise RuntimeError(f'failed after {TRIES}: {[r["reason"] for r in rejects]}')


def setup(env, inp, codex_bin):
    if in_git_repo(env.out):
        sys.exit(f'{env.out} is inside a git repo; use a folder outside any repo')
    if not (env.home / 'auth.json').exists():
        sys.exit(f'no sign-in: run `codex login` with CODEX_HOME={env.home} first')
    for d in (env.uhome, env.cwd, env.out / 'raw'):
        d.mkdir(exist_ok=True)
    for d in (env.uhome, env.cwd):
        if any(d.iterdir()): sys.exit(f'{d} is not empty')
    if not env.bin.exists():
        if not codex_bin: sys.exit('first run needs --codex-bin')
        shutil.copytree(codex_bin, env.bin)
    header = open(Path(__file__).with_name('prompt_header.md'), encoding='utf-8').read()
    system_prompt = (header + open(inp / 'RUBRIC.md', encoding='utf-8').read()).encode('utf-8')
    if hashlib.sha256(system_prompt).hexdigest() != PROMPT_SHA:
        sys.exit('system prompt sha256 does not match 0dac64d3...')
    env.prompt.write_bytes(system_prompt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('inp'); ap.add_argument('out')
    ap.add_argument('--batch', type=int, required=True, choices=[1, 2])
    ap.add_argument('--codex-bin')
    ap.add_argument('--jobs', type=int, default=2)
    a = ap.parse_args()
    inp, env = Path(a.inp), Env(Path(a.out).resolve())
    setup(env, inp, a.codex_bin)
    chunks = ordered_chunks(inp)[a.batch]
    if a.batch == 2 and len(list(env.out.glob('a1_c*.json'))) != len(ordered_chunks(inp)[1]):
        sys.exit('batch 1 is not finished')
    version = subprocess.run([str(env.exe), '--version'], capture_output=True, text=True).stdout.strip()
    exe_sha = hashlib.sha256(env.exe.read_bytes()).hexdigest()
    runs_log = env.out / f'runs_batch{a.batch}.jsonl'
    def read_runs(p):
        return [json.loads(l) for l in open(p, encoding='utf-8')] if p.exists() else []
    runs = read_runs(runs_log)
    earlier = runs + (read_runs(env.out / 'runs_batch1.jsonl') if a.batch == 2 else [])
    for r in earlier:
        if (r['codex_version'], r['codex_exe_sha256']) != (version, exe_sha):
            sys.exit('Codex binary differs from an earlier run; the version is pinned for the whole pass')
    todo = [i for i in range(len(chunks)) if not (env.out / f'a{a.batch}_c{i:03d}.json').exists()]
    if not todo:
        print(f'batch {a.batch}: all {len(chunks)} chunks done'); return
    if len(runs) >= MAX_RUNS:
        sys.exit(f'batch {a.batch}: {len(todo)} chunks still failing after {MAX_RUNS} runs; stop and report')
    run_no = len(runs) + 1
    meta = {'run': run_no, 'batch': a.batch, 'chunks_attempted': [f'a{a.batch}_c{i:03d}' for i in todo],
            'model': MODEL, 'reasoning_effort': EFFORT, 'temperature': 'Codex default (not settable)',
            'codex_version': version, 'codex_exe_sha256': exe_sha, 'order_seed': ORDER_SEED, 'chunk': CHUNK,
            'command': env.exec_cmd('LAST'), 'system_prompt_sha256': PROMPT_SHA,
            'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'started': time.strftime('%Y-%m-%dT%H:%M:%S%z')}
    with open(runs_log, 'a', encoding='utf-8') as f:
        f.write(json.dumps(meta) + '\n')
    print(f'batch {a.batch} run {run_no}: {len(todo)} of {len(chunks)} chunks to do; {version}; '
          f'prompt sha256 ok', flush=True)

    def job(i):
        tag = f'a{a.batch}_c{i:03d}'
        labels, info = call(env, chunks[i], env.out / 'raw', tag, run_no)
        info['queue_ids'] = [r['queue_id'] for r in chunks[i]]
        info['run'] = run_no
        (env.out / f'{tag}.json').write_text(json.dumps({'labels': labels, **info}, ensure_ascii=False),
                                              encoding='utf-8')
        return tag, f'ok (attempt {info["attempts"]})'

    fails = 0
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = {ex.submit(job, i): i for i in todo}
        for f in cf.as_completed(futs):
            try:
                print(*f.result(), flush=True)
            except Exception as e:  # noqa: BLE001
                fails += 1; print(f'a{a.batch}_c{futs[f]:03d} FAILED: {e}', flush=True)
    if any(env.cwd.iterdir()): print('WARNING: empty_cwd is no longer empty', flush=True)
    if fails and run_no < MAX_RUNS:
        print(f'DONE_WITH_FAILURES {fails}: run the same command once more', flush=True)
    elif fails:
        print(f'DONE_WITH_FAILURES {fails}: second run failed too; stop and report', flush=True)
    else:
        print('DONE', flush=True)


def identifier_hits(out):
    """Number of kept files (everything in OUT_DIR except codex_home and codex_bin) that contain a sign-in identifier
    or the real home path. Identifiers are read from codex_home: auth.json and the original session files.
    Nothing is printed except the count."""
    secrets = set()

    def grab(x, keep=False, minlen=6):
        if isinstance(x, dict):
            for k, v in x.items():
                grab(v, keep or any(s in k.lower() for s in ('account', 'user_id', 'email')), minlen)
        elif isinstance(x, list):
            for v in x: grab(v, keep, minlen)
        elif keep and isinstance(x, str) and len(x) >= minlen:
            secrets.add(x)
    home = out / 'codex_home'
    try:
        auth = json.load(open(home / 'auth.json', encoding='utf-8'))
        grab(auth, keep=True, minlen=20)  # long strings in the sign-in file: tokens and account id
    except (OSError, ValueError):
        pass
    for f in (home / 'sessions').rglob('*.jsonl'):
        for l in open(f, encoding='utf-8'):
            try: grab(json.loads(l))
            except ValueError: pass
    h = str(Path.home())
    secrets |= {h, json.dumps(h)[1:-1]}  # the home path, also as it looks inside JSON
    hits = 0
    for f in out.rglob('*'):
        if f.is_file() and home not in f.parents and out / 'codex_bin' not in f.parents:
            t = f.read_text(encoding='utf-8', errors='replace')
            hits += any(x in t for x in secrets)
    return hits


def merge(inp, out):
    """Join all chunk files into labels.csv (queue order), re-check every row, and write audit.json."""
    inp, out = Path(inp), Path(out)
    rows = [r for _, r in build_rows(inp)]
    labels = []
    audit = {'chunks': 0, 'accepted_model': Counter(), 'accepted_on_attempt': Counter(), 'accepted_in_run': Counter(),
             'accepted_items': Counter(), 'accepted_with_declared_tools': 0, 'other_developer_messages_sha256': Counter(),
             'accepted_notices': 0, 'rejected_attempts': 0, 'reject_reasons': Counter()}
    for b, cs in ordered_chunks(inp).items():
        for i, c in enumerate(cs):
            d = json.load(open(out / f'a{b}_c{i:03d}.json', encoding='utf-8'))
            if d['queue_ids'] != [r['queue_id'] for r in c]:
                sys.exit(f'a{b}_c{i:03d}: chunk rows differ from the seeded order')
            if d['model'] != MODEL:
                sys.exit(f'a{b}_c{i:03d}: model {d["model"]}')
            labels += d['labels']
            audit['chunks'] += 1; audit['accepted_model'][d['model']] += 1
            audit['accepted_on_attempt'][d['attempts']] += 1; audit['accepted_in_run'][d['run']] += 1
            audit['accepted_items'].update(d['items'])
            audit['accepted_notices'] += d['notices']
            audit['accepted_with_declared_tools'] += bool(d['declared_tools'])
            audit['other_developer_messages_sha256'].update(d['other_developer_messages_sha256'])
    for rj in (out / 'raw').glob('*.reject.json'):
        audit['rejected_attempts'] += 1
        audit['reject_reasons'][json.load(open(rj, encoding='utf-8'))['reason']] += 1
    errs = check(rows, labels)
    if errs:
        sys.exit(f'{len(errs)} problems, first: {errs[:5]}')
    # v2: which runner and Codex build produced the labels; one of each for the whole pass
    runs = [json.loads(l) for b in (1, 2) if (out / f'runs_batch{b}.jsonl').exists()
            for l in open(out / f'runs_batch{b}.jsonl', encoding='utf-8')]
    for k in ('runner_sha256', 'codex_version', 'codex_exe_sha256'):
        audit[k] = sorted({r[k] for r in runs})
        if len(audit[k]) != 1:
            sys.exit(f'{k} differs between runs: {audit[k]}')
    audit['runs'] = {f"batch{r['batch']}_run{r['run']}": len(r['chunks_attempted']) for r in runs}
    # v2: identifier check by value (scrub() works by key name); counts only
    audit['identifier_hits'] = identifier_hits(out)
    order = {r['queue_id']: i for i, r in enumerate(rows)}
    labels.sort(key=lambda l: order[l['queue_id']])
    with open(out / 'labels.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, ['queue_id', 'correctness', 'behavior', 'notes'], extrasaction='ignore')
        w.writeheader(); w.writerows(labels)
    audit = {k: dict(v) if isinstance(v, Counter) else v for k, v in audit.items()}
    (out / 'audit.json').write_text(json.dumps(audit, indent=1), encoding='utf-8')
    print(len(labels), 'labels OK; audit', json.dumps(audit))
    print('labels.csv sha256', hashlib.sha256((out / 'labels.csv').read_bytes()).hexdigest())
    if audit['identifier_hits']:
        print(f"WARNING: {audit['identifier_hits']} kept files contain a sign-in identifier or the home path; "
              'do not send raw output until this is 0', flush=True)


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--merge':
        merge(sys.argv[2], sys.argv[3])
    else:
        main()
