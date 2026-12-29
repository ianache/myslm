#!/usr/bin/env python3
"""Prueba estructural con fixture sintético; no certifica inferencia calibrada."""
import hashlib, json, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'.tools/typesafe-sdk'))
import typesafe_sdk
fixture=root/'reports/api-sdk-fixture.json'
assert typesafe_sdk.__version__=='0.7.6', 'Se requiere la versión fijada 0.7.6'
response=typesafe_sdk.SystemOneResponse.model_validate_json(fixture.read_bytes())
assert set(response.nouls)=={'a'} and set(response.choices)=={'b'} and set(response.scores)=={'c'}
assert abs(sum(response.choices['b'].probabilities.values())-1)<1e-9
assert abs(sum(response.scores['c'].probabilities.values())-1)<1e-9
unit=json.loads((root/'reports/api-unit.json').read_text(encoding='utf8'))
assert unit.get('status')=='passed' and 'fixture='+fixture.read_text(encoding='utf8').strip() in unit.get('cpp_output','')
report={'engine_sha256':unit['engine_sha256'],'fixture_sha256':hashlib.sha256(fixture.read_bytes()).hexdigest(),'status':'passed','sdk_version':typesafe_sdk.__version__,'fixture':'api-sdk-fixture.json','scope':'synthetic_structural_fixture_only','note':'No prueba HTTP ni calibración real.'}
(root/'reports/api-sdk.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(report,ensure_ascii=False))
