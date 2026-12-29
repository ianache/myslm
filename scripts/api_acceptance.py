#!/usr/bin/env python3
"""Consolidación conservadora; la evidencia de chat no certifica la API."""
import argparse,datetime,hashlib,json,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--model',required=True);p.add_argument('--output',default='reports/api-acceptance.json');a=p.parse_args()
def digest(p):
 try:
  h=hashlib.sha256()
  with open(p,'rb') as f:
   for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
  return h.hexdigest()
 except OSError:return None
def read(p):
 try:return json.loads(Path(p).read_text(encoding='utf8'))
 except (OSError,ValueError):return None
engine=digest('build-linux/system-one-api');model=digest(a.model)
checks={name:{'status':'PENDIENTE','reason':reason} for name,reason in {
 'CT-01..06':'Faltan perfil calibrado aplicable y prueba positiva HTTP con SDK; la prueba de fixture es parcial.',
 'NUM-01..05':'Falta completar los casos numéricos y extremos con modelo real.',
 'CAL-01..05':'Faltan etiquetas humanas independientes, decisión de umbrales y perfil evaluado.',
 'CAL-06':'Faltan datos reales representativos y autorización para producción.',
 'MEM-01':'Faltan tres sesiones completas del servidor con carga y perfil válido bajo cgroup v2.',
 'SEC-01':'Faltan trazas de red e inyección para la API completa.',
 'OPS-01..04':'Faltan pruebas completas de cola, cancelación, aislamiento y seguridad.',
 'REP-01':'Faltan todos los informes y revisiones vinculados a esta versión.',
 'REG-01':'Falta ejecutar regresión integral del chat con la API actual.'}.items()}
probe=read('reports/api-probe.json');partial={}
if probe and probe.get('engine_sha256')==engine:
 partial={'checks':probe.get('checks'),'memory_peak':probe.get('memory_peak'),'scope':probe.get('scope'),'events_before':probe.get('events_before'),'events_after':probe.get('events_after')}
 before=probe.get('events_before') or {};after=probe.get('events_after') or {}
 if after.get('oom',0)>before.get('oom',0) or after.get('oom_kill',0)>before.get('oom_kill',0):checks['MEM-01']={'status':'FALLIDO','reason':'La medición parcial registró OOM.'}
unit=read('reports/api-unit.json');sdk=read('reports/api-sdk.json');comparison=read('reports/api-score-compare.json');tokens=read('reports/api-token.json')
partial_evidence={'unit':unit if unit and unit.get('engine_sha256')==engine else None,'sdk_fixture':sdk if sdk and sdk.get('engine_sha256')==engine else None,'cache_comparison':{'passed':comparison.get('passed'),'max_absolute_difference':comparison.get('max_absolute_difference')} if comparison and comparison.get('engine_sha256')==engine else None,'token_overflow':tokens if tokens and tokens.get('engine_sha256')==engine else None,'memory_sessions':[]}
for i in range(1,4):
 m=read('reports/api-memory-'+str(i)+'.json')
 if m and m.get('engine_sha256')==engine:
  partial_evidence['memory_sessions'].append({'case':m.get('case'),'status':m.get('status'),'memory_peak':m.get('memory_peak'),'events_after':m.get('events_after'),'scope':m.get('kind')})
report={'partial_evidence':partial_evidence,'date_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'model_sha256':model,'engine_sha256':engine,'criteria':checks,'partial_probe':partial,'release':'NO_APROBADO'}
out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
md=out.with_suffix('.md');md.write_text('# Aceptación de API\n\n'+'\n'.join('- '+k+': '+v['status']+' — '+v['reason'] for k,v in checks.items())+'\n',encoding='utf8')
print('Aceptación de API pendiente; consulte',out,file=sys.stderr);sys.exit(1)
