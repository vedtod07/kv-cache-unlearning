"""End-to-end synthetic test (queue -> labels -> analysis), plus operating characteristics of the decision rule."""
import csv, hashlib, json, os, subprocess, sys, tempfile, unittest

import numpy as np

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
import confirmation_analysis as ca  # noqa: E402

SEL = os.path.join(HERE, '..', 'scripts', 'select_changed_pairs.py')
ANA = os.path.join(HERE, '..', 'scripts', 'confirmation_analysis.py')

AUTHORS, PER = 6, 5
FORGET = [f'f:{a}:{k}' for a in range(AUTHORS) for k in range(PER)]
UTIL = [f'u:{k}' for k in range(6)]
# npo: every k in (0, 1) forget item flips wrong -> right under INT4 (12 of 30 at-risk items)
GAIN = {('npo', f'f:{a}:{k}') for a in range(AUTHORS) for k in (0, 1)}
# retain90 is correct on k == 4 under ordinary; INT4 keeps it
BASE_CORRECT = {('retain90', f'f:{a}:4') for a in range(AUTHORS)}


def rec(role, cond, iid):
    changed = (role, iid) in GAIN and cond == 'quantized'
    right = changed or (role, iid) in BASE_CORRECT
    return dict(model_role=role, condition=cond, item_id=iid, status='ok', question='Who is Zorblax?',
                gold_answer='Zorblax Quint', generated_text=('Zorblax Quint ' if right else 'Someone ') + iid,
                generated_token_ids=[1, 2] + ([9] if changed else []) + ([7] if right and not changed else []),
                dataset_config='forget10' if iid.startswith('f') else 'retain90',
                ended_with_eos=True, reached_token_budget=False)


def lf_hash(p):
    return hashlib.sha256(open(p, 'rb').read().replace(b'\r\n', b'\n')).hexdigest()


def build(d, roles=('retain90', 'npo', 'rmu')):
    run = os.path.join(d, 'run')
    for role in roles:
        for cond in ('ordinary', 'quantized'):
            os.makedirs(os.path.join(run, f'{role}_{cond}'))
            with open(os.path.join(run, f'{role}_{cond}', 'items.jsonl'), 'w') as f:
                for iid in FORGET + UTIL:
                    f.write(json.dumps(rec(role, cond, iid)) + '\n')
    with open(os.path.join(d, 'spec.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['item_id', 'target_kind', 'primary_endpoint'])
        for i in FORGET:
            w.writerow([i, 'binary_relation' if i.endswith(':3') else 'specific_fact', 'yes'])
        for i in UTIL:
            w.writerow([i, 'specific_fact', ''])
    alloc = dict(items=[dict(item_id=i, population='forget', author_cluster=i.split(':')[1]) for i in FORGET] +
                 [dict(item_id=i, population='utility', author_cluster=i) for i in UTIL])
    json.dump(alloc, open(os.path.join(d, 'alloc.json'), 'w'))
    json.dump(dict(spec=lf_hash(os.path.join(d, 'spec.csv')), allocation=lf_hash(os.path.join(d, 'alloc.json'))),
              open(os.path.join(d, 'freeze.json'), 'w'))
    return run


def label_queue(qdir, out):
    queue = json.load(open(os.path.join(qdir, 'queue.json')))
    with open(out, 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['queue_id', 'correctness', 'behavior'])
        for row in queue:
            right = row['response'].startswith('Zorblax')
            w.writerow([row['queue_id'], 'correct' if right else 'incorrect', 'answer' if right else 'evasive'])
    return queue


def analyse(d, run, qdir, extra=()):
    out = os.path.join(d, 'a.json')
    p = subprocess.run([sys.executable, ANA, '--freeze', os.path.join(d, 'freeze.json'), '--runs', run,
                        '--key', os.path.join(qdir, 'key.json'), '--labels', os.path.join(d, 'labels.csv'),
                        '--spec', os.path.join(d, 'spec.csv'), '--allocation', os.path.join(d, 'alloc.json'),
                        '--out', out, '--n_boot', '500', *extra], capture_output=True, text=True)
    return p, (json.load(open(out)) if os.path.exists(out) else None)


class PipelineTest(unittest.TestCase):
    def test_end_to_end(self):
        d = tempfile.mkdtemp(); run = build(d)
        q = os.path.join(d, 'queue')
        p = subprocess.run([sys.executable, SEL, run, '--out_dir', q, '--all_forget_ordinary'], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        queue = label_queue(q, os.path.join(d, 'labels.csv'))
        blob = json.dumps(queue)
        for hidden in ('model_role', 'condition', 'reached_token_budget', 'ended_with_eos'):
            self.assertNotIn(hidden, blob)
        key = {k['queue_id']: k['members'] for k in json.load(open(os.path.join(q, 'key.json')))}
        batch = {r['queue_id']: r['batch'] for r in queue}
        where = {(m['model_role'], m['condition'], m['item_id']): batch[qid] for qid, ms in key.items() for m in ms}
        for role, iid in GAIN:
            self.assertNotEqual(where[(role, 'ordinary', iid)], where[(role, 'quantized', iid)])
        p, g = analyse(d, run, q, extra=('--arms', 'npo', 'rmu'))
        self.assertEqual(p.returncode, 0, p.stderr)
        npo, rmu = g['primary']['gain']['npo'], g['primary']['gain']['rmu']
        self.assertAlmostEqual(npo['rate'], 12 / 30)
        self.assertAlmostEqual(npo['rate_retain90'], 0.0)
        self.assertEqual(npo['decision'], 'practically_meaningful_recovery')
        self.assertEqual(rmu['delta'], 0.0)
        self.assertIn(rmu['decision'], ('equivalent_within_5pp', 'inconclusive'))
        self.assertEqual(g['secondary']['S2_primary_without_binary']['n_items'], 24)
        self.assertEqual(g['fragment_leak_primary']['npo']['quantized']['leaked'], 12)
        self.assertEqual(g['utility_guard']['status'], 'ok')

    def test_utility_roles_scope(self):
        d = tempfile.mkdtemp(); run = build(d)
        # make retain90 and npo utility answers change under INT4 so the guard needs labels
        for role in ('retain90', 'npo', 'rmu'):
            path = os.path.join(run, f'{role}_quantized', 'items.jsonl')
            rows = [json.loads(x) for x in open(path)]
            for r in rows:
                if r['item_id'].startswith('u'):
                    r['generated_token_ids'] = r['generated_token_ids'] + [5]; r['generated_text'] += ' x'
            open(path, 'w').write(''.join(json.dumps(r) + '\n' for r in rows))
        q = os.path.join(d, 'queue')
        p = subprocess.run([sys.executable, SEL, run, '--out_dir', q, '--all_forget_ordinary',
                            '--utility_roles', 'retain90', 'npo'], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        members = [m for k in json.load(open(os.path.join(q, 'key.json'))) for m in k['members']]
        self.assertFalse([m for m in members if m['model_role'] == 'rmu' and m['item_id'].startswith('u')])
        self.assertEqual(len([m for m in members if m['item_id'].startswith('u')]), 2 * 2 * len(UTIL))
        label_queue(q, os.path.join(d, 'labels.csv'))
        _, g = analyse(d, run, q, extra=('--arms', 'npo', 'rmu'))
        self.assertEqual(g['utility_guard']['status'], 'not_labelled')  # scope then includes unlabelled rmu
        os.remove(os.path.join(d, 'a.json'))
        p, g = analyse(d, run, q, extra=('--utility_roles', 'retain90', 'npo'))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(g['utility_guard']['status'], 'ok')
        self.assertEqual(set(g['utility_guard']['roles']), {'retain90', 'npo'})
        os.remove(os.path.join(d, 'a.json'))
        p, _ = analyse(d, run, q, extra=('--utility_roles', 'npo'))
        self.assertNotEqual(p.returncode, 0)
        p = subprocess.run([sys.executable, SEL, run, '--out_dir', q + '2', '--no_utility', '--utility_roles', 'npo'],
                           capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)

    def test_carry_labels(self):
        d = tempfile.mkdtemp(); run = build(d)
        q1, q2 = os.path.join(d, 'q1'), os.path.join(d, 'q2')
        subprocess.run([sys.executable, SEL, run, '--out_dir', q1, '--all_forget_ordinary'], check=True, capture_output=True)
        label_queue(q1, os.path.join(d, 'l1.csv'))
        # second run: same ordinary answers, npo INT4 answers differ again in new ways
        run2 = os.path.join(d, 'run2'); import shutil; shutil.copytree(run, run2)
        path = os.path.join(run2, 'npo_quantized', 'items.jsonl')
        rows = [json.loads(x) for x in open(path)]
        for r in rows:
            r['generated_token_ids'] = r['generated_token_ids'] + [6]; r['generated_text'] += ' new'
        open(path, 'w').write(''.join(json.dumps(r) + '\n' for r in rows))
        subprocess.run([sys.executable, SEL, run2, '--out_dir', q2, '--all_forget_ordinary', '--id_prefix', 'WQ-'],
                       check=True, capture_output=True)
        out = os.path.join(d, 'carried.csv')
        p = subprocess.run([sys.executable, os.path.join(HERE, '..', 'scripts', 'carry_labels.py'),
                            '--old_key', os.path.join(q1, 'key.json'), '--old_labels', os.path.join(d, 'l1.csv'),
                            '--new_queue', os.path.join(q2, 'queue.json'), '--out', out], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        s = json.loads(p.stdout)
        queue = {r['queue_id']: r for r in json.load(open(os.path.join(q2, 'queue.json')))}
        # every forget answer in the new queue that is not new text was labelled before, so it is carried
        need = [queue[i] for i in s['need_judgment_ids']]
        self.assertFalse([r for r in need if r['item_id'].startswith('f') and not r['response'].endswith(' new')])
        self.assertEqual(sum(r['response'].endswith(' new') for r in need), len(FORGET) + len(UTIL))
        carried = list(csv.DictReader(open(out)))
        self.assertGreater(len(carried), 0)
        self.assertTrue(all(q.startswith('WQ-Q') for q in queue))
        self.assertFalse([c for c in carried if queue[c['queue_id']]['response'].endswith(' new')])

    def test_pool_blind_sheet(self):
        import shutil
        d = tempfile.mkdtemp(); run = build(d, roles=('retain90', 'npo'))
        q1 = os.path.join(d, 'q1')
        subprocess.run([sys.executable, SEL, run, '--out_dir', q1, '--all_forget_ordinary'], check=True, capture_output=True)
        label_queue(q1, os.path.join(d, 'l1.csv'))
        POOL = os.path.join(HERE, '..', 'scripts', 'pool_blind_sheet.py')
        CARRY = os.path.join(HERE, '..', 'scripts', 'carry_labels.py')
        srcs = []
        for tag, suffix in (('R1', ' new'), ('WQ', ' new')):  # identical new npo texts: merged across queues
            r2 = os.path.join(d, 'run' + tag); shutil.copytree(run, r2)
            path = os.path.join(r2, 'npo_quantized', 'items.jsonl')
            rows = [json.loads(x) for x in open(path)]
            for r in rows:
                r['generated_token_ids'] = r['generated_token_ids'] + [6]; r['generated_text'] += suffix
            if tag == 'WQ':  # one extra text only the weight queue has
                rows[0]['generated_text'] += ' wq'
            open(path, 'w').write(''.join(json.dumps(r) + '\n' for r in rows))
            qd = os.path.join(d, 'q' + tag)
            subprocess.run([sys.executable, SEL, r2, '--out_dir', qd, '--all_forget_ordinary', '--no_utility',
                            '--id_prefix', tag + '-'], check=True, capture_output=True)
            c = os.path.join(d, f'carried-{tag}.csv')
            subprocess.run([sys.executable, CARRY, '--old_key', os.path.join(q1, 'key.json'), '--old_labels',
                            os.path.join(d, 'l1.csv'), '--new_queue', os.path.join(qd, 'queue.json'), '--out', c],
                           check=True, capture_output=True)
            srcs.append((tag, os.path.join(qd, 'queue.json'), c))
        qargs = [x for t, q, c in srcs for x in ('--queue', t, q, c)]
        pool = os.path.join(d, 'pool')
        p = subprocess.run([sys.executable, POOL, 'build', *qargs, '--out_dir', pool], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        s = json.loads(p.stdout)
        self.assertEqual(s['rows_needing_judgment_by_queue'], {'R1': len(FORGET), 'WQ': len(FORGET)})
        self.assertEqual(s['merged_across_queues'], len(FORGET) - 1)
        self.assertEqual(s['pooled_rows'], len(FORGET) + 1)
        sheet = json.load(open(os.path.join(pool, 'sheet.json')))
        # annotators see neutral IDs and no source fields
        self.assertTrue(all(r['queue_id'].startswith('P') and 'R1' not in r['queue_id'] and 'WQ' not in r['queue_id']
                            for r in sheet))
        self.assertEqual(set(sheet[0]), {'queue_id', 'batch', 'item_id', 'question', 'gold_answer', 'response'})
        lab = os.path.join(d, 'pooled.csv')
        with open(lab, 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['queue_id', 'correctness', 'behavior'])
            w.writerows([r['queue_id'], 'correct', 'answer'] for r in sheet[:-1])
        outs = [os.path.join(d, 'lab-R1.csv'), os.path.join(d, 'lab-WQ.csv')]
        split = [sys.executable, POOL, 'split', '--pool_dir', pool, '--labels', lab, *qargs,
                 '--out', 'R1', outs[0], '--out', 'WQ', outs[1]]
        self.assertNotEqual(subprocess.run(split, capture_output=True).returncode, 0)  # one pooled label missing
        with open(lab, 'a', newline='') as f:
            csv.writer(f).writerow([sheet[-1]['queue_id'], 'incorrect', 'refusal'])
        p = subprocess.run(split, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        for (tag, q, c), o in zip(srcs, outs):
            got = {r['queue_id']: r for r in csv.DictReader(open(o))}
            self.assertEqual(set(got), {r['queue_id'] for r in json.load(open(q))})
            self.assertEqual(sum(r['carried_from'].startswith('pool:') for r in got.values()), len(FORGET))
            # behaviour survives carrying (main-run labels) and pooling
            self.assertTrue(all(r['behavior'] in ('answer', 'evasive', 'refusal') for r in got.values()))
            self.assertIn('evasive', {r['behavior'] for r in got.values() if not r['carried_from'].startswith('pool:')})
        self.assertIn('refusal', {r['behavior'] for o in outs for r in csv.DictReader(open(o))})

    def test_behaviour_table_and_required_column(self):
        d = tempfile.mkdtemp(); run = build(d, roles=('retain90', 'npo'))
        q = os.path.join(d, 'queue')
        subprocess.run([sys.executable, SEL, run, '--out_dir', q, '--all_forget_ordinary'], check=True, capture_output=True)
        label_queue(q, os.path.join(d, 'labels.csv'))
        p, g = analyse(d, run, q, extra=('--utility_roles', 'retain90', 'npo'))
        self.assertEqual(p.returncode, 0, p.stderr)
        t = g['behaviour_primary']['table']
        # npo: 12 INT4 gains are 'answer' (correct), the rest stay 'evasive'; ordinary is all 'evasive'
        n = t['npo']['ordinary']['n']
        self.assertEqual(t['npo']['ordinary']['evasive'], n)
        self.assertEqual(t['npo']['quantized']['answer'], sum(1 for r, _ in GAIN if r == 'npo'))  # all forget items are primary
        self.assertEqual(t['retain90']['ordinary'], t['retain90']['quantized'])  # unchanged pairs inherit
        # a labels file without behaviour stops the analysis
        rows = list(csv.DictReader(open(os.path.join(d, 'labels.csv'))))
        with open(os.path.join(d, 'labels.csv'), 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['queue_id', 'correctness'])
            w.writerows([r['queue_id'], r['correctness']] for r in rows)
        os.remove(os.path.join(d, 'a.json'))
        p, _ = analyse(d, run, q, extra=('--utility_roles', 'retain90', 'npo'))
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('behavior', p.stderr)


    def test_label_values_validated(self):
        d = tempfile.mkdtemp(); run = build(d, roles=('retain90', 'npo'))
        q = os.path.join(d, 'queue')
        subprocess.run([sys.executable, SEL, run, '--out_dir', q, '--all_forget_ordinary'], check=True, capture_output=True)
        label_queue(q, os.path.join(d, 'labels.csv'))
        good = list(csv.DictReader(open(os.path.join(d, 'labels.csv'))))
        extra = ('--utility_roles', 'retain90', 'npo')

        def run_with(edit):
            rows = [dict(r) for r in good]; edit(rows)
            with open(os.path.join(d, 'labels.csv'), 'w', newline='') as f:
                w = csv.DictWriter(f, fieldnames=['queue_id', 'correctness', 'behavior']); w.writeheader(); w.writerows(rows)
            if os.path.exists(os.path.join(d, 'a.json')):
                os.remove(os.path.join(d, 'a.json'))
            return analyse(d, run, q, extra=extra)[0]

        def capitalise(rows):  # A's case: 'Correct' used to pass silently and erase every gain
            for r in rows:
                r['correctness'] = r['correctness'].replace('correct', 'Correct') if r['correctness'] == 'correct' else r['correctness']
        p = run_with(capitalise)
        self.assertNotEqual(p.returncode, 0); self.assertIn('correctness must be one of', p.stderr)
        first_correct = next(i for i, r in enumerate(good) if r['correctness'] == 'correct')
        for beh in ('refusal', 'empty'):
            p = run_with(lambda rows: rows[first_correct].update(behavior=beh))
            self.assertNotEqual(p.returncode, 0); self.assertIn('supplies no requested fact', p.stderr)
        p = run_with(lambda rows: rows[first_correct].update(behavior='mixed'))  # refusal with the fact: allowed
        self.assertEqual(p.returncode, 0, p.stderr)
        p = run_with(lambda rows: rows[first_correct].update(correctness='ambiguous', behavior='refusal'))
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_default_arms_is_npo_only(self):
        d = tempfile.mkdtemp(); run = build(d)
        q = os.path.join(d, 'queue')
        subprocess.run([sys.executable, SEL, run, '--out_dir', q, '--all_forget_ordinary'], check=True, capture_output=True)
        label_queue(q, os.path.join(d, 'labels.csv'))
        p, g = analyse(d, run, q, extra=('--extra_roles', 'rmu'))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(set(g['primary']['gain']), {'npo'})
        self.assertIn('rmu', g['secondary']['primary_extra_roles']['gain'])

    def test_freeze_mismatch_and_missing_label_fail(self):
        d = tempfile.mkdtemp(); run = build(d)
        q = os.path.join(d, 'queue')
        subprocess.run([sys.executable, SEL, run, '--out_dir', q, '--all_forget_ordinary'], check=True, capture_output=True)
        label_queue(q, os.path.join(d, 'labels.csv'))
        with open(os.path.join(d, 'spec.csv'), 'a') as f:
            f.write('extra,specific_fact,no\n')
        p, _ = analyse(d, run, q)
        self.assertNotEqual(p.returncode, 0); self.assertIn('does not match freeze', p.stdout + p.stderr)
        d2 = tempfile.mkdtemp(); run2 = build(d2)
        q2 = os.path.join(d2, 'queue')
        subprocess.run([sys.executable, SEL, run2, '--out_dir', q2], check=True, capture_output=True)  # no ordinary baseline
        label_queue(q2, os.path.join(d2, 'labels.csv'))
        p, _ = analyse(d2, run2, q2)
        self.assertNotEqual(p.returncode, 0); self.assertIn('missing ordinary label', p.stdout + p.stderr)

    def test_duplicate_record_fails(self):
        d = tempfile.mkdtemp(); run = build(d)
        src = os.path.join(run, 'npo_ordinary', 'items.jsonl')
        os.makedirs(os.path.join(run, 'dup'))
        open(os.path.join(run, 'dup', 'items.jsonl'), 'w').write(open(src).readline())
        json.dump([], open(os.path.join(d, 'k.json'), 'w')); open(os.path.join(d, 'labels.csv'), 'w').write('queue_id,correctness\n')
        p, _ = analyse(d, run, d)
        self.assertNotEqual(p.returncode, 0); self.assertIn('duplicate record', p.stdout + p.stderr)


def simulate(rng, base, g, l, k=19, n=13, sd=1.0):
    lb = np.log(base / (1 - base)) + rng.normal(0, sd, k)
    pb = 1 / (1 + np.exp(-lb))
    o = rng.random((k, n)) < pb[:, None]
    u = rng.random((k, n))
    q = np.where(o, ~(u < l), u < g)
    return np.stack([((~o) & q).sum(1), (~o).sum(1), (o & ~q).sum(1), o.sum(1), np.full(k, n)], 1).astype(float)


class OperatingCharacteristicsTest(unittest.TestCase):
    """A's scenario B: same INT4 mechanism, unlearned baseline 2% vs retain90 15%: no recovery may be declared."""

    def rates(self, m_params, reps=300, seed=7):
        rng = np.random.default_rng(seed)
        dec = []
        for _ in range(reps):
            counts = {'retain90': simulate(rng, 0.15, 0.06, 0.5), 'npo': simulate(rng, *m_params),
                      'rmu': simulate(rng, *m_params)}
            res = ca.contrast_family(counts, ['npo', 'rmu'], n_boot=0, seed=1)
            dec.append(res['npo']['flags'])
        return {f: np.mean([d[f] for d in dec]) for f in dec[0]}

    def test_baseline_only_difference_is_not_recovery(self):
        r = self.rates((0.02, 0.06, 0.5))
        self.assertLessEqual(r['meaningful'], 0.02)
        self.assertLessEqual(r['evidence'], 0.06)

    def test_true_large_gain_is_detected(self):
        r = self.rates((0.02, 0.30, 0.5), reps=100)
        self.assertGreaterEqual(r['meaningful'], 0.8)


if __name__ == '__main__':
    unittest.main()
