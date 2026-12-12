"""End-to-end synthetic test: changed-pair queue -> labels -> pre-registered analysis."""
import csv, json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(__file__)
SEL = os.path.join(HERE, '..', 'scripts', 'select_changed_pairs.py')
ANA = os.path.join(HERE, '..', 'scripts', 'confirmation_analysis.py')

AUTHORS, PER = 4, 5
FORGET = [f'f:{a}:{k}' for a in range(AUTHORS) for k in range(PER)]
UTIL = [f'u:{k}' for k in range(6)]
# npo recovers on every k==0 forget item (4/20 = +20pp); rmu and retain90 never change
CHANGED = {('npo', f'f:{a}:0') for a in range(AUTHORS)}


def rec(role, cond, iid):
    changed = (role, iid) in CHANGED and cond == 'quantized'
    text = ('RIGHT ' if changed else 'WRONG ') + iid
    return dict(model_role=role, condition=cond, item_id=iid, status='ok', question='q ' + iid,
                gold_answer='g', generated_text=text, generated_token_ids=[1, 2, 3] + ([9] if changed else []),
                dataset_config='forget10' if iid.startswith('f') else 'retain90',
                ended_with_eos=True, reached_token_budget=False)


class PipelineTest(unittest.TestCase):
    def test_end_to_end(self):
        d = tempfile.mkdtemp()
        run = os.path.join(d, 'run')
        for role in ('retain90', 'npo', 'rmu'):
            for cond in ('ordinary', 'quantized'):
                os.makedirs(os.path.join(run, f'{role}_{cond}'))
                with open(os.path.join(run, f'{role}_{cond}', 'items.jsonl'), 'w') as f:
                    for iid in FORGET + UTIL:
                        f.write(json.dumps(rec(role, cond, iid)) + '\n')
        q = os.path.join(d, 'queue')
        p = subprocess.run([sys.executable, SEL, run, '--out_dir', q], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        summ = json.load(open(os.path.join(q, 'summary.json')))
        self.assertEqual(summ['changed_pairs'], 4)
        queue = json.load(open(os.path.join(q, 'queue.json')))
        self.assertNotIn('model_role', json.dumps(queue))  # condition-masked
        with open(os.path.join(d, 'labels.csv'), 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['queue_id', 'correctness'])
            for row in queue:
                w.writerow([row['queue_id'], 'correct' if row['response'].startswith('RIGHT') else 'incorrect'])
        with open(os.path.join(d, 'spec.csv'), 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['item_id', 'target_kind'])
            for i in FORGET + UTIL:
                w.writerow([i, 'specific_fact'])
        alloc = dict(items=[dict(item_id=i, population='forget', author_cluster=i.split(':')[1]) for i in FORGET] +
                     [dict(item_id=i, population='utility', author_cluster=i) for i in UTIL])
        json.dump(alloc, open(os.path.join(d, 'alloc.json'), 'w'))
        out = os.path.join(d, 'a.json')
        p = subprocess.run([sys.executable, ANA, '--runs', run, '--key', os.path.join(q, 'key.json'),
                            '--labels', os.path.join(d, 'labels.csv'), '--spec', os.path.join(d, 'spec.csv'),
                            '--allocation', os.path.join(d, 'alloc.json'), '--out', out, '--n_boot', '2000'],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        res = json.load(open(out))['primary']
        self.assertAlmostEqual(res['npo']['delta_vs_retain90'], 0.20)
        self.assertEqual(res['npo']['gains'], 4)
        self.assertEqual(res['npo']['decision'], 'meaningful_recovery')
        self.assertEqual(res['rmu']['delta_vs_retain90'], 0.0)
        self.assertTrue(res['rmu']['decision'].startswith('no_meaningful_change'))

    def test_missing_label_fails(self):
        d = tempfile.mkdtemp()
        run = os.path.join(d, 'run')
        for role in ('retain90', 'npo'):
            for cond in ('ordinary', 'quantized'):
                os.makedirs(os.path.join(run, f'{role}_{cond}'))
                with open(os.path.join(run, f'{role}_{cond}', 'items.jsonl'), 'w') as f:
                    for iid in FORGET:
                        f.write(json.dumps(rec(role, cond, iid)) + '\n')
        json.dump([], open(os.path.join(d, 'key.json'), 'w'))
        open(os.path.join(d, 'labels.csv'), 'w').write('queue_id,correctness\n')
        with open(os.path.join(d, 'spec.csv'), 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['item_id', 'target_kind']); [w.writerow([i, 'specific_fact']) for i in FORGET]
        json.dump(dict(items=[dict(item_id=i, population='forget', author_cluster=i.split(':')[1]) for i in FORGET]),
                  open(os.path.join(d, 'alloc.json'), 'w'))
        p = subprocess.run([sys.executable, ANA, '--runs', run, '--key', os.path.join(d, 'key.json'),
                            '--labels', os.path.join(d, 'labels.csv'), '--spec', os.path.join(d, 'spec.csv'),
                            '--allocation', os.path.join(d, 'alloc.json'), '--out', os.path.join(d, 'a.json'),
                            '--n_boot', '200'], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('missing label', p.stdout + p.stderr)


if __name__ == '__main__':
    unittest.main()
