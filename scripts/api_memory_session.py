#!/usr/bin/env python3
"""Carga parcial: mide HTTP + inferencia real sin declarar calibración."""
import hashlib,http.client,json,math,os,socket,subprocess,sys,time
from pathlib import Path
root=Path('/work');engine=root/'build-linux/system-one-api';model=root/'models/qwen2.5-1.5b-instruct-q4_k_m.gguf';cg=Path('/sys/fs/cgroup');case=sys.argv[1]
def read(name):
 try:return (cg/name).read_text().strip()
 except OSError:return None
def events():
 x=read('memory.events');return dict((k,int(v)) for k,v in (line.split() for line in x.splitlines())) if x else None
def unprivileged():os.setgid(1000);os.setuid(1000)
def call(port,method,path,body=None):
 c=http.client.HTTPConnection('127.0.0.1',port,timeout=600)
 try:
  payload=json.dumps(body,ensure_ascii=False).encode('utf8') if body is not None else None;c.request(method,path,body=payload,headers={'Content-Type':'application/json'} if payload else {});r=c.getresponse();return r.status,json.loads(r.read().decode('utf8'))
 finally:c.close()
with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
env=os.environ.copy();env['MYLLM_USE_CURRENT_CGROUP']='1';env['MYLLM_API_ENGINE_PATH']=str(engine)
r={'case':case,'kind':'research_http_partial','engine_sha256':hashlib.sha256(engine.read_bytes()).hexdigest(),'memory_max':read('memory.max'),'swap_max':read('memory.swap.max'),'events_before':events(),'cache_state':'unknown','responses':[],'status':'incomplete'}
out=root/'reports'/('api-memory-'+case+'.json');out.parent.mkdir(exist_ok=True)
def save():out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
save();p=subprocess.Popen([sys.executable,str(root/'bin/system-one'),'--model',str(model),'--port',str(port),'--experimental','--research-http'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=env,preexec_fn=unprivileged)
try:
 deadline=time.monotonic()+240
 while True:
  if p.poll() is not None:raise RuntimeError('El servidor terminó durante el arranque')
  try:
   if call(port,'GET','/healthz')[0]==200:break
  except (OSError,http.client.HTTPException):pass
  if time.monotonic()>deadline:raise TimeoutError('Arranque excedió el plazo')
  time.sleep(.5)
 cases=[{'type':'noul','instructions':'¿Es urgente?'},{'type':'choice','instructions':'Elige el equipo','criteria':{'facturacion':'pago','soporte':'error técnico'}},{'type':'score','instructions':'Impacto','criteria':['bajo','medio','alto']}]
 for i in range(30):
  q=cases[i%3];start=time.monotonic();status,body=call(port,'POST','/internal/research-score',{'state':'El pago falló hoy.','questions':{'q':q}})
  ok=status==200 and body.get('calibration_status')=='uncalibrated_research_only' and len(body.get('raw_log_scores',[]))==len(body.get('candidate_keys',[])) and all(math.isfinite(x) for x in body.get('raw_log_scores',[]))
  r['responses'].append({'number':i+1,'type':q['type'],'status':status,'ok':ok,'seconds':time.monotonic()-start})
  if not ok:raise RuntimeError('Falló una evaluación de investigación')
  if i%5==4:save();print('Sesión',case,':',i+1,'de 30',flush=True)
 r['status']='completed'
except Exception as e:r['error']=str(e);r['status']='failed'
finally:
 p.terminate()
 try:r['server_exit']=p.wait(timeout=30)
 except subprocess.TimeoutExpired:p.kill();r['server_exit']=p.wait();r['forced']=True
 r['memory_peak']=read('memory.peak');r['swap_current']=read('memory.swap.current');r['events_after']=events();save()
print(json.dumps({'case':case,'status':r['status'],'requests':len(r['responses']),'peak':r['memory_peak'],'events':r['events_after'],'server_exit':r['server_exit']}),flush=True)
sys.exit(0 if r['status']=='completed' and r['server_exit']==0 else 1)
