import hashlib,json,math,os,subprocess,sys,time
from pathlib import Path
root=Path('/work');engine=root/'build-linux/system-one-api';model=root/'models/qwen2.5-1.5b-instruct-q4_k_m.gguf'
questions=[{'type':'noul','instructions':'¿Es urgente?'},{'type':'choice','instructions':'Elige','criteria':{'facturacion':'pago','soporte':'error'}},{'type':'score','instructions':'Impacto','criteria':['bajo','medio','alto']}]
body=''.join(json.dumps({'state':'Mi pago falló hoy.','questions':{'q':q}},ensure_ascii=False)+'\n' for q in questions)
env=os.environ.copy();env['MYLLM_USE_CURRENT_CGROUP']='1';env['MYLLM_API_ENGINE_PATH']=str(engine)
def unprivileged():os.setgid(1000);os.setuid(1000)
def run(flags):
 try:
  p=subprocess.run([sys.executable,str(root/'bin/system-one'),'--model',str(model),'--experimental','--research-score',*flags],input=body,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=900,env=env,preexec_fn=unprivileged)
  return {'exit':p.returncode,'responses':[json.loads(line) for line in p.stdout.splitlines()],'stderr':p.stderr}
 except (subprocess.TimeoutExpired,ValueError) as e:return {'exit':None,'error':str(e),'responses':[]}
a=run([]);b=run(['--no-cache']);diffs=[];mismatch=False
if a['exit']==b['exit']==0 and len(a['responses'])==len(b['responses'])==3:
 for x,y in zip(a['responses'],b['responses']):
  if x.get('candidate_keys')!=y.get('candidate_keys') or len(x.get('raw_log_scores',[]))!=len(y.get('raw_log_scores',[])):mismatch=True;continue
  diffs.extend(abs(l-r) for l,r in zip(x['raw_log_scores'],y['raw_log_scores']))
max_diff=max(diffs) if diffs and not mismatch else None
r={'engine_sha256':hashlib.sha256(engine.read_bytes()).hexdigest(),'cache':a,'without_cache':b,'max_absolute_difference':max_diff,'tolerance':0.0001,'passed':max_diff is not None and math.isfinite(max_diff) and max_diff<=.0001}
(root/'reports').mkdir(exist_ok=True);(root/'reports/api-score-compare.json').write_text(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
print(json.dumps({'passed':r['passed'],'max_absolute_difference':max_diff}),flush=True);sys.exit(0 if r['passed'] else 1)
