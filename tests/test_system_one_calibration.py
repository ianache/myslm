import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('api_calibrate',ROOT/'scripts/api_calibrate.py')
cal=importlib.util.module_from_spec(spec);spec.loader.exec_module(cal)

class CalibrationTests(unittest.TestCase):
 def test_stable_softmax_and_ece(self):
  p=cal.dist([-1000,-1001],1.0)
  self.assertAlmostEqual(sum(p),1.0)
  self.assertGreater(p[0],p[1])
  error,bins=cal.ece([(0.8,1),(0.2,0)])
  self.assertAlmostEqual(error,0.2)
  self.assertEqual(sum(bins),2)
 def test_binary_brier_uses_positive_class(self):
  rows=[{'raw_log_scores':[0,0],'label':1}]
  self.assertAlmostEqual(cal.metrics(rows,1,2,[0.5,0.5],binary=True)['brier'],0.25)
  self.assertAlmostEqual(cal.metrics(rows,1,2,[0.5,0.5])['brier'],0.5)
 def test_no_profile_without_human_decision(self):
  with tempfile.TemporaryDirectory(dir=ROOT) as d:
   d=Path(d);engine=d/'engine';engine.write_bytes(b'unit-test-engine')
   scored={'schema_version':1,'calibration_status':'uncalibrated_research_only','model_sha256':cal.MODEL,'engine_sha256':cal.sha(engine),'llama_commit':cal.LLAMA,'template_version':'myslm-index-v1','scope':'synthetic_reviewed','question':{'type':'noul','instructions':'¿sí?'},'examples':[]}
   (d/'scored.json').write_text(json.dumps(scored),encoding='utf8');(d/'decision.json').write_text(json.dumps({'approved':False}),encoding='utf8')
   p=subprocess.run([sys.executable,str(ROOT/'scripts/api_calibrate.py'),'--scored',str(d/'scored.json'),'--output',str(d/'profile'),'--decision',str(d/'decision.json'),'--engine',str(engine)],capture_output=True,text=True)
   self.assertNotEqual(p.returncode,0);self.assertFalse((d/'profile').exists())

if __name__=='__main__':unittest.main()
