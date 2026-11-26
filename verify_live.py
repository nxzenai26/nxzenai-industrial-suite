"""Clean-room localhost Checkpoint 2 acceptance using disposable databases."""
import hashlib, json, os, secrets, shutil, sqlite3, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import httpx

ROOT=Path(__file__).resolve().parent
PORTS={'docflow':8211,'industrial-copilot':8212,'inventoryiq':8213}

def stop(procs):
 for p in procs:p.terminate()
 for p in procs:
  try:p.wait(timeout=5)
  except subprocess.TimeoutExpired:p.kill()

def start(dest,key):
 env={**os.environ,'NXZENAI_SUITE_ROOT':str(dest),'NXZENAI_INTEGRATION_KEY':key,'NXZENAI_DOCFLOW_URL':f'http://127.0.0.1:{PORTS["docflow"]}','NXZENAI_COPILOT_URL':f'http://127.0.0.1:{PORTS["industrial-copilot"]}'}
 procs=[];clients={}
 try:
  for name,port in PORTS.items():
   procs.append(subprocess.Popen([sys.executable,'-m','uvicorn','app:app','--host','127.0.0.1','--port',str(port)],cwd=dest/name,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=env))
  for name,port in PORTS.items():
   client=httpx.Client(base_url=f'http://127.0.0.1:{port}',timeout=10)
   for _ in range(100):
    try:
     if client.get('/api/health').status_code==200:break
    except httpx.RequestError:pass
    time.sleep(.2)
   else:raise AssertionError(f'{name} did not start')
   password=(dest/name/'.local_admin_credentials').read_text().split('Password: ',1)[1].strip()
   response=client.post('/api/auth/login',json={'username':'admin','password':password});assert response.status_code==200,(name,response.text)
   clients[name]=client
  return procs,clients
 except Exception:
  for client in clients.values():client.close()
  stop(procs);raise

def on_hand(overview,sku):return next(x['on_hand'] for x in overview['items'] if x['sku']==sku)

def main():
 with tempfile.TemporaryDirectory(prefix='nxzenai-live-') as temp:
  dest=Path(temp)/'suite'
  shutil.copytree(ROOT,dest,ignore=shutil.ignore_patterns('*.db','*.sqlite*','.venv','.local_admin_credentials','.pytest_cache','__pycache__','.logs','*.pyc','node_modules','acceptance-evidence','.auth_recovery_backups'))
  key=secrets.token_urlsafe(32);procs,clients=start(dest,key);evidence={}
  try:
   doc,co,inv=clients['docflow'],clients['industrial-copilot'],clients['inventoryiq']
   reviewer_password='Temporary-Reviewer-Only-2026!'
   assert doc.post('/api/auth/users',json={'username':'reviewer','password':reviewer_password,'role':'reviewer'}).status_code==200
   doc_reviewer=httpx.Client(base_url=f'http://127.0.0.1:{PORTS["docflow"]}',timeout=10)
   assert doc_reviewer.post('/api/auth/login',json={'username':'reviewer','password':reviewer_password}).status_code==200

   # 1-3: upload, retain and independently approve PO/GRN evidence.
   ids={};originals={}
   for filename in ('purchase_order.txt','goods_receipt.txt','invoice_good.txt'):
    raw=(dest/'docflow/samples'/filename).read_bytes();uploaded=doc.post('/api/documents/upload',files={'file':(filename,raw,'text/plain')});assert uploaded.status_code==200,uploaded.text
    ids[filename]=uploaded.json()['id'];originals[filename]=hashlib.sha256(raw).hexdigest();downloaded=doc.get(f'/api/documents/{ids[filename]}/original')
    assert downloaded.status_code==200 and hashlib.sha256(downloaded.content).hexdigest()==originals[filename]
   for filename in ('purchase_order.txt','goods_receipt.txt'):
    r=doc_reviewer.post(f'/api/documents/{ids[filename]}/review',json={'status':'approved','note':'Independent evidence review'});assert r.status_code==200,r.text
   grn=ids['goods_receipt.txt'];invoice=ids['invoice_good.txt']
   evidence['01_docflow_original_sha256']=originals;evidence['02_po_grn_maker_checker']='passed'

   # 4: auditable match and invoice maker-checker.
   matched=doc.get(f'/api/documents/{invoice}/match');assert matched.status_code==200 and matched.json()['result']=='matched' and len(matched.json()['reviewed_quantities'])==2
   assert doc.post(f'/api/documents/{invoice}/review',json={'status':'approved','note':'self approval'}).status_code==403
   r=doc_reviewer.post(f'/api/documents/{invoice}/review',json={'status':'approved','note':'Independent three-way review'});assert r.status_code==200,r.text
   invoice_detail=doc.get(f'/api/documents/{invoice}/detail').json();relationships=invoice_detail['relationships'];assert {x['relation'] for x in relationships}=={'invoiced_against','supported_by_receipt'}
   assert invoice_detail['document']['amount']==12500 and {(x['sku'],x['invoice_qty'],x['ordered_qty'],x['approved_received_qty']) for x in matched.json()['reviewed_quantities']}=={('BRG-10',50,50,50),('BOLT-2',50,50,50)}
   evidence['03_invoice_matching']={'quantities':matched.json()['reviewed_quantities'],'relationships':relationships}

   # 5: approved receipt posts exactly once.
   assert inv.post('/api/demo/seed').status_code==200
   before=inv.get('/api/overview').json();before_brg=on_hand(before,'BRG-10')
   def receipt_import():return inv.post('/api/integrations/docflow/import',json={'document_id':grn})
   with ThreadPoolExecutor(max_workers=2) as pool: concurrent=list(pool.map(lambda _:receipt_import(),range(2)))
   assert all(x.status_code==200 for x in concurrent),[x.text for x in concurrent]
   first_data=next(x.json() for x in concurrent if not x.json()['idempotent_replay'])
   concurrent_replay=next(x.json() for x in concurrent if x.json()['idempotent_replay']);assert concurrent_replay['movement_ids']==first_data['movement_ids']
   retry=inv.post('/api/integrations/docflow/import',json={'document_id':grn});assert retry.status_code==200,retry.text
   assert retry.json()['idempotent_replay'] is True and retry.json()['movement_ids']==first_data['movement_ids']
   after_receipt=inv.get('/api/overview').json();assert on_hand(after_receipt,'BRG-10')==before_brg+50
   evidence['05_grn_exact_once']={'before':before_brg,'after':on_hand(after_receipt,'BRG-10'),'movement_ids':first_data['movement_ids'],'correlation_id':first_data['correlation_id']}

   # 6: production provenance, exact selection/export and action history.
   raw=(dest/'industrial-copilot/samples/production.csv').read_bytes();uploaded=co.post('/api/production/upload',files={'file':('production.csv',raw,'text/csv')});assert uploaded.status_code==200,uploaded.text
   batch=uploaded.json()['batch_id'];source=co.get(f'/api/batches/{batch}/source');assert source.status_code==200 and hashlib.sha256(source.content).hexdigest()==hashlib.sha256(raw).hexdigest()
   report=co.get('/api/report',params={'batch_id':batch,'line':'Line 1','shift':'A'}).json();assert report['batch']['id']==batch and all(x['line']=='Line 1' and x['shift']=='A' for x in report['records'])
   export=co.get('/api/report/export.csv',params={'batch_id':batch,'line':'Line 1','shift':'A'});assert export.status_code==200 and export.headers['x-report-batch-id']==str(batch) and 'rejected_units' in export.text and 'oee_pct' in export.text
   action=co.post('/api/actions',json={'batch_id':batch,'line':'Line 1','title':'Investigate repeated material delay','owner':'Shift lead'});assert action.status_code==200;action_id=action.json()['id']
   assert co.post(f'/api/actions/{action_id}/close').status_code==200 and [x['event'] for x in co.get(f'/api/actions/{action_id}/history').json()]==['created','closed']
   evidence['04_copilot_selection_provenance_actions']={'batch_id':batch,'filtered_records':len(report['records']),'source_sha256':source.headers['x-content-sha256']}

   # 7-8: confirmed production consumption posts exactly once.
   preview=inv.get('/api/integrations/copilot/preview');assert preview.status_code==200 and preview.json()['records'];record=preview.json()['records'][0]
   brg=next(x for x in after_receipt['items'] if x['sku']=='BRG-10');usage={'production_id':record['source_record_id'],'sku_id':brg['id'],'units_per_finished':.1}
   expected_consumption=round(record['actual']*.1,4);assert record['actual']==470 and expected_consumption==47
   first_use=inv.post('/api/integrations/copilot/consume',json=usage);assert first_use.status_code==200,first_use.text;use_data=first_use.json();assert use_data['quantity']==expected_consumption
   retry_use=inv.post('/api/integrations/copilot/consume',json=usage);assert retry_use.status_code==200 and retry_use.json()['idempotent_replay'] is True and retry_use.json()['movement_id']==use_data['movement_id']
   after_use=inv.get('/api/overview').json();expected_balance=round(before_brg+50-expected_consumption,4);assert on_hand(after_use,'BRG-10')==expected_balance
   evidence['06_consumption_exact_once']={'quantity':use_data['quantity'],'balance':expected_balance,'movement_id':use_data['movement_id'],'correlation_id':use_data['correlation_id']}

   # 9-10: demand evidence; approval is neither stock nor confirmed on-order.
   demand='sku,day,qty\n'+''.join(f'BRG-10,2026-10-{day:02d},{20+day}\n' for day in range(1,18));r=inv.post('/api/demand/import',files={'file':('demand.csv',demand,'text/csv')});assert r.status_code==200,r.text
   material=inv.get(f'/api/materials/{brg["id"]}').json();assert material['forecast']['ready'] and material['replenishment']['confirmed_on_order']==0
   order=inv.post('/api/requisitions',json={'sku_id':brg['id'],'qty':25,'reason':'Evidence-backed replenishment'});assert order.status_code==200;order_id=order.json()['id']
   assert inv.post(f'/api/requisitions/{order_id}/decision',json={'decision':'approved','note':'self approval'}).status_code==403
   assert inv.post('/api/auth/users',json={'username':'reviewer','password':reviewer_password,'role':'reviewer'}).status_code==200
   inv_reviewer=httpx.Client(base_url=f'http://127.0.0.1:{PORTS["inventoryiq"]}',timeout=10);assert inv_reviewer.post('/api/auth/login',json={'username':'reviewer','password':reviewer_password}).status_code==200
   assert inv_reviewer.post('/api/movements',json={'sku_id':brg['id'],'kind':'receipt','qty':2,'reference':'NO-AUTH'}).status_code==403
   assert inv_reviewer.post(f'/api/requisitions/{order_id}/decision',json={'decision':'approved','note':'Independent replenishment review'}).status_code==200
   material=inv.get(f'/api/materials/{brg["id"]}').json();assert material['on_hand']==expected_balance and material['on_order']==0 and material['approved_requisition_qty']==25
   assert material['replenishment']['reorder_point']==93 and material['replenishment']['suggested_order']==25
   evidence['07_replenishment_evidence']=material['replenishment'];evidence['08_authorization_and_requisition']='passed'

   # 11: durable reconciliation includes a safely retryable failed posting.
   failed_usage={'production_id':preview.json()['records'][1]['source_record_id'],'sku_id':brg['id'],'units_per_finished':100000}
   stock_before_failure=on_hand(inv.get('/api/overview').json(),'BRG-10')
   assert inv.post('/api/integrations/copilot/consume',json=failed_usage).status_code==409
   assert inv.post('/api/integrations/copilot/consume',json=failed_usage).status_code==409
   assert on_hand(inv.get('/api/overview').json(),'BRG-10')==stock_before_failure
   history=inv.get('/api/integrations/history').json();assert len(history)==3 and sorted(x['status'] for x in history)==['committed','committed','failed']
   committed={x['correlation_id'] for x in history if x['status']=='committed'};assert committed=={first_data['correlation_id'],use_data['correlation_id']}
   assert next(x for x in history if x['status']=='failed')['error']=='Insufficient stock for estimated consumption'
   audit=inv.get('/api/audit').json();assert any(first_data['correlation_id'] in x['event'] for x in audit) and any(use_data['correlation_id'] in x['event'] for x in audit)
   evidence['09_reconciliation_history']=[{'source':x['source_system'],'status':x['status'],'correlation_id':x['correlation_id'],'error':x['error']} for x in history]
   expected={'balance':expected_balance,'batch':batch,'integration_ids':sorted(x['id'] for x in history)}

   doc_reviewer.close();inv_reviewer.close()
   for client in clients.values():client.close()
   stop(procs)
   # Online-safe SQLite backup API followed by restoration into a second disposable suite.
   backup_dir=Path(temp)/'database-backups';backup_dir.mkdir(mode=0o700)
   for app_name,db_name in [('docflow','docflow.db'),('industrial-copilot','copilot.db'),('inventoryiq','inventory.db')]:
    with sqlite3.connect(dest/app_name/db_name) as source,sqlite3.connect(backup_dir/db_name) as target:source.backup(target)
   restored=Path(temp)/'restored-suite';shutil.copytree(dest,restored)
   for app_name,db_name in [('docflow','docflow.db'),('industrial-copilot','copilot.db'),('inventoryiq','inventory.db')]:shutil.copy2(backup_dir/db_name,restored/app_name/db_name)
   procs,clients=start(restored,key);doc,co,inv=clients['docflow'],clients['industrial-copilot'],clients['inventoryiq']

   # 12: restart retains stock, source evidence, action state and inbox records.
   restarted=inv.get('/api/overview').json();assert on_hand(restarted,'BRG-10')==expected['balance']
   restarted_history=inv.get('/api/integrations/history').json();assert sorted(x['id'] for x in restarted_history)==expected['integration_ids']
   assert doc.get(f'/api/documents/{invoice}/original').status_code==200 and co.get('/api/actions',params={'batch_id':expected['batch']}).json()[0]['status']=='closed'
   evidence['10_restart_persistence']={'stock_balance':expected['balance'],'integration_ids':expected['integration_ids'],'document_original':'available','action_status':'closed','backup_restore':'passed','concurrent_receipt_import':'exactly_once'}
   evidence['result']='12/12 workflow stages passed';print(json.dumps(evidence,indent=2,sort_keys=True))
  finally:
   for client in clients.values():client.close()
   stop(procs)

if __name__=='__main__':main()
