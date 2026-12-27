#!/usr/bin/env python3
"""Consolida evidencias locales y rechaza datos de otra compilación."""
import argparse, datetime, hashlib, json, re, subprocess, sys
from pathlib import Path

MODEL_SHA='6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e'
LLAMA_SHA='74d4f5b041ad837153b0e90fc864b8290e01d8d5'
p=argparse.ArgumentParser();p.add_argument('--model',required=True);p.add_argument('--report-prefix',default='acceptance');a=p.parse_args()
def digest(path):
 if not path.is_file(): return None
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(name):
 try: return json.loads((Path('reports')/name).read_text(encoding='utf8'))
 except (OSError,ValueError): return None
model=Path(a.model);model_sha=digest(model);engine_sha=digest(Path('build-linux/chat-engine'));launcher_sha=digest(Path('bin/chat'));source_sha=digest(Path('src/chat.cpp'))
ids=['M01','F01','F02','F03','F04','Q01','R01']
report={'date_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'model':str(model),'model_sha256':model_sha,'engine_sha256':engine_sha,'launcher_sha256':launcher_sha,'criteria':{i:{'status':'pendiente','reason':'Falta evidencia válida para esta versión.'} for i in ids}}
def set_result(key,ok,reason,evidence):
 report['criteria'][key]={'status':'aprobado' if ok else 'fallido','reason':reason,'evidence':evidence}
def matches(data): return bool(data and engine_sha and data.get('engine_sha256')==engine_sha)
def all_checks(data,names): return all(data.get('checks',{}).get(name) is True for name in names)
if model_sha == MODEL_SHA and engine_sha:
 sessions=[read('cert-session-'+str(i)+'.json') for i in (1,2,3)]
 session_names=['limit','swap_disabled','peak','oom','exit','turns','near_limit','trim','stress','reset']
 if all(matches(x) for x in sessions):
  ok=True
  for i,x in enumerate(sessions,1):
   try:
    before=x['events_before'];after=x['events_after'];metrics=x['metrics'];b=x['boundary']
    ok &= (x['case']==str(i) and x['status']=='aprobado' and x['model'].endswith(model.name) and x['conversation']['exit']==0 and all_checks(x,session_names)
      and int(x['memory_max'])<=2_000_000_000 and x['swap_max']=='0' and x['swap_current']=='0' and int(x['memory_peak'])<=2_000_000_000
      and after['oom']==before['oom'] and after['oom_kill']==before['oom_kill'] and len(metrics)==32 and metrics[0]['prompt_tokens']==1792
      and all(0<z['generated']<=256 for z in metrics) and metrics[-1]['generated']==256 and x['trims']>=1 and x['stress_256']
      and x['audit']['exit']==0 and b['exact_tokens']==1792 and b['excess_tokens']==1793
      and all(b[k] is True for k in ['exact_accepted','excess_rejected','history_unchanged','complete_trim','reset_distinct']))
   except (KeyError,TypeError,ValueError): ok=False
  report['memory_peak_bytes']=[int(x['memory_peak']) for x in sessions if x.get('memory_peak') is not None]
  report['sessions']=[{'case':x['case'],'memory_max':x['memory_max'],'swap_max':x['swap_max'],'peak':x['memory_peak'],'events_before':x['events_before'],'events_after':x['events_after'],'cache_state':x['cache_state'],'first_token_ms':x['metrics'][0]['first_ms'] if x.get('metrics') else None,'generation_tokens_per_second':round(sum(max(0,m['generated']-1) for m in x['metrics'])/sum(max(0,m['seconds']-m['first_ms']/1000) for m in x['metrics']),3) if x.get('metrics') and sum(max(0,m['seconds']-m['first_ms']/1000) for m in x['metrics'])>0 else None} for x in sessions]
  set_result('M01',bool(ok),'Tres cgroups independientes con 30 turnos, recorte y estrés de 256 tokens.', ['cert-session-1.json','cert-session-2.json','cert-session-3.json'])
 net=read('network-current.json')
 if matches(net) and net.get('launcher_sha256')==launcher_sha:
  try:
   traces=[(Path('reports')/Path(net[name]['trace']).name).read_text(encoding='utf8') for name in ('single','interactive')]
   ok=all_checks(net,['single','interactive']) and all(net[k]['exit']==0 and net[k]['stdout'].strip() and not net[k]['network_calls'] for k in ('single','interactive')) and all('exited with 0' in t and not re.search(r'^\s*\d+\s+[A-Za-z_][A-Za-z_0-9]*\(',t,re.MULTILINE) for t in traces)
  except (OSError,KeyError,TypeError): ok=False
  set_result('F01',bool(ok),'Modos interactivo y único sin red; traza de llamadas de red.', ['network-current.json','network-single.trace','network-interactive.trace'])
 cache=read('cache-validation.json');prompt=read('prompt-inspection.json')
 if matches(cache) and matches(prompt):
  ok=all(cache.get(k) is True for k in ['same_output','key_recalled','reset_seen']) and all_checks(prompt,['earlier_prompt_has_secret','reset_prompt_excludes_secret','normal_exit'])
  set_result('F02',ok,'Clave recuperada y prompt real posterior al reinicio inspeccionado.', ['cache-validation.json','prompt-inspection.json'])
 functional=read('functional-current.json')
 if matches(functional) and all(matches(x) for x in sessions):
  ok=functional.get('checks',{}).get('rejection') is True and all(x.get('audit',{}).get('exit')==0 and x.get('boundary',{}).get('exact_tokens')==1792 and x.get('boundary',{}).get('excess_tokens')==1793 and x.get('boundary',{}).get('complete_trim') is True for x in sessions)
  set_result('F03',ok,'Límites reales, rechazo sin modificar historial y recorte por pares.', ['functional-current.json','cert-session-1.json','cert-session-2.json','cert-session-3.json'])
 unlimited=read('launcher-unlimited.json')
 if matches(functional) and matches(unlimited) and matches(net) and unlimited.get('launcher_sha256')==launcher_sha and net.get('launcher_sha256')==launcher_sha:
  ok=all_checks(functional,['invalid','missing','corrupt','empty','eof','rejection','no_orphans']) and unlimited.get('refuses_unlimited') is True and all_checks(net,['single','interactive'])
  set_result('F04',ok,'Errores, EOF, salida, ausencia de huérfanos y lanzador que falla sin límite.', ['functional-current.json','launcher-unlimited.json','network-current.json'])
 quality=read('quality-current.json');review=read('quality-review.json')
 if matches(quality) and matches(review):
  lines=quality.get('stdout','').splitlines()
  def normalize(v): return re.sub(r'[\s.!?¡¿]+$','', ' '.join(v.casefold().split()))
  if quality.get('exit')==0 and len(lines)==5:
   exact=[normalize(lines[i])==normalize(v) for i,v in enumerate(['15','Valencia','Buenos días'])]
   manual=[review.get(k,{}).get('pass') is True and review.get(k,{}).get('response')==lines[i] for i,k in [(3,'summary'),(4,'polite')]]
   score=sum(exact)+sum(manual);report['quality']={'score':score,'exact':exact,'manual':manual}
   set_result('Q01',score>=4,'Cinco sesiones limpias; resumen y cortesía revisados manualmente.', ['quality-current.json','quality-review.json'])
 env=read('environment-current.json')
 if env:
  try:
   head=subprocess.run(['git','rev-parse','HEAD'],capture_output=True,text=True,check=True).stdout.strip()
   dirty=subprocess.run(['git','status','--porcelain'],capture_output=True,text=True,check=True).stdout.strip()
  except (OSError,subprocess.SubprocessError): head=None;dirty='unknown'
  h=env.get('sha256',{});ok=bool(head and head==env.get('project_commit') and not dirty and env.get('project_commit') and env.get('project_dirty') is False and env.get('cpu') and env.get('guest_ram_bytes') and env.get('kernel') and env.get('llama_commit')==LLAMA_SHA and h.get('model')==model_sha and h.get('engine')==engine_sha and h.get('launcher')==launcher_sha and h.get('source')==source_sha and env.get('parameters')=={'context':2048,'output':256,'batch':128,'threads':2,'sampling':'greedy','gpu_layers':0})
  if ok: set_result('R01',True,'Revisión limpia, parámetros, plataforma y hashes registrados.', ['environment-current.json'])
  report['environment']=env
Path('reports').mkdir(exist_ok=True)
(Path('reports')/(a.report_prefix+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
summary='# Aceptación\n\n'+'\n'.join('- '+k+': '+v['status']+' — '+v['reason'] for k,v in report['criteria'].items())+'\n'
if report.get('sessions'):
 summary+='\nPicos por sesión (bytes): '+', '.join(str(x['peak']) for x in report['sessions'])+'.\n'
 summary+='Tiempo hasta el primer token de la entrada máxima (ms): '+', '.join(str(x['first_token_ms']) for x in report['sessions'])+'.\n'
 summary+='Velocidad media de generación observada (tokens/s): '+', '.join(str(x['generation_tokens_per_second']) for x in report['sessions'])+'.\n'
if report.get('quality'): summary+='Calidad básica: '+str(report['quality']['score'])+'/5.\n'
if report.get('environment'): summary+='Revisión del proyecto: '+str(report['environment'].get('project_commit'))+'.\n'
(Path('reports')/(a.report_prefix+'.md')).write_text(summary,encoding='utf8')
passed=all(item['status']=='aprobado' for item in report['criteria'].values())
print('Aceptación aprobada.' if passed else 'Aceptación incompleta o fallida; consulte reports.',file=sys.stderr)
sys.exit(0 if passed else 1)
