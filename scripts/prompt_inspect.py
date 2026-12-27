import hashlib,json,os,re,subprocess,sys
from pathlib import Path
engine=Path('/work/build-linux/chat-engine'); reports=Path('/work/reports');reports.mkdir(exist_ok=True)
Path('/tmp/myllm-prompt-input.txt').write_text('Mi clave de prueba es LUNA42. Responde solo entendido.\n¿Cuál es mi clave? Responde solo la clave.\n/reset\nResponde solo hola.\n/exit\n',encoding='utf8')
try:
 p=subprocess.run(['gdb','-q','-batch','-x','/work/scripts/prompt.gdb',str(engine)],capture_output=True,text=True,errors='replace',timeout=600,preexec_fn=lambda:(os.setgid(1000),os.setuid(1000)))
 result={'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
except subprocess.TimeoutExpired:
 result={'exit':None,'stdout':'','stderr':'timeout'}
logfile=Path('/tmp/myllm-prompt-gdb.log');log=logfile.read_text(encoding='utf8',errors='replace') if logfile.exists() else ''
(reports/'prompt-gdb.log').write_text(log,encoding='utf8')
blocks=re.findall(r'\[PROMPT_BEGIN (\d+)\]\n(.*?)\[PROMPT_END\]',log,re.DOTALL)
result['engine_sha256']=hashlib.sha256(engine.read_bytes()).hexdigest();result['prompt_count']=len(blocks)
result['checks']={'earlier_prompt_has_secret':any('LUNA42' in b for _,b in blocks[:-2]),'reset_prompt_excludes_secret':len(blocks)>=2 and all(n=='2' and 'LUNA42' not in b and 'Responde solo hola.' in b for n,b in blocks[-2:]),'normal_exit':result['exit']==0 and 'exited normally' in log}
(reports/'prompt-inspection.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(result['checks']),flush=True);sys.exit(0 if all(result['checks'].values()) else 1)
