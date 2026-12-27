import hashlib,json,os,subprocess,sys
from pathlib import Path
os.environ['MYLLM_USE_CURRENT_CGROUP']='1';os.environ['MYLLM_ENGINE_PATH']='/work/build-linux/chat-engine'
p=subprocess.run([sys.executable,'/work/bin/chat','--model','/work/models/qwen2.5-1.5b-instruct-q4_k_m.gguf','--prompt','Hola'],capture_output=True,text=True,errors='replace',timeout=30,preexec_fn=lambda:(os.setgid(1000),os.setuid(1000)))
r={'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'engine_sha256':hashlib.sha256(Path('/work/build-linux/chat-engine').read_bytes()).hexdigest()}
r['launcher_sha256']=hashlib.sha256(Path('/work/bin/chat').read_bytes()).hexdigest()
r['refuses_unlimited']=p.returncode==1 and 'El cgroup actual no limita memoria' in p.stderr and not p.stdout
Path('/work/reports').mkdir(exist_ok=True);Path('/work/reports/launcher-unlimited.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'refuses_unlimited':r['refuses_unlimited']}));sys.exit(0 if r['refuses_unlimited'] else 1)
