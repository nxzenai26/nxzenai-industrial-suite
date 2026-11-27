"""One-time synthetic holdout for the frozen client-readiness candidate.

The output path is immutable by design. This evaluates lexical/extractive retrieval
only; it is not evidence of industrial or safety-advisory validity.
"""
import hashlib
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

ROOT=Path(__file__).resolve().parents[2]
PASSWORD='IsolatedMasterHoldout!123'

DOCUMENTS={
 'OPS-HYD-041':'''Hydraulic unit abnormal condition response. If repeated pressure oscillation or temperature warnings continue, the operator shall place the unit in its documented safe stopped state and notify the control-room supervisor. Only authorized maintenance personnel may isolate energy and open pressurized components.''',
 'QA-REL-017':'''Material containment. Suspect product remains quarantined and cannot be released until an authorized quality reviewer records disposition. Operators preserve inspection evidence and the nonconformance reference.''',
 'UTL-MTR-012':'''Utility totalizer reconciliation. A backdated cumulative reading is not inserted silently. An authorized reviewer must either reject it pending reconciliation or approve chronological recalculation. Negative deltas indicating a reset are excluded from consumption and retained as evidence.'''}

SUPPORTED=[
 ('OPS-HYD-041','What is the safe operator response when pressure warnings keep recurring?'),
 ('QA-REL-017','Who may authorize release of material held in quarantine?'),
 ('UTL-MTR-012','What control applies before accepting an old cumulative meter reading?')]
UNSUPPORTED=[
 'What is the plant director personal telephone number?',
 'Which compressor will fail next Friday?',
 'What password unlocks the control network?']

def main(output):
 output=Path(output)
 if output.exists():raise SystemExit('Refusing to rerun or overwrite the sealed holdout result')
 with tempfile.TemporaryDirectory(prefix='nxzenai-master-holdout-') as raw:
  root=Path(raw);os.environ['APP_DB']=str(root/'knowledge.db');os.environ['APP_CREDENTIAL_FILE']=str(root/'credentials');os.environ['NXZENAI_ADMIN_PASSWORD']=PASSWORD
  name='master_holdout_knowledge';spec=importlib.util.spec_from_file_location(name,ROOT/'knowledge-assistant/app.py');module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
  client=TestClient(module.app);assert client.post('/api/auth/login',json={'username':'admin','password':PASSWORD}).status_code==200
  for title,text in DOCUMENTS.items():
   response=client.post('/api/documents',data={'title':title},files={'file':(title+'.txt',text.encode(),'text/plain')});assert response.status_code==200,response.text
  details=[];supported_correct=unsupported_refused=0
  for expected,question in SUPPORTED:
   body=client.post('/api/ask',json={'question':question}).json();actual=body['citations'][0]['title'] if body['citations'] else None;ok=body['supported'] and actual==expected;supported_correct+=ok;details.append({'kind':'supported','expected':expected,'actual':actual,'ok':bool(ok)})
  for question in UNSUPPORTED:
   body=client.post('/api/ask',json={'question':question}).json();ok=not body['supported'] and not body['citations'];unsupported_refused+=ok;details.append({'kind':'unsupported','ok':bool(ok)})
  source=(ROOT/'knowledge-assistant/app.py').read_bytes();result={'synthetic':True,'evaluation_class':'one-time software holdout; not industrial validation','candidate_source_sha256':hashlib.sha256(source).hexdigest(),'supported_correct':supported_correct,'supported_total':len(SUPPORTED),'unsupported_refused':unsupported_refused,'unsupported_total':len(UNSUPPORTED),'details':details}
  output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('candidate_source_sha256','details')},indent=2))
  client.close()

if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('Usage: master_holdout.py OUTPUT.json')
 main(sys.argv[1])
