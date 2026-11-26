import importlib, sys
from pathlib import Path
import fitz
from fastapi.testclient import TestClient

PASSWORD='SecureTestPassword!123'
SOP=b'''Bearing Press Maintenance SOP\n\nBefore maintenance, isolate electrical energy at panel LP-4, apply a personal lock and tag, and verify zero energy with an approved meter. Pneumatic pressure must be vented before opening the guard.\n\nRestart requires guard inspection, tool clearance, and supervisor authorization.'''
def setup(tmp_path,monkeypatch):
 monkeypatch.setenv('APP_DB',str(tmp_path/'knowledge.db'));monkeypatch.setenv('APP_CREDENTIAL_FILE',str(tmp_path/'creds'));monkeypatch.setenv('NXZENAI_ADMIN_PASSWORD',PASSWORD)
 sys.path.insert(0,str(Path(__file__).parents[1]));sys.modules.pop('app',None);module=importlib.import_module('app');return module,TestClient(module.app)
def login(c):assert c.post('/api/auth/login',json={'username':'admin','password':PASSWORD}).status_code==200

def test_digital_pdf_text_extraction(tmp_path,monkeypatch):
 _,c=setup(tmp_path,monkeypatch);login(c)
 pdf=fitz.open();page=pdf.new_page();page.insert_textbox(fitz.Rect(50,50,550,500),'Synthetic PDF SOP\n\nIsolate electrical power at panel PDF-7 and verify zero energy before maintenance.',fontsize=11)
 raw=pdf.tobytes();pdf.close()
 uploaded=c.post('/api/documents',data={'title':'Synthetic PDF SOP'},files={'file':('synthetic-sop.pdf',raw,'application/pdf')})
 assert uploaded.status_code==200,uploaded.text
 assert uploaded.json()['pages']==1 and uploaded.json()['chunks']>=1
 answer=c.post('/api/ask',json={'question':'Which panel is used to isolate electrical power?'}).json()
 assert answer['supported'] and 'PDF-7' in answer['answer']

def test_ingest_retrieve_cite_refuse_reindex_delete_and_persist(tmp_path,monkeypatch):
 module,c=setup(tmp_path,monkeypatch);login(c)
 uploaded=c.post('/api/documents',data={'title':'Bearing Press Maintenance SOP'},files={'file':('bearing-sop.txt',SOP,'text/plain')});assert uploaded.status_code==200;item=uploaded.json()['id'];assert uploaded.json()['chunks']>=2
 supported=c.post('/api/ask',json={'question':'How must electrical energy be isolated before maintenance?'});assert supported.status_code==200;answer=supported.json();assert answer['supported'] and answer['citations'];assert 'panel LP-4' in answer['answer']
 citation=answer['citations'][0];assert c.get(f"/api/chunks/{citation['chunk_id']}").status_code==200
 unsupported=c.post('/api/ask',json={'question':'What is the approved paint color for the warehouse roof?'}).json();assert unsupported['supported'] is False and unsupported['citations']==[]
 assert c.post(f'/api/documents/{item}/reindex').status_code==200
 original=c.get(f'/api/documents/{item}/original');assert original.content==SOP and original.headers['x-content-sha256']==uploaded.json()['sha256']
 assert TestClient(module.app).get('/api/documents').status_code==401
 assert c.get('/api/queries').status_code==200
 restarted=TestClient(importlib.reload(module).app);login(restarted);assert restarted.get(f'/api/documents/{item}').json()['status']=='indexed'
 assert c.delete(f'/api/documents/{item}').status_code==200;assert c.get(f'/api/documents/{item}').status_code==404

def test_invalid_duplicate_and_permissions(tmp_path,monkeypatch):
 module,c=setup(tmp_path,monkeypatch);login(c)
 assert c.post('/api/auth/users',json={'username':'uploader','password':'UploaderPassword!123','role':'uploader'}).status_code==200
 uploader=TestClient(module.app);assert uploader.post('/api/auth/login',json={'username':'uploader','password':'UploaderPassword!123'}).status_code==200
 bad=uploader.post('/api/documents',data={'title':'Bad'},files={'file':('bad.pdf',b'not pdf','application/pdf')});assert bad.status_code==415
 first=uploader.post('/api/documents',data={'title':'SOP'},files={'file':('sop.txt',SOP,'text/plain')});assert first.status_code==200
 duplicate=uploader.post('/api/documents',data={'title':'Copy'},files={'file':('copy.txt',SOP,'text/plain')});assert duplicate.status_code==409
 item=first.json()['id'];assert uploader.post(f'/api/documents/{item}/reindex').status_code==403;assert uploader.delete(f'/api/documents/{item}').status_code==403
