#!/usr/bin/env python3
"""Genera ejemplos sin etiquetar; no simula revisiones humanas."""
import argparse,json,pathlib,sys
TASKS={
 'noul':({'type':'noul','instructions':'¿La persona solicita ayuda urgente?'},['Necesito ayuda ahora mismo.','La consulta puede esperar hasta la próxima semana.']),
 'choice':({'type':'choice','instructions':'¿Qué equipo debe atenderlo?','criteria':{'facturacion':'Pagos y cobros','soporte':'Fallos técnicos'}},['El pago de la factura fue rechazado.','La aplicación muestra un error al abrirse.']),
 'score':({'type':'score','instructions':'¿Cuál es el impacto descrito?','criteria':['Sin bloqueo','Bloqueo parcial','Bloqueo total']},['El icono está desalineado, todo funciona.','Una función falla pero hay una alternativa.','Nadie puede iniciar sesión y no hay alternativa.'])}
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--families',type=int,default=40);p.add_argument('--variants',type=int,default=3);a=p.parse_args()
 if not 4<=a.families<=1000 or not 1<=a.variants<=3:raise ValueError('Cantidad fuera de límites')
 root=pathlib.Path(a.output)
 if root.exists():raise ValueError('La carpeta de salida ya existe')
 root.mkdir(parents=True)
 for typ,(question,states) in TASKS.items():
  records=[]
  for family in range(a.families):
   split=('test' if family%4==0 else 'calibration' if family%4==1 else 'development')
   products=['cuenta','factura','reserva','entrega','portal','suscripcion','saldo','pedido','servicio','registro'];channels=['correo','web','telefono','chat','sucursal','aplicacion','formulario','kiosco','mensajeria','buzon'];devices=['portatil','movil','tableta','escritorio','terminal','navegador','app','ventanilla','sistema','equipo']
   context=' Contexto: producto '+products[family%10]+', canal '+channels[(family//10)%10]+', medio '+devices[(family//100)%10]+'.'
   base=states[(family//4)%len(states)]+context
   for variant in range(a.variants):
    state=[base,'Mensaje de cliente: '+base,'Solicitud recibida. '+base][variant%3]
    records.append({'id':f'{typ}-{family:05d}-{variant:02d}','family_id':f'{typ}-family-{family:05d}','split':split,'state':state,'label':None,'origin':'synthetic','generator':'myslm-template-v1','annotations':[],'adjudicated':False,'adjudicated_by':None})
  data={'schema_version':1,'scope':'synthetic_reviewed','question':question,'examples':records,'notice':'SEMILLAS SIN ETIQUETAR: requieren diversidad, revisión de fugas, anotación independiente y adjudicación; no representan tráfico real'}
  (root/(typ+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print('Ejemplos sin etiquetar creados en',root)
if __name__=='__main__':
 try:main()
 except Exception as e:print('Generación fallida:',e,file=sys.stderr);sys.exit(1)
