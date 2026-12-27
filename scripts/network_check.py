import hashlib,json,os,re,subprocess,sys
from pathlib import Path
root=Path('/work');engine=root/'build-linux/chat-engine';model=root/'models/qwen2.5-1.5b-instruct-q4_k_m.gguf'
os.environ['MYLLM_USE_CURRENT_CGROUP']='1';os.environ['MYLLM_ENGINE_PATH']=str(engine)
os.environ['LD_LIBRARY_PATH']='/work/.tools'
reports=root/'reports';reports.mkdir(exist_ok=True)
def run(name,args,data=None):
 trace=Path('/tmp')/('myllm-network-'+name+'.trace')
 saved_trace=reports/('network-'+name+'.trace')
 tracer=Path('/usr/bin/strace') if Path('/usr/bin/strace').exists() else root/'.tools/strace'
 cmd=[str(tracer),'-f','-e','trace=network','-o',str(trace),sys.executable,str(root/'bin/chat'),'--model',str(model),*args]
 try:
  p=subprocess.run(cmd,input=data,capture_output=True,text=True,errors='replace',timeout=600,preexec_fn=lambda:(os.setgid(1000),os.setuid(1000)))
  output=trace.read_text(encoding='utf8',errors='replace') if trace.exists() else ''
  saved_trace.write_text(output,encoding='utf8')
  calls=re.findall(r'^\s*\d+\s+([a-zA-Z_][a-zA-Z_0-9]*)\(',output,re.MULTILINE)
  return {'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'network_calls':calls,'trace':str(saved_trace)}
 except subprocess.TimeoutExpired: return {'exit':None,'stderr':'timeout','network_calls':[]}
r={'engine_sha256':hashlib.sha256(engine.read_bytes()).hexdigest(),'launcher_sha256':hashlib.sha256((root/'bin/chat').read_bytes()).hexdigest()}
r['single']=run('single',['--prompt','Responde solo con el número. ¿Cuánto es 7 más 8?'])
r['interactive']=run('interactive',[],data='Responde solo hola.\n/exit\n')
r['checks']={name:v['exit']==0 and bool(v['stdout'].strip()) and not v['network_calls'] and Path(v['trace']).exists() for name,v in [('single',r['single']),('interactive',r['interactive'])]}
(reports/'network-current.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(r['checks']),flush=True);sys.exit(0 if all(r['checks'].values()) else 1)
