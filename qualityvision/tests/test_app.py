import importlib, os, struct, sys, zlib
from pathlib import Path
from fastapi.testclient import TestClient

def png(rgb):
 width=height=16;raw=b''.join(b'\x00'+bytes(rgb)*width for _ in range(height))
 def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
def localized_png(rgb,defect):
 width=height=16;rows=[]
 for y in range(height):
  row=[]
  for x in range(width):row.extend(defect if 6<=x<10 and 6<=y<10 else rgb)
  rows.append(b'\x00'+bytes(row))
 def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows)))+chunk(b'IEND',b'')

def setup(tmp_path,monkeypatch):
 monkeypatch.setenv('APP_DB',str(tmp_path/'qv.db'));monkeypatch.setenv('APP_CREDENTIAL_FILE',str(tmp_path/'creds'));monkeypatch.setenv('NXZENAI_ADMIN_PASSWORD','SecureTestPassword!123');monkeypatch.setenv('NXZENAI_INTEGRATION_KEY','quality-test-integration-key-123456789')
 sys.path.insert(0,str(Path(__file__).parents[1]));sys.modules.pop('app',None);module=importlib.import_module('app');return module,TestClient(module.app)
def login(client,user='admin',password='SecureTestPassword!123'):
 assert client.post('/api/auth/login',json={'username':user,'password':password}).status_code==200

def test_reference_analysis_review_export_and_persistence(tmp_path,monkeypatch):
 module,c=setup(tmp_path,monkeypatch);login(c)
 assert c.post('/api/auth/users',json={'username':'reviewer','password':'ReviewerPassword!123','role':'reviewer'}).status_code==200
 base=c.post('/api/inspections',data={'product':'Bearing','batch':'REF-1','line':'Line A'},files={'image':('reference.png',png((100,100,100)),'image/png')});assert base.status_code==200;base=base.json();assert base['result']=='reference_baseline'
 sample=c.post('/api/inspections',data={'product':'Bearing','batch':'B-1','line':'Line A','reference_id':base['id']},files={'image':('sample.png',png((105,105,105)),'image/png')});assert sample.status_code==200;sample=sample.json();assert sample['result']=='within_reference' and sample['model_version']=='registered-local-difference/2.0'
 assert c.post(f"/api/inspections/{sample['id']}/review",json={'decision':'accepted','note':'maker attempt'}).status_code==403
 reviewer=TestClient(module.app);login(reviewer,'reviewer','ReviewerPassword!123');approved=reviewer.post(f"/api/inspections/{sample['id']}/review",json={'decision':'accepted','note':'Independent visual confirmation'});assert approved.status_code==200
 assert reviewer.get('/api/export.csv').status_code==200
 assert TestClient(module.app).get('/api/inspections').status_code==401
 assert c.get(f"/api/inspections/{sample['id']}").json()['inspection']['status']=='accepted'
 contract=c.get('/api/integration/v1/inspections',headers={'X-NxZenAI-Integration-Key':'quality-test-integration-key-123456789'});assert contract.status_code==200 and contract.json()['inspections'][0]['status']=='accepted'
 assert c.get('/api/integration/v1/inspections').status_code==401
 restarted=TestClient(importlib.reload(module).app);login(restarted);assert restarted.get(f"/api/inspections/{sample['id']}").json()['inspection']['status']=='accepted'

def test_invalid_duplicate_and_mismatch_inputs(tmp_path,monkeypatch):
 _,c=setup(tmp_path,monkeypatch);login(c)
 assert c.post('/api/inspections',data={'product':'X','batch':'B','line':'L'},files={'image':('x.png',b'not image','image/png')}).status_code==415
 body=png((20,30,40));first=c.post('/api/inspections',data={'product':'X','batch':'B','line':'L'},files={'image':('x.png',body,'image/png')});assert first.status_code==200
 duplicate=c.post('/api/inspections',data={'product':'X','batch':'B2','line':'L'},files={'image':('x.png',body,'image/png')});assert duplicate.status_code==409
 wrong=c.post('/api/inspections',data={'product':'Other','batch':'B2','line':'L','reference_id':first.json()['id']},files={'image':('y.png',png((80,90,100)),'image/png')});assert wrong.status_code==422

def test_localized_difference_evidence_requires_human_review(tmp_path,monkeypatch):
 _,c=setup(tmp_path,monkeypatch);login(c)
 base=c.post('/api/inspections',data={'product':'Bracket','batch':'REF','line':'L'},files={'image':('reference.png',png((100,100,100)),'image/png')}).json()
 result=c.post('/api/inspections',data={'product':'Bracket','batch':'CANDIDATE','line':'L','reference_id':base['id']},files={'image':('candidate.png',localized_png((100,100,100),(15,15,15)),'image/png')})
 assert result.status_code==200;body=result.json();assert body['result']=='needs_investigation';assert body['confidence'] is None
 assert body['evidence']['changed_area_pct']>=.1 and body['evidence']['human_review_required'] is True and body['evidence']['bounding_box']
 mask=c.get(f"/api/inspections/{body['id']}/evidence.pgm");assert mask.status_code==200 and mask.content.startswith(b'P5\n16 16\n255\n')

def test_capture_profile_rejects_bad_quality_and_controls_thresholds(tmp_path,monkeypatch):
 _,c=setup(tmp_path,monkeypatch);login(c)
 profile=c.post('/api/capture-profiles',json={'name':'Controlled cell','min_brightness':90,'max_brightness':110,'min_contrast':0,'pixel_threshold':20,'area_threshold_pct':0.2,'max_shift':4,'version':'pilot-1'});assert profile.status_code==200,profile.text;pid=profile.json()['id']
 accepted=c.post('/api/inspections',data={'product':'Bearing','batch':'REF','line':'Cell 1','capture_profile_id':pid},files={'image':('reference.png',png((100,100,100)),'image/png')});assert accepted.status_code==200,accepted.text
 rejected=c.post('/api/inspections',data={'product':'Bearing','batch':'DARK','line':'Cell 1','capture_profile_id':pid},files={'image':('dark.png',png((20,20,20)),'image/png')});assert rejected.status_code==422 and 'outside capture profile' in rejected.text
 assert accepted.json()['evidence']['capture_profile_id']==pid and accepted.json()['evidence']['capture_quality']['brightness']==100
