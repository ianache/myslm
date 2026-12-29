#!/usr/bin/env python3
"""Prueba parcial: API sin perfiles y puntuación de investigación real."""
import hashlib,http.client,json,math,os,socket,subprocess,sys,tempfile,time
from pathlib import Path
root=Path('/work');engine=root/'build-linux/system-one-api';model=root/'models/qwen2.5-1.5b-instruct-q4_k_m.gguf';cg=Path('/sys/fs/cgroup')
def read(name):
 try:return (cg/name).read_text().strip()
 except OSError:return None
def events():
 v=read('memory.events');return dict((k,int(x)) for k,x in (line.split() for line in v.splitlines())) if v else None
def request(port,method,path,body=None):
 c=http.client.HTTPConnection('127.0.0.1',port,timeout=30)
 try:
  c.request(method,path,body=body.encode('utf8') if isinstance(body,str) else body,headers={'Content-Type':'application/json; charset=utf-8'} if body is not None else {})
  r=c.getresponse();return {'status':r.status,'body':r.read().decode('utf8','replace')}
 finally:c.close()
def child_flags():os.setgid(1000);os.setuid(1000)
def start_env():
 env=os.environ.copy();env['MYLLM_USE_CURRENT_CGROUP']='1';env['MYLLM_API_ENGINE_PATH']=str(engine);return env
with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
report={'kind':'partial_api_probe','engine_sha256':hashlib.sha256(engine.read_bytes()).hexdigest(),'memory_max':read('memory.max'),'swap_max':read('memory.swap.max'),'events_before':events(),'cache_state':'unknown','checks':{}}
args=[sys.executable,str(root/'bin/system-one'),'--model',str(model),'--port',str(port)]
log=tempfile.TemporaryFile(mode='w+',encoding='utf8');failure=None
p=subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=log,env=start_env(),preexec_fn=child_flags)
try:
 until=time.monotonic()+240
 while True:
  if p.poll() is not None:raise RuntimeError('El servidor terminó durante el arranque')
  try:
   if request(port,'GET','/healthz')['status']==200:break
  except (OSError,http.client.HTTPException):pass
  if time.monotonic()>until:raise TimeoutError('Arranque agotó el plazo')
  time.sleep(.5)
 report['health']=request(port,'GET','/healthz');report['ready']=request(port,'GET','/readyz')
 body={'state':'Mi pago falló y necesito ayuda','questions':{'n':{'type':'noul','instructions':'¿Es urgente?'},'c':{'type':'choice','instructions':'Equipo','criteria':{'facturacion':'pago','soporte':'tecnico'}},'s':{'type':'score','instructions':'Impacto','criteria':['bajo','medio','alto']}}}
 report['unavailable']=request(port,'POST','/v1/systemone',json.dumps(body,ensure_ascii=False))
 report['research_route_disabled']=request(port,'POST','/internal/research-score',json.dumps(body,ensure_ascii=False))
 report['duplicate']=request(port,'POST','/v1/systemone','{"state":"x","state":"y","questions":{}}')
 report['invalid']=request(port,'POST','/v1/systemone',json.dumps({'state':'x','questions':{'x':{'type':'score','instructions':'q','criteria':['uno']}}}))
 report['large']=request(port,'POST','/v1/systemone','x'*65537)
 report['checks'].update({'research_route_disabled':report['research_route_disabled']['status']==404,'health':report['health']['status']==200,'not_ready':report['ready']['status']==503,'calibration_unavailable':report['unavailable']['status']==503 and 'CALIBRATION_UNAVAILABLE' in report['unavailable']['body'],'duplicate':report['duplicate']['status']==400,'invalid':report['invalid']['status']==422,'body_limit':report['large']['status']==413})
except Exception as e:
 failure=str(e);report['checks']['startup']=False
finally:
 p.terminate()
 try:report['server_exit']=p.wait(timeout=30)
 except subprocess.TimeoutExpired:p.kill();report['server_exit']=p.wait();report['server_forced']=True
 report['checks']['server_closed_cleanly']=report['server_exit']==0
if failure:
 log.seek(0);report['startup_error']=failure;report['startup_stderr']=log.read();report['memory_peak']=read('memory.peak');report['events_after']=events()
 (root/'reports').mkdir(exist_ok=True);(root/'reports/api-probe.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(failure,file=sys.stderr);sys.exit(1)
log.close()
print('API sin perfil comprobada; iniciando puntuación real de investigación.',flush=True)
questions=[{'type':'noul','instructions':'¿Solicita ayuda urgente?'},{'type':'choice','instructions':'¿Qué equipo?','criteria':{'facturacion':'pago','soporte':'problemas técnicos'}},{'type':'score','instructions':'Impacto','criteria':['bajo','medio','alto']}]
data=''.join(json.dumps({'state':'El pago falló y necesito ayuda hoy.','questions':{'q':q}},ensure_ascii=False)+'\n' for q in questions)
r=subprocess.run([*args,'--experimental','--research-score'],input=data,capture_output=True,text=True,encoding='utf8',errors='replace',env=start_env(),timeout=900,preexec_fn=child_flags)
report['research_exit']=r.returncode
try:
 results=[json.loads(x) for x in r.stdout.splitlines()]
 report['research_results']=results
 report['checks']['real_scoring']=r.returncode==0 and len(results)==3 and all(x.get('calibration_status')=='uncalibrated_research_only' and len(x.get('candidate_keys',[]))==len(x.get('raw_log_scores',[])) and all(math.isfinite(v) for v in x.get('raw_log_scores',[])) for x in results)
except (ValueError,TypeError):report['checks']['real_scoring']=False
report['memory_peak']=read('memory.peak');report['swap_current']=read('memory.swap.current');report['events_after']=events()
before=report['events_before'];after=report['events_after'];report['checks']['partial_memory']=bool(report['memory_peak'] and int(report['memory_peak'])<=2000000000 and report['swap_max']=='0' and report['swap_current']=='0' and before and after and before.get('oom')==after.get('oom') and before.get('oom_kill')==after.get('oom_kill'))
report['scope']='Partial: no reviewed calibration profile, no successful strict HTTP response, and scoring was measured after server exit.'
(root/'reports').mkdir(exist_ok=True);(root/'reports/api-probe.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'checks':report['checks'],'memory_peak':report['memory_peak']},ensure_ascii=False),flush=True)
sys.exit(0 if all(report['checks'].values()) else 1)
