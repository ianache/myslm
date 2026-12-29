#!/usr/bin/env python3
"""Ajusta temperatura; nunca crea etiquetas ni aprueba umbrales humanos."""
import argparse,collections,datetime,hashlib,json,math,pathlib,random,shutil,sys
MODEL='6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e'
LLAMA='74d4f5b041ad837153b0e90fc864b8290e01d8d5'
def sha(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def dist(scores,temp):
 z=[x/temp for x in scores];m=max(z);e=[math.exp(x-m) for x in z];total=sum(e);return [x/total for x in e]
def loss(rows,t):return sum(-math.log(max(dist(r['raw_log_scores'],t)[r['label']],1e-15)) for r in rows)/len(rows)
def ece(values):
 bins=[[] for _ in range(10)]
 for probability,label in values:bins[min(9,int(probability*10))].append((probability,label))
 n=len(values);return sum(len(b)/n*abs(sum(p for p,_ in b)/len(b)-sum(y for _,y in b)/len(b)) for b in bins if b),[len(b) for b in bins]
def metrics(rows,temp,n,base,binary=False):
 probs=[dist(r['raw_log_scores'],temp) for r in rows];labels=[r['label'] for r in rows];pred=[max(range(n),key=lambda j:p[j]) for p in probs];conf=[];recalls=[];f1=[]
 for j in range(n):
  tp=sum(a==j and b==j for a,b in zip(labels,pred));fn=sum(a==j and b!=j for a,b in zip(labels,pred));fp=sum(a!=j and b==j for a,b in zip(labels,pred));rec=tp/(tp+fn) if tp+fn else 0;recalls.append(rec);f1.append(2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0)
  conf.append(ece([(p[j],int(y==j)) for p,y in zip(probs,labels)]))
 brier=sum(sum((p[j]-(y==j))**2 for j in ([1] if binary else range(n))) for p,y in zip(probs,labels))/len(rows)
 baseline=sum(sum((base[j]-(y==j))**2 for j in ([1] if binary else range(n))) for y in labels)/len(rows)
 return {'ece':max(x[0] for x in conf),'bin_counts':[x[1] for x in conf],'macro_f1':sum(f1)/n,'min_recall':min(recalls),'brier':brier,'baseline_brier':baseline,'brier_delta':brier-baseline,'log_loss':sum(-math.log(max(p[y],1e-15)) for p,y in zip(probs,labels))/len(rows),'mae':sum(abs(sum(j*p[j] for j in range(n))-y) for p,y in zip(probs,labels))/len(rows)}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--scored',required=True);ap.add_argument('--output',required=True);ap.add_argument('--decision',required=True);ap.add_argument('--engine',required=True);ap.add_argument('--bootstrap',type=int,default=1000);a=ap.parse_args()
 src=pathlib.Path(a.scored);out=pathlib.Path(a.output);decision_path=pathlib.Path(a.decision)
 if out.exists():raise ValueError('El directorio de salida ya existe')
 d=json.loads(src.read_text(encoding='utf8'));decision=json.loads(decision_path.read_text(encoding='utf8'));scope=d.get('scope');q=d.get('question',{});rows=d.get('examples')
 if d.get('schema_version')!=1 or d.get('calibration_status')!='uncalibrated_research_only' or d.get('model_sha256')!=MODEL or d.get('llama_commit')!=LLAMA or d.get('template_version')!='myslm-index-v1' or d.get('engine_sha256')!=sha(a.engine):raise ValueError('Proveniencia del motor o puntajes inválida')
 if scope not in ('synthetic_reviewed','real_reviewed') or decision.get('scope')!=scope or decision.get('approved') is not True or not str(decision.get('actor','')).startswith('human:') or len(str(decision.get('actor','')))<=6 or decision.get('dataset_authorized') is not True or decision.get('pii_reviewed') is not True or decision.get('semantic_leakage_reviewed') is not True or decision.get('frozen_before_test') is not True or decision.get('scored_sha256')!=sha(src):raise ValueError('Falta decisión humana explícita y alcance autorizado')
 if not isinstance(rows,list) or not rows:raise ValueError('Sin ejemplos')
 typ=q.get('type');criteria=q.get('criteria');n=2 if typ=='noul' else len(criteria) if isinstance(criteria,(dict,list)) else 0
 if typ not in ('noul','choice','score') or n<2 or (typ=='score' and n>10) or (typ=='choice' and n>255):raise ValueError('Primitiva inválida')
 expected=['false','true'] if typ=='noul' else list(criteria) if typ=='choice' else [str(i) for i in range(n)]
 ids=set();families={};states={};by={'development':[],'calibration':[],'test':[]};minimum_reviewers=10**9;agreement_count=0
 for r in rows:
  rid=r.get('id');fam=r.get('family_id');split=r.get('split');annotations=r.get('annotations');label=r.get('label');values=r.get('raw_log_scores')
  if not isinstance(rid,str) or not rid or rid in ids or not isinstance(fam,str) or not fam or split not in by:raise ValueError('ID, familia o partición inválidos')
  ids.add(rid)
  if fam in families and families[fam]!=split:raise ValueError('Familia presente en varias particiones')
  families[fam]=split
  st=json.dumps(r.get('state'),sort_keys=True,ensure_ascii=False,separators=(',',':'))
  if st in states and states[st]!=split:raise ValueError('Estado duplicado entre particiones')
  states[st]=split
  if not isinstance(annotations,list) or len(annotations)<2 or not all(isinstance(v,dict) and isinstance(v.get('reviewer'),str) and v['reviewer'].startswith('human:') and len(v['reviewer'])>6 and isinstance(v.get('label'),int) and not isinstance(v.get('label'),bool) and 0<=v['label']<n for v in annotations):raise ValueError('Faltan anotaciones humanas válidas')
  reviewers={v['reviewer'] for v in annotations};adjudicator=r.get('adjudicated_by')
  if len(reviewers)!=len(annotations) or len(reviewers)<2 or r.get('adjudicated') is not True or not isinstance(adjudicator,str) or not adjudicator.startswith('human:') or len(adjudicator)<=6:raise ValueError('Faltan revisores independientes o adjudicación')
  minimum_reviewers=min(minimum_reviewers,len(reviewers));agreement_count+=len({v['label'] for v in annotations})==1
  if isinstance(label,bool) or not isinstance(label,int) or label<0 or label>=n:raise ValueError('Etiqueta inválida')
  if r.get('candidate_keys')!=expected or not isinstance(values,list) or len(values)!=n or not all(isinstance(v,(float,int)) and not isinstance(v,bool) and math.isfinite(v) for v in values):raise ValueError('Puntajes o candidatos inválidos')
  if r.get('origin')!=('synthetic' if scope=='synthetic_reviewed' else 'real_authorized'):raise ValueError('Origen incompatible con alcance')
  by[split].append(r)
 if not by['development'] or not by['calibration'] or len(by['test'])<300:raise ValueError('Particiones o tamaño de prueba insuficientes')
 counts=[sum(r['label']==i for r in by['test']) for i in range(n)]
 if min(counts)<30 or any(not any(r['label']==i for r in by['calibration']) for i in range(n)):raise ValueError('Soporte insuficiente por clase')
 thresholds=decision.get('thresholds',{});required={'ece_upper_95_max':.10,'macro_f1_min':.70,'min_recall_min':.60,'brier_delta_max':.01}
 if not isinstance(thresholds,dict) or any(thresholds.get(k)!=v for k,v in required.items()):raise ValueError('La decisión debe aprobar explícitamente los umbrales propuestos')
 if typ=='score' and (not isinstance(thresholds.get('score_mae_max'),(int,float)) or not math.isfinite(thresholds['score_mae_max']) or thresholds['score_mae_max']<0):raise ValueError('Score requiere umbral MAE explícito')
 if a.bootstrap<1000:raise ValueError('Se requieren al menos 1000 réplicas bootstrap')
 temps=[math.exp(math.log(.05)+(math.log(20)-math.log(.05))*i/120) for i in range(121)];temperature=min(temps,key=lambda t:loss(by['calibration'],t));base=[sum(r['label']==i for r in by['calibration'])/len(by['calibration']) for i in range(n)]
 m=metrics(by['test'],temperature,n,base,typ=='noul')
 raw_metrics=metrics(by['test'],1.0,n,base,typ=='noul')
 probabilities=[dist(r['raw_log_scores'],temperature) for r in by['test']]
 predictions=[max(range(n),key=lambda j:p[j]) for p in probabilities]
 m['global_ece'],m['global_bin_counts']=ece([(p[pred],int(r['label']==pred)) for p,pred,r in zip(probabilities,predictions,by['test'])])
 m['confusion_matrix']=[[sum(r['label']==i and pred==j for r,pred in zip(by['test'],predictions)) for j in range(n)] for i in range(n)]
 groups=collections.defaultdict(list)
 for r in by['test']:groups[r['family_id']].append(r)
 group_ids=list(groups);rng=random.Random(20261228);replicas=[]
 for _ in range(a.bootstrap):
  sample=[r for _ in group_ids for r in groups[rng.choice(group_ids)]];replicas.append(metrics(sample,temperature,n,base,typ=='noul')['ece'])
 replicas.sort();upper=replicas[min(len(replicas)-1,math.ceil(.975*len(replicas))-1)]
 bins_ok=all(all(c==0 or c>=10 for c in bins) for bins in m['bin_counts'])
 mae_ok=typ!='score' or m['mae']<=thresholds['score_mae_max']
 passed=bins_ok and upper<=.10 and m['macro_f1']>=.70 and m['min_recall']>=.60 and m['brier_delta']<=.01 and mae_ok
 report={'human_reviewed':True,'thresholds_approved':True,'split_by_family':True,'frozen_before_test':decision['frozen_before_test'],'reviewers_min':minimum_reviewers,'test_cases':len(by['test']),'class_counts':counts,'ece_upper_95':upper,'macro_f1':m['macro_f1'],'min_recall':m['min_recall'],'brier_delta':m['brier_delta'],'score_mae_approved':typ!='score' or 'score_mae_max' in thresholds,'score_mae_pass':mae_ok,'scope':scope,'metrics':m,'uncalibrated_metrics':raw_metrics,'exact_interannotator_agreement':agreement_count/len(rows),'bin_support_sufficient':bins_ok,'bootstrap_replicas':a.bootstrap,'threshold_decision_sha256':sha(decision_path),'source_dataset_sha256':d.get('source_dataset_sha256'),'thresholds':thresholds,'evaluated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'passed':passed}
 if not passed:raise ValueError('La evaluación no superó los umbrales; no se generó perfil: '+json.dumps(report,ensure_ascii=False))
 out.mkdir(parents=True,exist_ok=False);dataset=out/'scored-dataset.json';shutil.copyfile(src,dataset);report_path=out/'validation.json';report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 profile={'schema_version':1,'model_sha256':MODEL,'engine_sha256':d['engine_sha256'],'llama_commit':LLAMA,'template_version':'myslm-index-v1','scope':scope,'question':q,'temperature':temperature,'validation':report,'dataset_file':dataset.name,'dataset_sha256':sha(dataset),'report_file':report_path.name,'report_sha256':sha(report_path)}
 (out/'profile.json').write_text(json.dumps(profile,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('Perfil creado:',out/'profile.json','Alcance:',scope)
if __name__=='__main__':
 try:main()
 except Exception as e:print('Calibración pendiente o fallida:',e,file=sys.stderr);sys.exit(1)
