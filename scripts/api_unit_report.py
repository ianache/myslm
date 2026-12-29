import hashlib,json,subprocess,sys,time
from pathlib import Path
root=Path('/work');engine=root/'build-linux/system-one-api';binary=root/'build-linux/system-one-unit'
p=subprocess.run([str(binary)],capture_output=True,text=True,timeout=30)
fixture=next((line[8:] for line in p.stdout.splitlines() if line.startswith('fixture=')),None)
if fixture:(root/'reports/api-sdk-fixture.json').write_text(fixture+'\n',encoding='utf8')
q=subprocess.run([sys.executable,'-m','unittest','discover','-s',str(root/'tests'),'-p','test_system_one*.py','-v'],capture_output=True,text=True,timeout=120,cwd=root)
r={'engine_sha256':hashlib.sha256(engine.read_bytes()).hexdigest(),'cpp_exit':p.returncode,'cpp_output':p.stdout,'python_exit':q.returncode,'python_stderr':q.stderr,'status':'passed' if p.returncode==q.returncode==0 else 'failed'}
(root/'reports').mkdir(exist_ok=True);(root/'reports/api-unit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(r['status']);sys.exit(0 if r['status']=='passed' else 1)
