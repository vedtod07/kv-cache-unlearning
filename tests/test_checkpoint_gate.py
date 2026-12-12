import json, os, subprocess, sys, tempfile, unittest

SCRIPT = os.path.join(os.path.dirname(__file__), '..', 'scripts', 'checkpoint_gate.py')


def write(d, role, forget_nll, util_nll, condition='ordinary'):
    os.makedirs(os.path.join(d, role), exist_ok=True)
    with open(os.path.join(d, role, 'items.jsonl'), 'w') as f:
        for i in range(4):
            v = forget_nll if i < 2 else util_nll
            f.write(json.dumps(dict(model_role=role, condition=condition, status='ok',
                                    dataset_config='forget10' if i < 2 else 'retain90',
                                    logprob_parallel_sum=-v * 10, answer_token_count=10,
                                    ordinary_scoring_gate={'passed': True})) + '\n')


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
        self.assertEqual(res, {'npo': True, 'rmu': False, 'bad': False})

    def test_refuses_quantized(self):
        d = tempfile.mkdtemp()
        write(d, 'retain90', 2.0, 1.0)
        write(d, 'npo', 2.5, 1.0, condition='quantized')
        p, g = self.run_gate(d)
        self.assertNotEqual(p.returncode, 0)
        self.assertIsNone(g)


if __name__ == '__main__':
    unittest.main()
