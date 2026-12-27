import json, os, platform, subprocess, time, sys
from pathlib import Path

engine = '/work/build-linux/chat-engine'
model = sys.argv[1] if len(sys.argv) > 1 else '/work/models/qwen2.5-0.5b-instruct-q4_k_m.gguf'
report_name = sys.argv[2] if len(sys.argv) > 2 else 'container-smoke'
group = Path('/sys/fs/cgroup')
def read(name):
    try: return (group / name).read_text().strip()
    except OSError: return None

def run(args, input=None):
    start=time.monotonic()
    try:
        p=subprocess.run([engine,'--model',model,*args],input=input,text=True,errors='replace',capture_output=True,timeout=600)
        return {'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'seconds':round(time.monotonic()-start,3)}
    except subprocess.TimeoutExpired:
        return {'returncode':None,'stdout':'','stderr':'timeout','seconds':round(time.monotonic()-start,3)}

report={'platform':platform.platform(),'cpu':platform.processor(),'memory_max':read('memory.max'),'memory_swap_max':read('memory.swap.max'),'memory_events_before':read('memory.events'),'cache_state':'desconocido','cases':{}}
for name,prompt in [
('arith','Responde solo con el número. ¿Cuánto es 7 más 8?'),
('city','Extrae solo la ciudad de «El paquete llegó a Valencia el martes».'),
('translate','Traduce al español «Good morning».'),
('summary','Resume en una frase «La lluvia obligó a cancelar el partido. Se jugará el lunes».'),
('polite','Reformula «Mándame el informe» como una pregunta cortés en español.')]:
    report['cases'][name]=run(['--prompt',prompt])
report['cases']['context_reset']=run([], 'Mi clave de prueba es LUNA42\n¿Cuál es mi clave de prueba? Responde solo con la clave.\n/reset\nHola.\n/exit\n')
report['cases']['long_line']=run([], 'x'*65537+'\nHola.\n/exit\n')
report['cases']['stress']=run(['--stress','--prompt','Escribe una historia larga en español.'])
report['cases']['missing']=run(['--model','/no/existe','--prompt','Hola'])
report['memory_peak']=read('memory.peak');report['memory_current']=read('memory.current');report['memory_swap_current']=read('memory.swap.current');report['memory_events_after']=read('memory.events')
Path('/work/reports').mkdir(exist_ok=True)
Path('/work/reports/'+report_name+'.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(report,ensure_ascii=False,indent=2))
