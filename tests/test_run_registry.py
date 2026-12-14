import os, subprocess, sys, unittest

SCRIPT = os.path.join(os.path.dirname(__file__), '..', 'scripts', 'run_registry.py')


class RunRegistryTest(unittest.TestCase):
    def test_every_run_registered_and_doc_current(self):
        p = subprocess.run([sys.executable, SCRIPT, 'check'], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, 'Register the new run in results/run-registry.json and run '
                                          '`python scripts/run_registry.py render`:\n' + p.stdout + p.stderr)


if __name__ == '__main__':
    unittest.main()
