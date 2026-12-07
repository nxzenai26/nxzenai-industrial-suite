import os,sys,tempfile,pathlib,sqlite3,subprocess
from fastapi.testclient import TestClient
base=pathlib.Path(__file__).resolve().parents[1]
test_root=pathlib.Path(tempfile.mkdtemp())
os.environ['APP_DB']=str(test_root/'inventory.db')
os.environ['APP_CREDENTIAL_FILE']=str(test_root/'admin_credentials')
sys.path.insert(0,str(base))
from app import app
import app as app_module
c=TestClient(app)
pwd=(test_root/'admin_credentials').read_text().split('Password: ')[1].strip()
def login(client=c,user='admin',password=pwd):
 r=client.post('/api/auth/login',json={'username':user,'password':password});assert r.status_code==200,r.text

def test_access_and_catalog():
 assert c.get('/api/overview').status_code==401
 login()
 assert c.post('/api/demo/seed').status_code==200
 assert c.post('/api/demo/seed').status_code==409
 data=c.get('/api/overview').json()
 assert data['metrics']['sku_count']==7
 assert data['metrics']['inventory_value']>0
 assert data['metrics']['critical']>=1
 assert all(x['forecast']['ready'] for x in data['items'])
 assert c.get('/api/materials/999').status_code==404

def test_stock_reconciliation_and_scenarios():
 items=c.get('/api/overview').json()['items'];item=items[0];id=item['id'];balance=item['on_hand']
 r=c.post('/api/movements',json={'sku_id':id,'kind':'receipt','qty':12,'reference':'GRN-A1'});assert r.status_code==200,r.text
 assert c.get(f'/api/materials/{id}').json()['on_hand']==balance+12
 assert c.post('/api/movements',json={'sku_id':id,'kind':'receipt','qty':12,'reference':'GRN-A1'}).status_code==409
 assert c.post('/api/movements',json={'sku_id':id,'kind':'consumption','qty':1,'reference':'  grn-a1  '}).status_code==409
 assert c.post('/api/movements',json={'sku_id':id,'kind':'consumption','qty':1e6,'reference':'BIG'}).status_code==409
 assert c.post('/api/movements',json={'sku_id':id,'kind':'receipt','qty':0,'reference':'ZERO'}).status_code==422
 a=c.get(f'/api/materials/{id}/scenario?demand_multiplier=1&supplier_delay=0').json()
 b=c.get(f'/api/materials/{id}/scenario?demand_multiplier=1.5&supplier_delay=7').json()
 assert b['reorder_point']>a['reorder_point']
 assert c.get(f'/api/materials/{id}/scenario?demand_multiplier=100').status_code==422

def test_requisitions_separation_and_audit():
 id=c.get('/api/overview').json()['items'][0]['id']
 r=c.post('/api/requisitions',json={'sku_id':id,'qty':50,'reason':'Synthetic scenario stockout'});assert r.status_code==200,r.text
 order=r.json()['id']
 assert c.post(f'/api/requisitions/{order}/decision',json={'decision':'approved','note':'Checked'}).status_code==403
 assert c.post('/api/auth/users',json={'username':'reviewer1','password':'StrongDemoPassword!2026','role':'reviewer'}).status_code==200
 reviewer=TestClient(app);login(reviewer,'reviewer1','StrongDemoPassword!2026')
 assert reviewer.post(f'/api/requisitions/{order}/decision',json={'decision':'approved','note':'Material request reviewed'}).status_code==200
 detail=c.get(f'/api/materials/{id}').json()
 assert detail['on_order']==0 and detail['approved_requisition_qty']==50
 assert detail['replenishment']['confirmed_on_order']==0 and detail['replenishment']['approved_requisition_qty_excluded']==50
 assert reviewer.post(f'/api/requisitions/{order}/decision',json={'decision':'rejected','note':'Again'}).status_code==409
 assert 'BRG' in c.get('/api/requisitions/export.csv').text or c.get('/api/requisitions/export.csv').status_code==200
 assert c.get('/api/audit').json()
 assert reviewer.post('/api/auth/users',json={'username':'xuser','password':'StrongDemoPassword!2026','role':'operator'}).status_code==403


def test_demand_upload_real_input_and_role_protection():
 login()
 if c.get('/api/overview').json()['metrics']['sku_count']==0:
  assert c.post('/api/demo/seed').status_code==200
 material=c.get('/api/overview').json()['items'][0]
 sku=material['sku'];mid=material['id']
 content='sku,day,qty\n'+''.join(f'{sku},2026-08-{day:02d},{day*2}\n' for day in range(1,19))
 response=c.post('/api/demand/import',files={'file':('demand.csv',content,'text/csv')})
 assert response.status_code==200,response.text
 assert response.json()['imported']==18
 assert 'sku,day,qty' in c.get('/api/demand/export.csv').text
 detail=c.get(f'/api/materials/{mid}').json()
 assert detail['forecast']['ready']
 previous=c.get('/api/demand/export.csv').text
 bad='sku,day,qty\n'+f'{sku},2026-09-01,10\n{sku},2026-09-01,12\n'
 assert c.post('/api/demand/import',files={'file':('bad.csv',bad,'text/csv')}).status_code==422
 assert c.get('/api/demand/export.csv').text==previous
 reviewer=TestClient(app);login(reviewer,'reviewer1','StrongDemoPassword!2026')
 assert reviewer.post('/api/movements',json={'sku_id':mid,'kind':'receipt','qty':1,'reference':'UNAUTHORIZED-1'}).status_code==403
 assert reviewer.post('/api/demand/import',files={'file':('demand.csv',content,'text/csv')}).status_code==403
 material_payload={'sku':'NOAUTH','name':'Unauthorized material','category':'Test','unit':'pcs','unit_cost':1,'supplier':'Supplier','lead_days':1,'safety_stock':0,'min_order':1,'location':'Test area'}
 assert reviewer.post('/api/materials',json=material_payload).status_code==403

def test_requisition_role_state_and_persistence():
 login()
 item=c.get('/api/overview').json()['items'][0];before=item['on_hand']
 order=c.post('/api/requisitions',json={'sku_id':item['id'],'qty':17,'reason':'Role and persistence validation'});assert order.status_code==200
 assert c.post('/api/auth/users',json={'username':'operator1','password':'StrongOperatorPassword2026!','role':'operator'}).status_code==200
 operator=TestClient(app);login(operator,'operator1','StrongOperatorPassword2026!')
 assert operator.post(f"/api/requisitions/{order.json()['id']}/decision",json={'decision':'approved','note':'Unauthorized decision'}).status_code==403
 reviewer=TestClient(app);login(reviewer,'reviewer1','StrongDemoPassword!2026')
 assert reviewer.post(f"/api/requisitions/{order.json()['id']}/decision",json={'decision':'approved','note':'Authorized reviewer decision'}).status_code==200
 after=c.get(f"/api/materials/{item['id']}").json()
 assert after['on_hand']==before and after['on_order']==0 and after['approved_requisition_qty']>=17
 with sqlite3.connect(os.environ['APP_DB']) as db:
  assert db.execute('SELECT COUNT(*) FROM requisitions WHERE status="approved"').fetchone()[0]>=2
 restarted=TestClient(app);login(restarted)
 persisted=restarted.get(f"/api/materials/{item['id']}").json()
 assert persisted['on_hand']==before and persisted['on_order']==0
 script="""import os,sys
from fastapi.testclient import TestClient
sys.path.insert(0,os.environ['RESTART_APP_BASE'])
from app import app
password=open(os.environ['APP_CREDENTIAL_FILE']).read().split('Password: ')[1].strip()
client=TestClient(app)
assert client.post('/api/auth/login',json={'username':'admin','password':password}).status_code==200
detail=client.get('/api/materials/%s').json()
assert detail['on_hand']==%r and detail['on_order']==0
"""%(item['id'],before)
 env={**os.environ,'RESTART_APP_BASE':str(base)}
 subprocess.run([sys.executable,'-c',script],cwd=base,env=env,check=True,capture_output=True,text=True)

def test_append_only_reversal_authorization_and_balance():
 login();item=c.get('/api/overview').json()['items'][0];before=item['on_hand']
 receipt=c.post('/api/movements',json={'sku_id':item['id'],'kind':'receipt','qty':9,'reference':'REVERSAL-TEST-SOURCE'});assert receipt.status_code==200
 movement_id=receipt.json()['id'];assert c.get(f"/api/materials/{item['id']}").json()['on_hand']==before+9
 reversal=c.post(f'/api/movements/{movement_id}/reverse',json={'reason':'Correction of isolated test receipt'});assert reversal.status_code==200,reversal.text
 assert reversal.json()['balance']==before
 assert c.post(f'/api/movements/{movement_id}/reverse',json={'reason':'Duplicate reversal attempt'}).status_code==409
 reviewer=TestClient(app);login(reviewer,'reviewer1','StrongDemoPassword!2026')
 assert reviewer.post(f'/api/movements/{movement_id}/reverse',json={'reason':'Unauthorized reversal'}).status_code==403
 detail=c.get(f"/api/materials/{item['id']}").json();rows=[x for x in detail['movements'] if x['id'] in (movement_id,reversal.json()['id'])]
 assert len(rows)==2 and sum(x['qty'] for x in rows)==0

def test_docflow_supplier_governance_exception_and_idempotency(monkeypatch):
 login();item=c.get('/api/overview').json()['items'][0];before=item['on_hand']
 receipt={'contract_version':'v1','source_system':'docflow','source_type':'approved_goods_receipt','source_id':'docflow:grn:supplier-test','source_record_id':9001,'source_fingerprint':'a'*64,'number':'GRN-SUPPLIER-TEST','vendor':'Ungoverned Supplier','po_ref':'PO-TEST','status':'approved','lines':[{'sku':item['sku'],'quantity':11,'unit_price':0}],'approved_at':'2026-01-01T00:00:00+00:00'}
 monkeypatch.setattr(app_module,'source_get',lambda *args,**kwargs:receipt)
 rejected=c.post('/api/integrations/docflow/import',json={'document_id':9001});assert rejected.status_code==422 and 'not governed' in rejected.text
 assert c.get(f"/api/materials/{item['id']}").json()['on_hand']==before
 history=c.get('/api/integrations/history').json();assert history[0]['status']=='failed' and history[0]['error']
 reviewer=TestClient(app);login(reviewer,'reviewer1','StrongDemoPassword!2026')
 exception=reviewer.post('/api/integrations/docflow/supplier-exceptions',json={'document_id':9001,'sku_id':item['id'],'reason':'Approved one-time alternate shipment'});assert exception.status_code==200,exception.text
 imported=c.post('/api/integrations/docflow/import',json={'document_id':9001});assert imported.status_code==200,imported.text
 replay=c.post('/api/integrations/docflow/import',json={'document_id':9001});assert replay.status_code==200 and replay.json()['idempotent_replay'] is True
 assert c.get(f"/api/materials/{item['id']}").json()['on_hand']==before+11
 with sqlite3.connect(os.environ['APP_DB']) as db:assert db.execute('SELECT COUNT(*) FROM movements WHERE id=?',(imported.json()['movement_ids'][0],)).fetchone()[0]==1

def test_overlapping_requisition_returns_visible_warning_without_merging():
 login();material={'sku':'OVERLAP-TEST','name':'Overlap Test Material','category':'Test','unit':'pcs','unit_cost':1,'supplier':'Test Supplier','lead_days':1,'safety_stock':0,'min_order':1,'location':'Test area'};sku=c.post('/api/materials',json=material).json()['id'];payload={'sku_id':sku,'qty':10,'reason':'Synthetic replenishment requirement'}
 first=c.post('/api/requisitions',json=payload);assert first.status_code==200
 second=c.post('/api/requisitions',json=payload);assert second.status_code==200 and first.json()['id'] in second.json()['overlap_warning']['overlapping_requisition_ids']
 assert second.json()['id']!=first.json()['id']

def test_governed_master_confirmed_po_and_forecast_report():
 login();master={'lines':[{'sku':'PILOT-PO-1','name':'Pilot bearing','category':'Components','unit':'pcs','unit_cost':25,'supplier':'Governed Supplier','lead_days':7,'safety_stock':5,'min_order':10,'location':'A-1','alternate_suppliers':['Approved Alternate']}]}
 imported=c.post('/api/materials/master/import',json=master);assert imported.status_code==200,imported.text;assert imported.json()['created']==1
 po={'lines':[{'source_system':'pilot-erp','po_number':'PO-PILOT-1','sku':'PILOT-PO-1','supplier':'Governed Supplier','ordered_qty':40,'status':'confirmed','source_fingerprint':'abcdef0123456789abcdef0123456789'}]}
 first=c.post('/api/purchase-orders/confirmed/import',json=po);assert first.status_code==200,first.text;assert first.json()['created']==1
 replay=c.post('/api/purchase-orders/confirmed/import',json=po);assert replay.status_code==200 and replay.json()['idempotent_replays']==1
 material=next(x for x in c.get('/api/overview').json()['items'] if x['sku']=='PILOT-PO-1');assert material['on_order']==40 and material['replenishment']['confirmed_on_order']==40
 assert c.post('/api/purchase-orders/confirmed/import',json={'lines':[dict(po['lines'][0],ordered_qty=41)]}).status_code==409
 bad={'lines':[dict(po['lines'][0],po_number='PO-PILOT-2',supplier='Unknown Supplier',source_fingerprint='bbbbbb0123456789abcdef0123456789')]};assert c.post('/api/purchase-orders/confirmed/import',json=bad).status_code==422
 report=c.get('/api/forecast/evaluation.csv');assert report.status_code==200 and 'naive_baseline_mae' in report.text and 'customer_validation' in report.text
