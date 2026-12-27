import json, platform, subprocess, sys, time
from pathlib import Path
engine='/work/build-linux/chat-engine'
model='/work/models/qwen2.5-0.5b-instruct-q4_k_m.gguf'
case=sys.argv[1]
cg=Path('/sys/fs/cgroup')
def read(n):
    try: return (cg/n).read_text().strip()
    except OSError: return None

def run(args, data=None, timeout=1800):
    start=time.monotonic()
    try:
        p=subprocess.run([engine,'--model',model,*args],input=data,capture_output=True,text=True,errors='replace',timeout=timeout)
        return {'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'seconds':round(time.monotonic()-start,3)}
    except subprocess.TimeoutExpired:
        return {'exit':None,'stderr':'timeout','seconds':round(time.monotonic()-start,3)}

r={'case':case,'platform':platform.platform(),'memory_max':read('memory.max'),'swap_max':read('memory.swap.max'),'events_before':read('memory.events'),'cache_state':'desconocido'}
line='Responde solo OK. Datos: '+('rojo azul verde amarillo ' * 45)
conversation='Hola.\n' + '\n'.join([line]*30) + '\n/reset\nHola.\n/exit\n'
print('Iniciando 30 turnos de la sesión '+case, flush=True)
r['conversation']=run([],conversation)
Path('/work/reports').mkdir(exist_ok=True)
Path('/work/reports/session-'+case+'.partial.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('Conversación terminada; iniciando estrés de 256 tokens', flush=True)
r['stress']=run(['--stress','--prompt','Escribe una historia larga en español.'])
r['memory_peak']=read('memory.peak');r['memory_current']=read('memory.current');r['swap_current']=read('memory.swap.current');r['events_after']=read('memory.events')
Path('/work/reports').mkdir(exist_ok=True)
Path('/work/reports/session-'+case+'.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'case':case,'memory_peak':r['memory_peak'],'events':r['events_after'],'conversation_exit':r['conversation']['exit'],'stress_exit':r['stress']['exit'],'trims':r['conversation']['stderr'].count('retiraron turnos antiguos'),'stress_256':'256 tokens generados' in r['stress']['stderr']},ensure_ascii=False))
