import importlib, os, struct, sys, zlib
from pathlib import Path
from fastapi.testclient import TestClient

def png(rgb):
 width=height=16;raw=b''.join(b'\x00'+bytes(rgb)*width for _ in range(height))
 def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')

def setup(tmp_path,monkeypatch):
 monkeypatch.setenv('APP_DB',str(tmp_path/'qv.db'));monkeypatch.setenv('APP_CREDENTIAL_FILE',str(tmp_path/'creds'));monkeypatch.setenv('NXZENAI_ADMIN_PASSWORD','SecureTestPassword!123')
 sys.path.insert(0,str(Path(__file__).parents[1]));sys.modules.pop('app',None);module=importlib.import_module('app');return module,TestClient(module.app)
def login(client,user='admin',password='SecureTestPassword!123'):
 assert client.post('/api/auth/login',json={'username':user,'password':password}).status_code==200

def test_reference_analysis_review_export_and_persistence(tmp_path,monkeypatch):
 module,c=setup(tmp_path,monkeypatch);login(c)
 assert c.post('/api/auth/users',json={'username':'reviewer','password':'ReviewerPassword!123','role':'reviewer'}).status_code==200
 base=c.post('/api/inspections',data={'product':'Bearing','batch':'REF-1','line':'Line A'},files={'image':('reference.png',png((100,100,100)),'image/png')});assert base.status_code==200;base=base.json();assert base['result']=='reference_baseline'
 sample=c.post('/api/inspections',data={'product':'Bearing','batch':'B-1','line':'Line A','reference_id':base['id']},files={'image':('sample.png',png((105,105,105)),'image/png')});assert sample.status_code==200;sample=sample.json();assert sample['result']=='within_reference' and sample['model_version']=='reference-pixel-comparison/1.0'
 assert c.post(f"/api/inspections/{sample['id']}/review",json={'decision':'accepted','note':'maker attempt'}).status_code==403
 reviewer=TestClient(module.app);login(reviewer,'reviewer','ReviewerPassword!123');approved=reviewer.post(f"/api/inspections/{sample['id']}/review",json={'decision':'accepted','note':'Independent visual confirmation'});assert approved.status_code==200
 assert reviewer.get('/api/export.csv').status_code==200
 assert TestClient(module.app).get('/api/inspections').status_code==401
 assert c.get(f"/api/inspections/{sample['id']}").json()['inspection']['status']=='accepted'
 restarted=TestClient(importlib.reload(module).app);login(restarted);assert restarted.get(f"/api/inspections/{sample['id']}").json()['inspection']['status']=='accepted'

def test_invalid_duplicate_and_mismatch_inputs(tmp_path,monkeypatch):
 _,c=setup(tmp_path,monkeypatch);login(c)
 assert c.post('/api/inspections',data={'product':'X','batch':'B','line':'L'},files={'image':('x.png',b'not image','image/png')}).status_code==415
 body=png((20,30,40));first=c.post('/api/inspections',data={'product':'X','batch':'B','line':'L'},files={'image':('x.png',body,'image/png')});assert first.status_code==200
 duplicate=c.post('/api/inspections',data={'product':'X','batch':'B2','line':'L'},files={'image':('x.png',body,'image/png')});assert duplicate.status_code==409
 wrong=c.post('/api/inspections',data={'product':'Other','batch':'B2','line':'L','reference_id':first.json()['id']},files={'image':('y.png',png((80,90,100)),'image/png')});assert wrong.status_code==422
