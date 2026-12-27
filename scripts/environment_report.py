import datetime,hashlib,json,platform,subprocess
from pathlib import Path
root=Path('/work')
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def git(path):
 p=subprocess.run(['git','-c','safe.directory='+str(path),'-C',str(path),'rev-parse','HEAD'],capture_output=True,text=True)
 return p.stdout.strip() if p.returncode==0 else None
def dirty(path):
 p=subprocess.run(['git','-c','safe.directory='+str(path),'-C',str(path),'status','--porcelain'],capture_output=True,text=True)
 return bool(p.stdout.strip()) if p.returncode==0 else None
cpu=''
for line in Path('/proc/cpuinfo').read_text().splitlines():
 if line.startswith('model name'):cpu=line.split(':',1)[1].strip();break
mem=next((int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemTotal:')),None)
files={'model':root/'models/qwen2.5-1.5b-instruct-q4_k_m.gguf','engine':root/'build-linux/chat-engine','launcher':root/'bin/chat','source':root/'src/chat.cpp'}
r={'date_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'cpu':cpu,'guest_ram_bytes':mem,'kernel':platform.release(),'platform':platform.platform(),'project_commit':git(root),'project_dirty':dirty(root),'llama_commit':git(root/'vendor/llama.cpp'),'sha256':{k:sha(v) for k,v in files.items()},'parameters':{'context':2048,'output':256,'batch':128,'threads':2,'sampling':'greedy','gpu_layers':0},'cache_state':'desconocido'}
(root/'reports').mkdir(exist_ok=True);(root/'reports/environment-current.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(r,ensure_ascii=False),flush=True)
