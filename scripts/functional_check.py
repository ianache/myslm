import hashlib,json,os,subprocess,sys,tempfile,time
from pathlib import Path
engine='/work/build-linux/chat-engine';model='/work/models/qwen2.5-1.5b-instruct-q4_k_m.gguf'
def run(args,data=None,timeout=600):
 try:
  p=subprocess.run([engine,*args],input=data,capture_output=True,text=True,errors='replace',timeout=timeout)
  return {'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
 except subprocess.TimeoutExpired: return {'exit':None,'stderr':'timeout'}
r={'engine_sha256':hashlib.sha256(Path(engine).read_bytes()).hexdigest()}
r['invalid']=run(['--model',model,'--unknown'])
r['missing']=run(['--model','/no/model.gguf','--prompt','Hola'])
with tempfile.TemporaryDirectory() as d:
 bad=Path(d)/'corrupt.gguf';bad.write_bytes(b'not a model')
 r['corrupt']=run(['--model',str(bad),'--prompt','Hola'])
r['empty']=run(['--model',model,'--prompt',''])
r['eof']=run(['--model',model],data='')
boundary=json.loads(Path('/work/reports/cert-session-1.json').read_text(encoding='utf8'))['boundary']
excess='Responde solo sí. '+' gato'*(boundary['fixture_repetitions']+1)
conversation='Mi clave de prueba es LUNA42. Responde solo entendido.\n'+excess+'\n'+'x'*65537+'\n¿Cuál es mi clave? Responde solo la clave.\n/exit\n'
r['rejection']=run(['--model',model],data=conversation)
lines=r['rejection'].get('stdout','').splitlines();err=r['rejection'].get('stderr','')
r['checks']={'invalid':r['invalid']['exit']==2,'missing':r['missing']['exit']==1,'corrupt':r['corrupt']['exit']==1,'empty':r['empty']['exit']==2,'eof':r['eof']['exit']==0,'rejection':r['rejection']['exit']==0 and 'La entrada supera el contexto disponible' in err and 'superior a 64 KiB' in err and bool(lines) and 'LUNA42' in lines[-1]}
orphans=[]
for proc in Path('/proc').iterdir():
 if proc.name.isdigit():
  try:
   if os.readlink(proc/'exe') == engine: orphans.append(int(proc.name))
  except OSError: pass
r['orphan_pids']=orphans;r['checks']['no_orphans']=not orphans
Path('/work/reports').mkdir(exist_ok=True);Path('/work/reports/functional-current.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(r['checks']),flush=True);sys.exit(0 if all(r['checks'].values()) else 1)
