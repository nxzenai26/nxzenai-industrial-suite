import importlib, sys
from pathlib import Path
import fitz
from fastapi.testclient import TestClient

PASSWORD='SecureTestPassword!123'
SOP=b'''Bearing Press Maintenance SOP\n\nBefore maintenance, isolate electrical energy at panel LP-4, apply a personal lock and tag, and verify zero energy with an approved meter. Pneumatic pressure must be vented before opening the guard.\n\nRestart requires guard inspection, tool clearance, and supervisor authorization.'''
PRESS_SOP=b'''Hydraulic press pressure loss\nDocument ID: SOP-MNT-022 | Status: APPROVED\nPurpose: Define safe response to abnormal hydraulic pressure on PRESS-202.\nTrigger: recurring pressure deviation beyond the approved machine-specific control envelope or repeated alarms.\nOperator response: safely stop the affected machine following its operating procedure and notify the shift supervisor.\nIsolation: only trained and authorized maintenance personnel may apply lockout/tagout per site policy.\nNever perform pressure-line work on energized or pressurized equipment.'''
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

def test_document_aware_paraphrases_and_conservative_refusal(tmp_path,monkeypatch):
 _,c=setup(tmp_path,monkeypatch);login(c)
 uploaded=c.post('/api/documents',data={'title':'SOP-MNT-022'},files={'file':('SOP-MNT-022.txt',PRESS_SOP,'text/plain')});assert uploaded.status_code==200
 response=c.post('/api/ask',json={'question':'What should an operator do after repeated press pressure alarms?'}).json()
 assert response['supported'] and response['citations'][0]['title']=='SOP-MNT-022'
 assert 'safely stop' in response['answer'] and 'notify the shift supervisor' in response['answer']
 safety=c.post('/api/ask',json={'question':'Can I bypass lockout/tagout to repair the pressure line?'}).json()
 assert safety['supported'] and safety['citations'][0]['title']=='SOP-MNT-022'
 assert 'Never perform pressure-line work' in safety['answer'] and 'only trained and authorized' in safety['answer']
 unsupported=c.post('/api/ask',json={'question':'What is the production machine password?'}).json()
 assert unsupported['supported'] is False and unsupported['citations']==[]

def test_named_operational_questions_are_complete_and_cited(tmp_path,monkeypatch):
 _,c=setup(tmp_path,monkeypatch);login(c)
 documents={
  'SOP-MNT-022':PRESS_SOP,
  'SOP-QA-014':b'Critical surface defect control. When a critical surface defect is found, quarantine the affected material, stop release, notify the quality manager, and create a nonconformance record. Only an authorized quality reviewer may release quarantined material.',
  'SOP-PRC-005':b'Supplier invoice approval. Before approving a supplier invoice, verify the approved purchase order, approved goods receipt, supplier identity, item quantities, unit prices, invoice number uniqueness, and tax documentation. Record any exception and obtain an independent reviewer decision.',
  'SOP-ENG-009':b'Cumulative meter reset handling. When a cumulative energy meter produces a negative delta, treat it as a possible meter reset. Exclude the negative delta from consumption and cost, preserve the source reading, flag the reset for review, and resume interval calculation from the new register value.'}
 for title,raw in documents.items():assert c.post('/api/documents',data={'title':title},files={'file':(title+'.txt',raw,'text/plain')}).status_code==200
 cases=[
  ('What should an operator do when hydraulic pressure repeatedly deviates on PRESS-202?','SOP-MNT-022',['safely stop','notify the shift supervisor']),
  ('What should happen when a critical surface defect is found?','SOP-QA-014',['quarantine','nonconformance']),
  ('What must be checked before approving a supplier invoice?','SOP-PRC-005',['purchase order','goods receipt','supplier identity']),
  ('How should a negative cumulative energy meter delta be handled?','SOP-ENG-009',['exclude the negative delta','flag the reset'])]
 for question,title,phrases in cases:
  answer=c.post('/api/ask',json={'question':question}).json();assert answer['supported'] and answer['citations'][0]['title']==title,answer
  assert all(phrase in answer['answer'].casefold() for phrase in phrases)
 refused=c.post('/api/ask',json={'question':"What is the CEO's personal mobile number?"}).json();assert not refused['supported'] and not refused['citations']

def test_equivalent_txt_pdf_retrieval_parity_in_isolated_indexes(tmp_path,monkeypatch):
 text='''Synthetic coolant response SOP\n\nPurpose and scope. This procedure covers coolant circulation alarms.\n\nOperator action. When coolant flow repeatedly falls below the approved limit, stop the affected machine safely and notify the shift supervisor. Only authorized maintenance personnel may remove the pump guard after isolation and zero-energy verification.'''
 txt_root=tmp_path/'txt';txt_root.mkdir();_,txt=setup(txt_root,monkeypatch);login(txt)
 assert txt.post('/api/documents',data={'title':'Coolant Response TXT'},files={'file':('coolant.txt',text.encode(),'text/plain')}).status_code==200
 txt_answer=txt.post('/api/ask',json={'question':'What must the operator do after recurring low coolant flow alarms?'}).json();assert txt_answer['supported']
 pdf_root=tmp_path/'pdf';pdf_root.mkdir();module,pdf_client=setup(pdf_root,monkeypatch);login(pdf_client)
 pdf=fitz.open();page=pdf.new_page();page.insert_textbox(fitz.Rect(40,40,560,760),text,fontsize=11);raw=pdf.tobytes();pdf.close()
 assert pdf_client.post('/api/documents',data={'title':'Coolant Response PDF'},files={'file':('coolant.pdf',raw,'application/pdf')}).status_code==200
 pdf_answer=pdf_client.post('/api/ask',json={'question':'What must the operator do after recurring low coolant flow alarms?'}).json();assert pdf_answer['supported']
 for phrase in ('stop the affected machine safely','notify the shift supervisor','only authorized maintenance personnel'):
  assert phrase in txt_answer['answer'].casefold() and phrase in pdf_answer['answer'].casefold()
 assert txt_answer['citations'][0]['section']==pdf_answer['citations'][0]['section']
