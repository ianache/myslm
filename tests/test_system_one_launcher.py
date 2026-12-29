import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
class LauncherTests(unittest.TestCase):
 def test_fails_closed_without_cgroup(self):
  env=os.environ.copy();env.pop('MYLLM_CGROUP_PARENT',None);env.pop('MYLLM_USE_CURRENT_CGROUP',None)
  p=subprocess.run([sys.executable,str(ROOT/'bin/system-one'),'--model','missing.gguf'],capture_output=True,text=True,env=env)
  self.assertEqual(p.returncode,1)
  self.assertIn('cgroup',p.stderr.lower())
if __name__=='__main__':unittest.main()
