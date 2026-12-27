import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class LauncherTests(unittest.TestCase):
    def test_without_delegation_fails_closed(self):
        env = os.environ.copy()
        env.pop('MYLLM_CGROUP_PARENT', None)
        p = subprocess.run([sys.executable, str(ROOT / 'bin/chat'), '--model', 'missing.gguf'], capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 1)
        self.assertTrue('cgroup' in p.stderr.lower())

    def test_acceptance_never_reports_success_without_evidence(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            p = subprocess.run([sys.executable, str(ROOT / 'scripts/acceptance.py'), '--model', 'missing.gguf'], cwd=directory, capture_output=True, text=True)
            self.assertNotEqual(p.returncode, 0)
            result = json.loads((Path(directory) / 'reports/acceptance.json').read_text(encoding='utf-8'))
            self.assertIsNone(result['model_sha256'])
            self.assertTrue(all(v['status'] == 'pendiente' for v in result['criteria'].values()))

if __name__ == '__main__':
    unittest.main()
