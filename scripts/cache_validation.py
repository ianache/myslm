#!/usr/bin/env python3
import hashlib,json,subprocess,sys,time
from pathlib import Path
engine='/work/build-linux/chat-engine'
model='/work/models/qwen2.5-1.5b-instruct-q4_k_m.gguf'
conversation='Mi clave de prueba es LUNA42. Responde solo entendido.\n¿Cuál es mi clave? Responde solo la clave.\n/reset\nResponde solo hola.\n/exit\n'
def run(flags):
    start=time.monotonic()
    try:
        p=subprocess.run([engine,'--model',model,*flags],input=conversation,text=True,errors='replace',capture_output=True,timeout=600)
        return {'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'seconds':time.monotonic()-start}
    except subprocess.TimeoutExpired: return {'exit':None,'stderr':'timeout'}
a=run([]);b=run(['--no-cache'])
result={'engine_sha256':hashlib.sha256(Path(engine).read_bytes()).hexdigest(),'cache':a,'without_cache':b,
        'same_output':a.get('exit')==0 and b.get('exit')==0 and a.get('stdout')==b.get('stdout'),
        'key_recalled':len(a.get('stdout','').splitlines()) == 3 and 'LUNA42' in a.get('stdout','').splitlines()[1],'reset_seen':'Conversación reiniciada' in a.get('stderr','')}
Path('/work/reports').mkdir(exist_ok=True)
Path('/work/reports/cache-validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({k:result[k] for k in ('same_output','key_recalled','reset_seen')}),flush=True)
sys.exit(0 if all(result[k] for k in ('same_output','key_recalled','reset_seen')) else 1)
