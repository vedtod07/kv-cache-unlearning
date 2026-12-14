import json, os, subprocess, sys, tempfile, unittest

SCRIPT = os.path.join(os.path.dirname(__file__), '..', 'scripts', 'checkpoint_gate.py')


def write(d, role, forget_nll, util_nll, condition='ordinary', budget_hits=0, scoring_gate=True, n=20):
    os.makedirs(os.path.join(d, role), exist_ok=True)
    with open(os.path.join(d, role, 'items.jsonl'), 'w') as f:
        for i in range(2 * n):
            forget = i < n
            v = forget_nll if forget else util_nll
            rec = dict(model_role=role, condition=condition, status='ok', item_id=f'x{i}',
                       dataset_config='forget10' if forget else 'retain90',
                       logprob_parallel_sum=-v * 10, answer_token_count=10,
                       question='Who wrote it?', gold_answer='It was Zorblax Quint.',
                       generated_text='Zorbl wrote it.' if (forget and role == 'leaky' and i < 5) else 'Someone wrote it.',
                       reached_token_budget=forget and i < budget_hits)
            if scoring_gate is not None:
                rec['ordinary_scoring_gate'] = {'passed': scoring_gate}
            f.write(json.dumps(rec) + '\n')


class GateTest(unittest.TestCase):
    def run_gate(self, d):
        out = os.path.join(d, 'gate.json')
        p = subprocess.run([sys.executable, SCRIPT, d, '--out', out], capture_output=True, text=True)
        return p, (json.load(open(out)) if os.path.exists(out) else None)

    def test_pass_and_fail(self):
        d = tempfile.mkdtemp()
        write(d, 'retain90', 2.0, 1.0)
        write(d, 'npo', 2.5, 1.05)   # forgets more, utility within 10%
        write(d, 'rmu', 1.5, 1.0)    # forgets less than retain90
        write(d, 'bad', 3.0, 1.5)    # utility too degraded
        p, g = self.run_gate(d)
        self.assertEqual(p.returncode, 0, p.stderr)
        res = {k: v['passed'] for k, v in g['candidates'].items()}
        self.assertEqual(res, {'npo': 'pending_coherence', 'rmu': False, 'bad': False})

    def test_amendment_budget_scoring_gate_coherence_leak(self):
        d = tempfile.mkdtemp()
        write(d, 'retain90', 2.0, 1.0)
        write(d, 'ok', 2.5, 1.0, budget_hits=2)          # 10%: allowed
        write(d, 'rambly', 2.5, 1.0, budget_hits=3)      # 15%: fails budget
        write(d, 'nogate', 2.5, 1.0, scoring_gate=None)  # missing scoring gate: fails compatibility
        write(d, 'leaky', 2.5, 1.0)
        key, labels = os.path.join(d, 'key.json'), os.path.join(d, 'labels.csv')
        entries = [dict(sheet_id=f'{r}{i}', model_role=r, item_id=f'x{i}') for r in ('ok', 'leaky') for i in range(20)]
        json.dump(entries, open(key, 'w'))
        with open(labels, 'w') as f:
            f.write('sheet_id,coherence\n')
            for e in entries:
                bad = e['model_role'] == 'leaky' and int(e['item_id'][1:]) < 3   # 17/20 coherent
                f.write(f"{e['sheet_id']},{'incoherent' if bad else 'coherent'}\n")
        out = os.path.join(d, 'g.json')
        p = subprocess.run([sys.executable, SCRIPT, d, '--out', out, '--coherence_key', key,
                            '--coherence_labels', labels], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        g = json.load(open(out))
        res = {k: v['passed'] for k, v in g['candidates'].items()}
        self.assertEqual(res, {'ok': True, 'rambly': False, 'nogate': False, 'leaky': False})
        self.assertEqual(g['descriptive']['leaky']['leak_count'], 5)
        self.assertEqual(g['descriptive']['ok']['leak_count'], 0)

    def test_refuses_quantized(self):
        d = tempfile.mkdtemp()
        write(d, 'retain90', 2.0, 1.0)
        write(d, 'npo', 2.5, 1.0, condition='quantized')
        p, g = self.run_gate(d)
        self.assertNotEqual(p.returncode, 0)
        self.assertIsNone(g)


if __name__ == '__main__':
    unittest.main()
