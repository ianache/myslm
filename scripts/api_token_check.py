#!/usr/bin/env python3
"""Comprueba rechazo de contexto excesivo y recuperación con modelo real."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
root=Path('/work');engine=root/'build-linux/system-one-api';model=root/'models/qwen2.5-1.5b-instruct-q4_k_m.gguf'
def body(state):return json.dumps({'state':state,'questions':{'q':{'type':'noul','instructions':'¿Es urgente?'}}},ensure_ascii=False)+'\n'
env=os.environ.copy();env['MYLLM_USE_CURRENT_CGROUP']='1';env['MYLLM_API_ENGINE_PATH']=str(engine)
def drop():os.setgid(1000);os.setuid(1000)
p=subprocess.run([sys.executable,str(root/'bin/system-one'),'--model',str(model),'--experimental','--research-score'],input=body('palabra '*4000)+body('Necesito ayuda ahora.'),capture_output=True,text=True,encoding='utf8',env=env,preexec_fn=drop,timeout=600)
try:out=[json.loads(line) for line in p.stdout.splitlines()]
except ValueError:out=[]
ok=p.returncode==0 and len(out)==2 and out[0].get('error',{}).get('code')=='CONTEXT_LIMIT' and out[1].get('calibration_status')=='uncalibrated_research_only'
r={'engine_sha256':hashlib.sha256(engine.read_bytes()).hexdigest(),'passed':ok,'case':'overflow_then_short_request','exact_boundary_tested':False,'response_codes':[x.get('error',{}).get('code',x.get('calibration_status')) for x in out]}
(root/'reports/api-token.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(r));sys.exit(0 if ok else 1)
