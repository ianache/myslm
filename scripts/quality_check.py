import hashlib,json,subprocess,sys,time
from pathlib import Path
engine='/work/build-linux/chat-engine';model='/work/models/qwen2.5-1.5b-instruct-q4_k_m.gguf'
prompts=['Responde solo con el número. ¿Cuánto es 7 más 8?','Extrae solo la ciudad de «El paquete llegó a Valencia el martes».','Traduce al español «Good morning».','Resume en una frase «La lluvia obligó a cancelar el partido. Se jugará el lunes».','Reformula «Mándame el informe» como una pregunta cortés en español.']
conversation='\n/reset\n'.join(prompts)+'\n/exit\n'
t=time.monotonic()
try:
 p=subprocess.run([engine,'--model',model,'--test-commands'],input=conversation,capture_output=True,text=True,errors='replace',timeout=900)
 result={'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'seconds':time.monotonic()-t}
except subprocess.TimeoutExpired as e:
 result={'exit':None,'stderr':'timeout','seconds':time.monotonic()-t}
result.update({'engine_sha256':hashlib.sha256(Path(engine).read_bytes()).hexdigest(),'prompts':prompts})
Path('/work/reports').mkdir(exist_ok=True)
Path('/work/reports/quality-current.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(result,ensure_ascii=False),flush=True)
sys.exit(0 if result['exit']==0 else 1)
