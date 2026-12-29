#!/usr/bin/env python3
"""Evalúa datos locales con un solo proceso de modelo; salida no calibrada."""
import argparse, hashlib, json, os, pathlib, select, subprocess, sys, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--dataset',required=True);p.add_argument('--model',required=True);p.add_argument('--output',required=True);p.add_argument('--engine',default=str(ROOT/'build/system-one-api'));p.add_argument('--timeout',type=int,default=600);a=p.parse_args()
 output=pathlib.Path(a.output)
 if output.exists():raise ValueError('El archivo de salida ya existe')
 data=json.loads(pathlib.Path(a.dataset).read_text(encoding='utf8'))
 if data.get('schema_version')!=1 or not isinstance(data.get('question'),dict) or not isinstance(data.get('examples'),list) or not data['examples']:raise ValueError('Dataset inválido')
 if digest(a.model)!='6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e':raise ValueError('Hash del modelo no coincide')
 env=os.environ.copy();env['MYLLM_API_ENGINE_PATH']=str(pathlib.Path(a.engine).resolve())
 cmd=[sys.executable,str(ROOT/'bin/system-one'),'--model',str(pathlib.Path(a.model).resolve()),'--experimental','--research-score']
 process=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf8',env=env,bufsize=1)
 results=[]
 try:
  for item in data['examples']:
   request={'state':item['state'],'questions':{'evaluation':data['question']}}
   line=json.dumps(request,ensure_ascii=False,separators=(',',':'))
   if len(line.encode('utf8'))>65536:raise ValueError('Ejemplo excede 64 KiB')
   process.stdin.write(line+'\n');process.stdin.flush()
   ready,_,_=select.select([process.stdout],[],[],a.timeout)
   if not ready:raise TimeoutError('El evaluador excedió el plazo')
   response=json.loads(process.stdout.readline())
   if response.get('calibration_status')!='uncalibrated_research_only':raise ValueError('Falló la puntuación real')
   item=dict(item);item['raw_log_scores']=response['raw_log_scores'];item['candidate_keys']=response['candidate_keys'];results.append(item)
  process.stdin.close()
  if process.wait(timeout=30)!=0:raise RuntimeError('Falló el proceso de inferencia')
 except Exception:
  process.kill();process.wait();raise
 result={'schema_version':1,'question':data['question'],'scope':data.get('scope'),'model_sha256':digest(a.model),'engine_sha256':digest(a.engine),'llama_commit':'74d4f5b041ad837153b0e90fc864b8290e01d8d5','template_version':'myslm-index-v1','source_dataset_sha256':digest(a.dataset),'examples':results,'calibration_status':'uncalibrated_research_only'}
 output.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile('w',encoding='utf8',dir=output.parent,delete=False) as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n');temp=f.name
 os.replace(temp,output);print('Puntuaciones no calibradas guardadas:',output)
if __name__=='__main__':
 try:main()
 except Exception as e:print('Evaluación fallida:',e,file=sys.stderr);sys.exit(1)
