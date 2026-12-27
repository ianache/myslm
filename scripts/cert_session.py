#!/usr/bin/env python3
"""Una sesión reproducible; ejecutar una por contenedor/cgroup."""
import hashlib, json, os, platform, re, subprocess, sys, time
from pathlib import Path

engine='/work/build-linux/chat-engine'
model='/work/models/qwen2.5-1.5b-instruct-q4_k_m.gguf'
case=sys.argv[1]
cg=Path('/sys/fs/cgroup')
report_dir=Path('/work/reports')
report_dir.mkdir(exist_ok=True)
report_path=report_dir / ('cert-session-'+case+'.json')
def read(name):
    try: return (cg/name).read_text().strip()
    except OSError: return None
def events():
    raw=read('memory.events')
    return dict((k,int(v)) for k,v in (line.split() for line in raw.splitlines())) if raw else None
def run(args, data=None, timeout=1800):
    started=time.monotonic()
    try:
        p=subprocess.run([engine,'--model',model,*args],input=data,capture_output=True,text=True,errors='replace',timeout=timeout)
        return {'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'seconds':round(time.monotonic()-started,3)}
    except subprocess.TimeoutExpired as e:
        return {'exit':None,'stdout':(e.stdout or b'').decode('utf8','replace') if isinstance(e.stdout,bytes) else (e.stdout or ''),'stderr':(e.stderr or b'').decode('utf8','replace') if isinstance(e.stderr,bytes) else (e.stderr or ''),'timeout':True,'seconds':round(time.monotonic()-started,3)}
def save(): report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

report={'case':case,'date_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'platform':platform.platform(),
        'model':model,'engine_sha256':hashlib.sha256(Path(engine).read_bytes()).hexdigest(),
        'cache_state':'desconocido','memory_max':read('memory.max'),'swap_max':read('memory.swap.max'),'events_before':events(),'status':'incompleto'}
save()
print('Auditoría del tokenizador',flush=True)
audit=run(['--audit-boundaries'],timeout=300);report['audit']=audit
try: boundary=json.loads(audit['stdout'])
except (ValueError,TypeError): boundary={}
report['boundary']=boundary;save()
if audit['exit'] != 0 or not boundary.get('fixture_repetitions'):
    report['reason']='Falló la auditoría de límites';save();sys.exit(1)
first='Responde solo sí. '+' gato'*boundary['fixture_repetitions']+boundary.get('fixture_suffix','')
turns=['Responde solo sí.']*30
conversation=first+'\n'+'\n'.join(turns)+'\n/reset\n/stress\nEscribe una historia larga en español.\n/exit\n'
print('Ejecutando entrada máxima, 30 turnos, reinicio y 256 tokens',flush=True)
r=run(['--test-commands'],conversation,timeout=1800);report['conversation']=r
metrics=[{'prompt_tokens':int(a),'generated':int(b),'first_ms':float(c),'seconds':float(d)} for a,b,c,d in re.findall(r'\[test prompt_tokens=(\d+) generated=(\d+) first_ms=([-+0-9.eE]+) seconds=([-+0-9.eE]+)\]',r['stderr'])]
report['metrics']=metrics
report['trims']=r['stderr'].count('retiraron turnos antiguos')
report['stress_256']='[stress: 256 tokens generados]' in r['stderr']
report['memory_peak']=read('memory.peak');report['swap_current']=read('memory.swap.current');report['events_after']=events()
before,after=report['events_before'],report['events_after']
report['checks']={
 'limit':report['memory_max'] is not None and int(report['memory_max'])<=2_000_000_000,
 'swap_disabled':report['swap_max']=='0' and report['swap_current']=='0',
 'peak':report['memory_peak'] is not None and int(report['memory_peak'])<=2_000_000_000,
 'oom':before is not None and after is not None and after.get('oom')==before.get('oom') and after.get('oom_kill')==before.get('oom_kill'),
 'exit':r['exit']==0,'turns':len(metrics)==32 and all(0<x['generated']<=256 for x in metrics),
 'near_limit':bool(metrics) and metrics[0]['prompt_tokens']==1792,
 'trim':report['trims']>=1,'stress':report['stress_256'] and bool(metrics) and metrics[-1]['generated']==256,
 'reset': 'Conversación reiniciada' in r['stderr'],
}
report['status']='aprobado' if all(report['checks'].values()) else 'fallido'
save();print(json.dumps({'case':case,'status':report['status'],'checks':report['checks'],'peak':report['memory_peak'],'seconds':r['seconds']},ensure_ascii=False),flush=True)
sys.exit(0 if report['status']=='aprobado' else 1)
