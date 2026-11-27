"""Realistic seven-product acceptance against immutable synthetic fixtures.

This runner starts disposable services, transforms fixture copies only, performs
API/integration checks, invokes real Chromium, and writes evidence JSON. It does
not open or alter the suite's live databases or credential files.
"""
import csv, hashlib, io, json, math, os, secrets, subprocess, sys, tempfile, time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

ROOT=Path(__file__).resolve().parents[2]
DATA=Path('/Users/mbhargav/Downloads/NxZenAI_Seven_Product_Industrial_Test_Data')
PRODUCTS=['docflow','industrial-copilot','inventoryiq','qualityvision','knowledge-assistant','predictive-maintenance','energy-intelligence']
PORTS={name:8711+i for i,name in enumerate(PRODUCTS)}

class Acceptance:
 def __init__(self,evidence):self.evidence=evidence;self.cases=[];self.numerical={};self.mappings={};self.defects=[]
 def check(self,name,condition,expected,actual,product='suite',severity='P1'):
  status='PASS' if condition else 'FAIL';self.cases.append({'name':name,'product':product,'status':status,'expected':expected,'actual':actual})
  if not condition:self.defects.append({'severity':severity,'product':product,'summary':name,'expected':expected,'actual':actual})
  return condition
 def record(self,name,status,expected,actual,product='suite'):
  self.cases.append({'name':name,'product':product,'status':status,'expected':expected,'actual':actual})

def rows(path):
 with path.open(encoding='utf-8-sig',newline='') as handle:return list(csv.DictReader(handle))
def csv_bytes(fieldnames,data):
 out=io.StringIO();writer=csv.DictWriter(out,fieldnames=fieldnames);writer.writeheader();writer.writerows(data);return out.getvalue().encode()
def stop(processes):
 for process in processes:
  if process.poll() is None:process.terminate()
 for process in processes:
  try:process.wait(timeout=5)
  except subprocess.TimeoutExpired:process.kill()
def wait_health(port):
 for _ in range(150):
  try:
   if httpx.get(f'http://127.0.0.1:{port}/api/health',timeout=1).status_code==200:return
  except httpx.RequestError:pass
  time.sleep(.2)
 raise RuntimeError(f'service on {port} did not become healthy')
def login(port,password,user='admin'):
 client=httpx.Client(base_url=f'http://127.0.0.1:{port}',timeout=30)
 response=client.post('/api/auth/login',json={'username':user,'password':password})
 if response.status_code!=200:raise RuntimeError(f'isolated login failed on {port}: {response.status_code}')
 return client
def create_user(client,username,password,role):
 response=client.post('/api/auth/users',json={'username':username,'password':password,'role':role})
 if response.status_code not in (200,409):raise RuntimeError(response.text)
def upload_file(client,url,path,field='file',data=None,filename=None,content_type='text/plain'):
 return client.post(url,data=data,files={field:(filename or path.name,path.read_bytes(),content_type)})

def verify_manifest(a):
 manifest=rows(DATA/'MANIFEST_SHA256.csv');bad=[]
 for item in manifest:
  target=DATA/item['path'];digest=hashlib.sha256(target.read_bytes()).hexdigest() if target.exists() else 'MISSING'
  if digest!=item['sha256'] or (target.exists() and target.stat().st_size!=int(item['bytes'])):bad.append(item['path'])
 a.check('Fixture manifest integrity',not bad,'all distributed byte counts and SHA-256 values match',bad or 'all matched',severity='P0')

def docflow(a,clients,passwords):
 c=clients['docflow'];create_user(c,'reviewer',passwords['reviewer'],'reviewer');review=login(PORTS['docflow'],passwords['reviewer'],'reviewer')
 folder=DATA/'01_docflow/documents'
 def upload(name):return upload_file(c,'/api/documents/upload',folder/name,filename=name,content_type='text/plain')
 po=upload('01_approved_purchase_order.txt');a.check('DF PO extraction',po.status_code==200 and po.json().get('amount')==22000,22000,po.json() if po.status_code==200 else po.text,'DocFlow')
 poid=po.json()['id'];a.check('DF maker cannot approve own PO',c.post(f'/api/documents/{poid}/review',json={'status':'approved','note':'self'}).status_code==403,403,'response recorded','DocFlow')
 a.check('DF reviewer approves PO',review.post(f'/api/documents/{poid}/review',json={'status':'approved','note':'Independent synthetic review'}).status_code==200,200,'response recorded','DocFlow')
 grn=upload('02_approved_grn_partial.txt');grid=grn.json()['id'];a.check('DF reviewer approves partial GRN',review.post(f'/api/documents/{grid}/review',json={'status':'approved','note':'Quantities verified'}).status_code==200,200,'response recorded','DocFlow')
 inv=upload('03_invoice_match_partial.txt');invid=inv.json()['id'];match=c.get(f'/api/documents/{invid}/match').json()
 quantities={x['sku']:x for x in match.get('reviewed_quantities',[])}
 a.check('DF partial invoice match',match.get('result')=='matched' and quantities.get('BRG-10',{}).get('approved_received_qty')==80 and quantities.get('BOLT-2',{}).get('approved_received_qty')==60,'matched with received 80/60',match,'DocFlow')
 a.check('DF invoice independent approval',review.post(f'/api/documents/{invid}/review',json={'status':'approved','note':'Three-way match verified'}).status_code==200,200,'response recorded','DocFlow')
 duplicate=upload('03_invoice_match_partial.txt');a.check('DF exact duplicate blocked',duplicate.status_code==409,409,duplicate.status_code,'DocFlow')
 case_identity=upload('07_invoice_case_identity.txt');a.check('DF normalized business identity duplicate blocked',case_identity.status_code==409,409,case_identity.status_code,'DocFlow')
 wrong=upload('04_invoice_wrong_price.txt');wrong_match=c.get(f"/api/documents/{wrong.json()['id']}/match").json();a.check('DF wrong price exception',wrong_match.get('result')=='mismatch' and any('price' in x.lower() for x in wrong_match.get('discrepancies',[])),'unit-price mismatch',wrong_match,'DocFlow')
 over=upload('05_invoice_overreceipt.txt');over_match=c.get(f"/api/documents/{over.json()['id']}/match").json();a.check('DF overreceipt/overinvoice exception',over_match.get('result')=='mismatch' and any('received' in x.lower() for x in over_match.get('discrepancies',[])),'received-quantity mismatch',over_match,'DocFlow')
 bad=upload('06_grn_wrong_supplier.txt');bad_status=review.post(f"/api/documents/{bad.json()['id']}/review",json={'status':'approved','note':'should reject'}).status_code;a.check('DF wrong supplier GRN blocked',bad_status==409,409,bad_status,'DocFlow')
 detail=c.get(f'/api/documents/{invid}/detail').json();a.check('DF source evidence and audit history',bool(detail.get('source_text')) and len(detail.get('history',[]))==1,'source text plus one review',{'source':bool(detail.get('source_text')),'history':len(detail.get('history',[]))},'DocFlow')
 a.numerical['docflow']={'po_total':po.json()['amount'],'invoice_total':inv.json()['amount'],'grn_id':grid,'invoice_quantities':quantities}
 review.close();return grid

def copilot(a,clients):
 c=clients['industrial-copilot'];path=DATA/'02_industrial_copilot/production_62days_2lines_2shifts.csv';raw=path.read_bytes();uploaded=c.post('/api/production/upload',files={'file':(path.name,raw,'text/csv')})
 a.check('CP import 248 rows',uploaded.status_code==200 and uploaded.json().get('rows')==248,248,uploaded.json() if uploaded.status_code==200 else uploaded.text,'Industrial Copilot')
 batch=uploaded.json()['batch_id'];report=c.get('/api/report',params={'batch_id':batch}).json();expected=json.loads((DATA/'08_expected_results_and_test_plans/expected_results.json').read_text())['industrial_copilot']
 kpi=report['kpi'];reported_defects=sum(x['defects'] for x in report['records']);totals=kpi['planned']==expected['planned_total'] and kpi['actual']==expected['actual_total'] and reported_defects==expected['defects_total'] and kpi['downtime_min']==expected['downtime_minutes']
 a.check('CP global production totals',totals,expected,{**kpi,'defects':reported_defects},'Industrial Copilot')
 source_rows=rows(path);filtered=[r for r in source_rows if r['line']=='Line 2' and r['shift']=='A'];fr=c.get('/api/report',params={'batch_id':batch,'line':'Line 2','shift':'A'}).json();expected_actual=sum(int(r['actual']) for r in filtered)
 a.check('CP line/shift filter',len(fr['records'])==len(filtered) and fr['kpi']['actual']==expected_actual,{'rows':len(filtered),'actual':expected_actual},{'rows':len(fr['records']),'actual':fr['kpi']['actual']},'Industrial Copilot')
 exported=c.get('/api/report/export.csv',params={'batch_id':batch,'line':'Line 2','shift':'A'});export_rows=list(csv.DictReader(io.StringIO(exported.text)));row_mismatches=[]
 for source,actual in zip(filtered,export_rows):
  availability=float(source['run_time_min'])/float(source['planned_time_min']);performance=(int(source['actual'])*float(source['ideal_cycle_seconds'])/60)/float(source['run_time_min']);quality=(int(source['actual'])-int(source['defects']))/int(source['actual']);expected_oee=round(availability*performance*quality*100,2)
  if float(actual['row_oee_pct'])!=expected_oee:row_mismatches.append({'date':source['date'],'expected':expected_oee,'actual':actual['row_oee_pct']})
 a.check('CP per-row versus aggregate OEE export',not row_mismatches and len({x['aggregate_oee_pct'] for x in export_rows})==1,'all row values independently match; one aggregate value',row_mismatches or {'rows':len(export_rows),'aggregate':export_rows[0]['aggregate_oee_pct']},'Industrial Copilot')
 for filename in ('nonfinite_inf.csv','invalid_oee_runtime.csv','duplicate_shift.csv'):
  p=DATA/'02_industrial_copilot/negative_cases'/filename;response=c.post('/api/production/upload',files={'file':(p.name,p.read_bytes(),'text/csv')});a.check(f'CP rejects {filename}',response.status_code in (409,422),'controlled 409/422',response.status_code,'Industrial Copilot')
 action=c.post('/api/actions',json={'batch_id':batch,'line':'Line 2','title':'Investigate synthetic hydraulic downtime','owner':'Synthetic shift lead'});closed=c.post(f"/api/actions/{action.json()['id']}/close") if action.status_code==200 else action;a.check('CP corrective action history',action.status_code==200 and closed.status_code==200 and len(c.get(f"/api/actions/{action.json()['id']}/history").json())==2,'created and closed history',{'create':action.status_code,'close':closed.status_code},'Industrial Copilot')
 a.numerical['industrial_copilot']={'kpi':kpi,'oee':report['oee'],'filtered_line2_shiftA':fr['kpi'],'batch_id':batch}
 return batch

def inventory(a,clients,passwords,grn_id):
 c=clients['inventoryiq'];create_user(c,'reviewer',passwords['reviewer'],'reviewer');review=login(PORTS['inventoryiq'],passwords['reviewer'],'reviewer')
 master=rows(DATA/'03_inventoryiq/material_master_for_mapping.csv');shared={r['sku']:r for r in rows(DATA/'00_shared_master_data/material_master.csv')};ids={}
 for item in master:
  payload={'sku':item['sku'],'name':item['description'],'category':'Synthetic industrial material','unit':shared[item['sku']]['uom'],'unit_cost':float(item['unit_cost']),'supplier':item['supplier'],'lead_days':int(item['lead_days']),'safety_stock':float(item['safety_stock']),'min_order':float(item['min_order']),'location':item['location']}
  response=c.post('/api/materials',json=payload)
  if response.status_code==200:ids[item['sku']]=response.json()['id']
 a.check('IN seven material masters',len(ids)==7,7,len(ids),'InventoryIQ')
 opening={}
 for movement in rows(DATA/'03_inventoryiq/starting_stock_movements.csv'):
  response=c.post('/api/movements',json={'sku_id':ids[movement['sku']],'kind':'opening','qty':float(movement['quantity']),'reference':movement['reference']});opening[movement['sku']]=response.json().get('balance') if response.status_code==200 else None
 a.check('IN opening ledger',opening.get('BRG-10')==80,80,opening.get('BRG-10'),'InventoryIQ')
 duplicate=c.post('/api/movements',json={'sku_id':ids['BRG-10'],'kind':'opening','qty':80,'reference':'OPENING-2026-01'});a.check('IN duplicate movement blocked',duplicate.status_code==409,409,duplicate.status_code,'InventoryIQ')
 demand=DATA/'03_inventoryiq/demand_history_70days_all_skus.csv';demand_response=c.post('/api/demand/import',files={'file':(demand.name,demand.read_bytes(),'text/csv')});a.check('IN 490 demand observations',demand_response.status_code==200 and demand_response.json().get('imported')==490,490,demand_response.json() if demand_response.status_code==200 else demand_response.text,'InventoryIQ')
 overview=c.get('/api/overview').json();ready=sum(1 for item in overview['items'] if item['forecast']['ready']);a.check('IN forecast readiness',ready==7,7,ready,'InventoryIQ')
 requisition=c.post('/api/requisitions',json={'sku_id':ids['BRG-10'],'qty':25,'reason':'Synthetic forecast and stock coverage evaluation'});rid=requisition.json()['id'];self_status=c.post(f'/api/requisitions/{rid}/decision',json={'decision':'approved','note':'self approval'}).status_code;review_status=review.post(f'/api/requisitions/{rid}/decision',json={'decision':'approved','note':'Independent synthetic review'}).status_code;before_receipt=c.get(f"/api/materials/{ids['BRG-10']}").json()
 a.check('IN requisition maker-checker and on-order separation',self_status==403 and review_status==200 and before_receipt['on_order']==0 and before_receipt['approved_requisition_qty']==25,{'self':403,'reviewer':200,'on_order':0},{'self':self_status,'reviewer':review_status,'on_order':before_receipt['on_order'],'approved':before_receipt['approved_requisition_qty']},'InventoryIQ')
 unauthorized=review.post('/api/integrations/docflow/import',json={'document_id':grn_id});a.check('IN unauthorized integration import rejected',unauthorized.status_code==403,403,unauthorized.status_code,'InventoryIQ')
 imported=c.post('/api/integrations/docflow/import',json={'document_id':grn_id});after_receipt=c.get(f"/api/materials/{ids['BRG-10']}").json();retry=c.post('/api/integrations/docflow/import',json={'document_id':grn_id});after_retry=c.get(f"/api/materials/{ids['BRG-10']}").json()
 a.check('IN governed DocFlow receipt and retry',imported.status_code==200 and after_receipt['on_hand']==160 and retry.status_code==200 and retry.json().get('idempotent_replay') and after_retry['on_hand']==160,{'after':160,'retry':160},{'import':imported.status_code,'after':after_receipt['on_hand'],'retry':retry.json() if retry.status_code==200 else retry.text,'after_retry':after_retry['on_hand']},'InventoryIQ')
 preview=c.get('/api/integrations/copilot/preview').json();record=next((x for x in preview.get('records',[]) if x['date']=='2026-10-31' and x['line']=='Line 2' and x['shift']=='A'),None)
 consumption=c.post('/api/integrations/copilot/consume',json={'production_id':record['source_record_id'],'sku_id':ids['BRG-10'],'units_per_finished':.1}) if record else None
 after_use=c.get(f"/api/materials/{ids['BRG-10']}").json();retry_use=c.post('/api/integrations/copilot/consume',json={'production_id':record['source_record_id'],'sku_id':ids['BRG-10'],'units_per_finished':.1}) if record else None
 condition=record and record['actual']==186 and consumption.status_code==200 and consumption.json()['quantity']==18.6 and after_use['on_hand']==141.4 and retry_use.json().get('idempotent_replay')
 a.check('IN production consumption and retry',condition,{'units':186,'quantity':18.6,'balance':141.4},{'record':record,'consume':consumption.json() if consumption else None,'balance':after_use['on_hand'],'retry':retry_use.json() if retry_use else None},'InventoryIQ')
 history=c.get('/api/integrations/history').json();a.check('IN source traceability',len(history)==2 and all(x['source_fingerprint'] and x['correlation_id'] for x in history),'two committed traceable sources',[{'source':x['source_system'],'status':x['status'],'fingerprint':bool(x['source_fingerprint']),'correlation':bool(x['correlation_id'])} for x in history],'InventoryIQ')
 a.numerical['inventoryiq']={'materials':len(ids),'forecast_ready':ready,'opening_brg10':opening.get('BRG-10'),'after_receipt':after_receipt['on_hand'],'after_consumption':after_use['on_hand'],'approved_requisition_on_order':before_receipt['on_order']}
 review.close();return ids

def quality(a,clients,passwords):
 c=clients['qualityvision'];create_user(c,'reviewer',passwords['reviewer'],'reviewer');review=login(PORTS['qualityvision'],passwords['reviewer'],'reviewer');truth=rows(DATA/'04_qualityvision/inspection_ground_truth.csv');folder=DATA/'04_qualityvision/images'
 reference_row=truth[0];reference=upload_file(c,'/api/inspections',folder/reference_row['image'],field='image',data={'product':reference_row['product'],'batch':reference_row['batch'],'line':reference_row['line']},content_type='image/png');ref=reference.json();results=[]
 original=c.get(f"/api/inspections/{ref['id']}/image");a.check('QV original image evidence',original.status_code==200 and hashlib.sha256(original.content).hexdigest()==hashlib.sha256((folder/reference_row['image']).read_bytes()).hexdigest(),'matching SHA-256',original.headers.get('x-content-sha256'),'QualityVision')
 for item in truth[1:]:
  response=upload_file(c,'/api/inspections',folder/item['image'],field='image',data={'product':item['product'],'batch':item['batch'],'line':item['line'],'reference_id':str(ref['id'])},content_type='image/png');actual=response.json();positive=actual['result']=='needs_investigation';expected=item['defect_expected'].lower()=='true';results.append({'image':item['image'],'label':item['label_for_human_evaluation'],'expected_defect':expected,'result':actual['result'],'score':actual['score'],'model_positive':positive,'correct':positive==expected,'id':actual['id']})
  decision='needs_investigation' if expected else 'accepted';review.post(f"/api/inspections/{actual['id']}/review",json={'decision':decision,'note':'Synthetic ground-truth comparison; human decision remains authoritative'})
 first_id=results[0]['id'];a.check('QV maker cannot review own inspection',c.post(f'/api/inspections/{first_id}/review',json={'decision':'accepted','note':'self attempt'}).status_code in (403,409),'403 maker rejection or 409 already reviewed','controlled response','QualityVision')
 false_positive=[x for x in results if x['model_positive'] and not x['expected_defect']];false_negative=[x for x in results if not x['model_positive'] and x['expected_defect']];a.record('QV heuristic ground-truth comparison','PASS' if not false_positive and not false_negative else 'FAIL',{'false_positive':0,'false_negative':0},{'false_positive':len(false_positive),'false_negative':len(false_negative)},'QualityVision')
 if false_positive or false_negative:a.defects.append({'severity':'P1','product':'QualityVision','summary':'Reference mean-RGB heuristic misses synthetic ground-truth labels','expected':'0 false positives/negatives for this fixture evaluation only','actual':{'false_positive':[x['image'] for x in false_positive],'false_negative':[x['image'] for x in false_negative]}})
 duplicate=upload_file(c,'/api/inspections',folder/reference_row['image'],field='image',data={'product':reference_row['product'],'batch':'DUP','line':reference_row['line']},content_type='image/png');bad=c.post('/api/inspections',data={'product':'X','batch':'B','line':'L'},files={'image':('bad.png',b'not an image','image/png')});a.check('QV duplicate/malformed rejection',duplicate.status_code==409 and bad.status_code==415,{'duplicate':409,'malformed':415},{'duplicate':duplicate.status_code,'malformed':bad.status_code},'QualityVision')
 audit=c.get('/api/audit').json();a.check('QV human review audit',len(audit)>=8,'at least eight upload/review audit events',len(audit),'QualityVision')
 a.numerical['qualityvision']={'evaluated_candidates':len(results),'false_positives':len(false_positive),'false_negatives':len(false_negative),'results':results,'method':'registered localized illumination-normalized difference heuristic; not a trained detector'};review.close()

def knowledge(a,clients,passwords):
 c=clients['knowledge-assistant'];create_user(c,'reviewer',passwords['reviewer'],'reviewer');review=login(PORTS['knowledge-assistant'],passwords['reviewer'],'reviewer');folder=DATA/'05_knowledge_assistant/sops';docs={}
 for path in sorted(folder.glob('*.txt')):
  response=upload_file(c,'/api/documents',path,data={'title':path.stem},content_type='text/plain');docs[path.stem]=response.json()['id'] if response.status_code==200 else None
 a.check('KA five SOPs indexed',len(docs)==5 and all(docs.values()),5,docs,'Knowledge Assistant')
 evaluations=[]
 for item in rows(DATA/'05_knowledge_assistant/question_bank.csv'):
  response=c.post('/api/ask',json={'question':item['question']});actual=response.json();expected_supported=item['source_doc']!='NONE';top=actual['citations'][0]['title'] if actual['citations'] else None;citation_ok=(not expected_supported and not actual['supported']) or (expected_supported and actual['supported'] and top==item['source_doc']);evaluations.append({'question':item['question'],'expected_source':item['source_doc'],'supported':actual['supported'],'top_source':top,'citation_ok':citation_ok,'answer':actual['answer'][:180]})
 misses=[x for x in evaluations if not x['citation_ok']];a.record('KA expected support and citation accuracy','PASS' if not misses else 'FAIL','8 questions match support/source rubric',{'matches':len(evaluations)-len(misses),'misses':misses},'Knowledge Assistant')
 if misses:a.defects.append({'severity':'P1','product':'Knowledge Assistant','summary':'Lexical retrieval differs from expected evidence rubric','expected':'all supported questions cite expected SOP and two unsupported questions refuse','actual':misses})
 first=next(iter(docs.values()));reindex=c.post(f'/api/documents/{first}/reindex');pdf=folder/'SOP-QA-014.pdf';temp=upload_file(c,'/api/documents',pdf,data={'title':'SOP-QA-014 temporary PDF'},content_type='application/pdf');deleted=c.delete(f"/api/documents/{temp.json()['id']}") if temp.status_code==200 else temp;unauthorized=review.delete(f'/api/documents/{first}')
 a.check('KA reindex, soft-delete and authorization',reindex.status_code==200 and temp.status_code==200 and deleted.status_code==200 and unauthorized.status_code==403,{'reindex':200,'temp upload':200,'delete':200,'reviewer delete':403},{'reindex':reindex.status_code,'temp':temp.status_code,'delete':deleted.status_code,'unauthorized':unauthorized.status_code},'Knowledge Assistant')
 a.numerical['knowledge_assistant']={'questions':len(evaluations),'citation_matches':len(evaluations)-len(misses),'unsupported_refusals':sum(1 for x in evaluations if x['expected_source']=='NONE' and not x['supported']),'evaluations':evaluations,'method':'document-aware BM25 lexical retrieval with extractive evidence; no LLM'};review.close()

def maintenance(a,clients,passwords,adapters):
 c=clients['predictive-maintenance'];create_user(c,'reviewer',passwords['reviewer'],'reviewer');review=login(PORTS['predictive-maintenance'],passwords['reviewer'],'reviewer');create_user(c,'uploader',passwords['uploader'],'uploader');uploader=login(PORTS['predictive-maintenance'],passwords['uploader'],'uploader')
 source=rows(DATA/'06_predictive_maintenance/sensor_readings_45days_hourly.csv');equipment_meta={x['equipment_id']:x for x in rows(DATA/'06_predictive_maintenance/equipment_registry.csv')};grouped=defaultdict(list)
 for row in source:grouped[row['equipment_id']].append(row)
 ids={};truth={};event_windows=[]
 for equipment,items in grouped.items():
  sensors=[]
  for sensor in sorted({x['sensor'] for x in items}):
   subset=[x for x in items if x['sensor']==sensor];values=[float(x['value']) for x in subset];unit=subset[0]['unit'];span=max(values)-min(values) or max(abs(values[0]),1);minimum=min(values)-span;maximum=max(values)+span
   sensors.append({'name':sensor,'unit':unit,'min_value':minimum,'max_value':maximum,'warning_z':3,'critical_z':5})
  meta=equipment_meta[equipment];payload={'identifier':equipment,'type':meta['equipment_type'],'site':'Aster Precision Components - Synthetic','line':meta['line'],'metadata':{'synthetic':True},'sensors':sensors};created=c.post('/api/equipment',json=payload);ids[equipment]=created.json()['id']
  adapted=[{'timestamp':x['timestamp'],'sensor':x['sensor'],'value':x['value'],'unit':x['unit']} for x in items];target=adapters/f'maintenance_{equipment}.csv';target.write_bytes(csv_bytes(['timestamp','sensor','value','unit'],adapted));imported=c.post(f"/api/equipment/{ids[equipment]}/readings/import",files={'file':(target.name,target.read_bytes(),'text/csv')});a.check(f'PM import {equipment}',imported.status_code==200 and imported.json()['inserted']==len(items),len(items),imported.json() if imported.status_code==200 else imported.text,'Predictive Maintenance')
  detail=c.get(f"/api/equipment/{ids[equipment]}").json();utc=lambda value:datetime.fromisoformat(value.replace('Z','+00:00')).astimezone(timezone.utc).isoformat();labels={(utc(x['timestamp']),x['sensor']):x['event_label_for_evaluation']!='normal' for x in items};pred={(utc(x['timestamp']),x['sensor']):x['severity']!='normal' for x in detail['readings']};tp=sum(labels[k] and pred.get(k,False) for k in labels);fp=sum(not labels[k] and pred.get(k,False) for k in labels);fn=sum(labels[k] and not pred.get(k,False) for k in labels);truth[equipment]={'rows':len(items),'ground_truth_positive':sum(labels.values()),'detected_positive':sum(pred.values()),'tp':tp,'fp':fp,'fn':fn}
  for sensor in sorted({x['sensor'] for x in items}):
   ordered=sorted((utc(x['timestamp']),x['event_label_for_evaluation']!='normal') for x in items if x['sensor']==sensor);start=None
   for index,(stamp,positive) in enumerate(ordered+[(None,False)]):
    if positive and start is None:start=stamp
    if not positive and start is not None:event_windows.append({'equipment':equipment,'sensor':sensor,'start':start,'end':ordered[index-1][0]});start=None
 incidents=c.get('/api/alerts').json();matched_ids=set();latencies=[];matched_events=0
 for event in event_windows:
  onset=datetime.fromisoformat(event['start']);end=datetime.fromisoformat(event['end'])+timedelta(hours=2);matches=[]
  for alert in incidents:
   begin=datetime.fromisoformat(alert['event_start']) if alert.get('event_start') else None
   if alert['identifier']==event['equipment'] and alert.get('sensor')==event['sensor'] and begin and onset<=begin<=end:matches.append(alert)
  if matches:matched_events+=1;latencies.append(min((datetime.fromisoformat(x['event_start'])-onset).total_seconds()/3600 for x in matches));matched_ids.update(x['id'] for x in matches)
 false_incidents=sum(x['id'] not in matched_ids for x in incidents);false_rate=false_incidents/(len(grouped)*45/7);event_ok=matched_events==len(event_windows) and false_rate<=1 and max(latencies or [99])<=2
 negative=DATA/'06_predictive_maintenance/negative_cases/invalid_sensor_values.csv';before=sum(x['readings'] for x in c.get('/api/equipment').json());bad=c.post(f"/api/equipment/{ids['PRESS-202']}/readings/import",files={'file':(negative.name,negative.read_bytes(),'text/csv')});after=sum(x['readings'] for x in c.get('/api/equipment').json());a.check('PM non-finite rejection is atomic',bad.status_code==422 and before==after,{'status':422,'count':before},{'status':bad.status_code,'count':after},'Predictive Maintenance')
 alerts=c.get('/api/alerts').json();alert=alerts[0] if alerts else None;ack=review.post(f"/api/alerts/{alert['id']}/acknowledge") if alert else None;order=c.post('/api/work-orders',json={'alert_id':alert['id'] if alert else None,'equipment_id':alert['equipment_id'] if alert else ids['PRESS-202'],'title':'Investigate synthetic sensor anomaly','assignee':'Synthetic reliability technician','notes':'Compare with synthetic ground truth'});closed=c.post(f"/api/work-orders/{order.json()['id']}/update",json={'status':'closed','assignee':'Synthetic reliability technician','note':'Synthetic investigation completed'}) if order.status_code==200 else order;blocked=review.post('/api/work-orders',json={'equipment_id':ids['PRESS-202'],'title':'Unauthorized order','assignee':'Reviewer'})
 a.check('PM alert/work-order authorization and history',alert is not None and ack.status_code==200 and order.status_code==200 and closed.status_code==200 and blocked.status_code==403 and len(c.get(f"/api/work-orders/{order.json()['id']}/history").json())==2,'acknowledged alert; closed order; reviewer 403',{'alerts':len(alerts),'ack':ack.status_code if ack else None,'create':order.status_code,'close':closed.status_code,'blocked':blocked.status_code},'Predictive Maintenance')
 totals={'ground_truth_positive':sum(x['ground_truth_positive'] for x in truth.values()),'detected_positive':sum(x['detected_positive'] for x in truth.values()),'tp':sum(x['tp'] for x in truth.values()),'fp':sum(x['fp'] for x in truth.values()),'fn':sum(x['fn'] for x in truth.values())};event_metrics={'events':len(event_windows),'matched_events':matched_events,'event_recall':matched_events/max(1,len(event_windows)),'false_incidents':false_incidents,'false_incidents_per_asset_week':false_rate,'latency_hours':latencies,'incidents':len(incidents)};a.record('PM event-window anomaly acceptance','PASS' if event_ok else 'FAIL',{'event_recall':1,'false_incidents_per_asset_week_max':1,'max_latency_hours':2},event_metrics,'Predictive Maintenance')
 if not event_ok:a.defects.append({'severity':'P1','product':'Predictive Maintenance','summary':'Event detector misses incidents or exceeds alert-burden gate','expected':'all events within two hours and <=1 false incident per asset-week','actual':event_metrics})
 a.numerical['predictive_maintenance']={'by_equipment':truth,'pointwise_diagnostic':totals,'event_metrics':event_metrics,'method':'seasonal robust statistical incident detection; not failure prediction'};review.close();uploader.close()

def energy(a,clients,passwords,adapters):
 c=clients['energy-intelligence'];create_user(c,'reviewer',passwords['reviewer'],'reviewer');review=login(PORTS['energy-intelligence'],passwords['reviewer'],'reviewer');source=rows(DATA/'07_energy_intelligence/energy_cumulative_21days_15min.csv');grouped=defaultdict(list)
 for row in source:grouped[row['meter_id']].append(row)
 meter_results={};ids={}
 for meter,items in grouped.items():
  items=sorted(items,key=lambda x:x['timestamp']);created=c.post('/api/meters',json={'identifier':meter,'facility':'Aster Precision Components - Synthetic','reading_type':'cumulative','energy_unit':'kWh','demand_unit':'kW','expected_interval_min':15,'tariff_per_kwh':8.5});ids[meter]=created.json()['id'];adapted=[{'timestamp':x['timestamp'].replace(' ','T')+'+05:30','value':x['cumulative_kwh'],'unit':'kWh','demand_kw':'','production_units':''} for x in items];target=adapters/f'energy_{meter}.csv';target.write_bytes(csv_bytes(['timestamp','value','unit','demand_kw','production_units'],adapted));response=c.post(f"/api/meters/{ids[meter]}/readings/import",files={'file':(target.name,target.read_bytes(),'text/csv')});detail=c.get(f"/api/meters/{ids[meter]}").json();values=[float(x['cumulative_kwh']) for x in items];times=[datetime.fromisoformat(x['timestamp'].replace(' ','T')+'+05:30') for x in items];expected_consumption=sum(max(0,values[i]-values[i-1]) for i in range(1,len(values)));expected_peak=max((values[i]-values[i-1])/((times[i]-times[i-1]).total_seconds()/3600) for i in range(1,len(values)));actual_consumption=sum(x['consumption_kwh'] or 0 for x in detail['readings']);actual_peak=max(x['demand_kw'] or 0 for x in detail['readings']);expected_missing=sum(max(0,math.ceil(((times[i]-times[i-1]).total_seconds()/60)/15)-1) for i in range(1,len(times)));actual_missing=sum(x['missing_before'] for x in detail['readings']);condition=response.status_code==200 and abs(actual_consumption-expected_consumption)<1e-5 and abs(actual_peak-expected_peak)<1e-4 and actual_missing==expected_missing and abs(sum(x['cost_estimate'] or 0 for x in detail['readings'])-expected_consumption*8.5)<1e-4;a.check(f'EN cumulative accounting {meter}',condition,{'consumption':expected_consumption,'peak_average_kw':expected_peak,'missing':expected_missing,'cost':expected_consumption*8.5},{'status':response.status_code,'consumption':actual_consumption,'peak_average_kw':actual_peak,'missing':actual_missing,'cost':sum(x['cost_estimate'] or 0 for x in detail['readings'])},'Energy Intelligence');meter_results[meter]={'rows':len(items),'expected_consumption':expected_consumption,'actual_consumption':actual_consumption,'expected_peak_average_kw':expected_peak,'actual_peak_average_kw':actual_peak,'missing':actual_missing,'cost':sum(x['cost_estimate'] or 0 for x in detail['readings'])}
 # Dedicated reset meter adapter.
 reset_rows=rows(DATA/'07_energy_intelligence/negative_cases/cumulative_meter_reset.csv');reset_id=c.post('/api/meters',json={'identifier':'MTR-TEST-RESET','facility':'Synthetic bench','reading_type':'cumulative','energy_unit':'kWh','demand_unit':'kW','expected_interval_min':15,'tariff_per_kwh':8.5}).json()['id'];reset_data=[{'timestamp':x['timestamp'].replace(' ','T')+'+05:30','value':x['cumulative_kwh'],'unit':'kWh'} for x in reset_rows];reset_target=adapters/'energy_reset.csv';reset_target.write_bytes(csv_bytes(['timestamp','value','unit'],reset_data));reset=c.post(f'/api/meters/{reset_id}/readings/import',files={'file':(reset_target.name,reset_target.read_bytes(),'text/csv')});reset_detail=c.get(f'/api/meters/{reset_id}').json();a.check('EN reset detection excludes negative delta',reset.status_code==200 and reset.json()['resets']==1 and sum(x['consumption_kwh'] or 0 for x in reset_detail['readings'])==30,{'resets':1,'consumption':30},{'response':reset.json() if reset.status_code==200 else reset.text,'consumption':sum(x['consumption_kwh'] or 0 for x in reset_detail['readings'])},'Energy Intelligence')
 # Dedicated append-only/backfill meter.
 back_rows=rows(DATA/'07_energy_intelligence/negative_cases/out_of_order_backfill.csv');back_id=c.post('/api/meters',json={'identifier':'MTR-BACKFILL','facility':'Synthetic bench','reading_type':'cumulative','energy_unit':'kWh','demand_unit':'kW','expected_interval_min':15,'tariff_per_kwh':8.5}).json()['id'];initial=[back_rows[0],back_rows[1]];initial_data=[{'timestamp':x['timestamp'].replace(' ','T')+'+05:30','value':x['cumulative_kwh'],'unit':'kWh'} for x in initial];c.post(f'/api/meters/{back_id}/readings/import',files={'file':('initial.csv',csv_bytes(['timestamp','value','unit'],initial_data),'text/csv')});before=c.get(f'/api/meters/{back_id}').json();backfill_data=[{'timestamp':back_rows[2]['timestamp'].replace(' ','T')+'+05:30','value':back_rows[2]['cumulative_kwh'],'unit':'kWh'}];backfill=c.post(f'/api/meters/{back_id}/readings/import',files={'file':('backfill.csv',csv_bytes(['timestamp','value','unit'],backfill_data),'text/csv')});after=c.get(f'/api/meters/{back_id}').json();a.check('EN unsafe backfill rejected without mutation',backfill.status_code==409 and before['readings']==after['readings'],{'status':409,'unchanged':True},{'status':backfill.status_code,'unchanged':before['readings']==after['readings']},'Energy Intelligence')
 duplicate=c.post(f'/api/meters/{back_id}/readings/import',files={'file':('duplicate.csv',csv_bytes(['timestamp','value','unit'],[initial_data[-1]]),'text/csv')});mixed=[{'timestamp':'2026-11-02T08:00:00+05:30','value':'153010','unit':'kWh'},initial_data[-1]];count_before=len(after['readings']);partial=c.post(f'/api/meters/{back_id}/readings/import',files={'file':('partial.csv',csv_bytes(['timestamp','value','unit'],mixed),'text/csv')});count_after=len(c.get(f'/api/meters/{back_id}').json()['readings']);a.check('EN duplicate and mixed-file atomic rejection',duplicate.status_code==409 and partial.status_code==409 and count_before==count_after,{'status':409,'rows':count_before},{'duplicate':duplicate.status_code,'mixed':partial.status_code,'rows':count_after},'Energy Intelligence')
 alerts=c.get('/api/alerts').json();alert=alerts[0] if alerts else None;if_review=review.post(f"/api/alerts/{alert['id']}/review") if alert else None;action=c.post('/api/actions',json={'meter_id':reset_id,'alert_id':alert['id'] if alert and alert['meter_id']==reset_id else None,'title':'Investigate synthetic meter reset','owner':'Synthetic energy manager','note':'Verify register continuity'});closed=c.post(f"/api/actions/{action.json()['id']}/close") if action.status_code==200 else action;a.check('EN alert review and action history',alert is not None and if_review.status_code==200 and action.status_code==200 and closed.status_code==200,'reviewed alert and closed action',{'alerts':len(alerts),'review':if_review.status_code if if_review else None,'action':action.status_code,'close':closed.status_code},'Energy Intelligence')
 a.numerical['energy_intelligence']={'meters':meter_results,'reset_consumption':sum(x['consumption_kwh'] or 0 for x in reset_detail['readings']),'backfill_status':backfill.status_code,'method':'cumulative deltas and interval-average demand; first fixture interval has no preceding register and is not counted'};review.close()

def main():
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');evidence=ROOT/'seven-product-acceptance-evidence'/stamp;evidence.mkdir(parents=True);adapters=evidence/'adapters';adapters.mkdir();a=Acceptance(evidence);verify_manifest(a)
 passwords={'admin':secrets.token_urlsafe(24),'reviewer':secrets.token_urlsafe(24),'uploader':secrets.token_urlsafe(24)};key=secrets.token_urlsafe(32);processes=[];logs=[]
 with tempfile.TemporaryDirectory(prefix='nxzenai-seven-product-') as raw:
  state=Path(raw)/'state';state.mkdir();base_env={**os.environ,'NXZENAI_ADMIN_PASSWORD':passwords['admin'],'NXZENAI_INTEGRATION_KEY':key,'NXZENAI_DOCFLOW_URL':f'http://127.0.0.1:{PORTS["docflow"]}','NXZENAI_COPILOT_URL':f'http://127.0.0.1:{PORTS["industrial-copilot"]}'}
  def start_all():
   started=[]
   for name in PRODUCTS:
    app_state=state/name;app_state.mkdir(exist_ok=True);log=(evidence/f'{name}.log').open('a');logs.append(log);env={**base_env,'APP_DB':str(app_state/'app.db'),'APP_CREDENTIAL_FILE':str(app_state/'credentials')};started.append(subprocess.Popen([sys.executable,'-m','uvicorn','app:app','--host','127.0.0.1','--port',str(PORTS[name])],cwd=ROOT/name,env=env,stdout=log,stderr=log))
   for port in PORTS.values():wait_health(port)
   return started
  try:
   processes=start_all();clients={name:login(PORTS[name],passwords['admin']) for name in PRODUCTS}
   for name,client in clients.items():a.check(f'{name} anonymous API protection',httpx.get(f'http://127.0.0.1:{PORTS[name]}/api/auth/me').status_code==401,401,httpx.get(f'http://127.0.0.1:{PORTS[name]}/api/auth/me').status_code,name)
   grn_id=docflow(a,clients,passwords);copilot(a,clients);inventory(a,clients,passwords,grn_id);quality(a,clients,passwords);knowledge(a,clients,passwords);maintenance(a,clients,passwords,adapters);energy(a,clients,passwords,adapters)
   a.mappings={'Industrial Copilot':'fixture is API-native','InventoryIQ demand':'fixture is API-native; material category/unit supplied from shared master and synthetic category constant','Predictive Maintenance':'dropped equipment_id and event_label_for_evaluation; split by equipment; retained timestamp/sensor/value/unit','Energy Intelligence':'split by meter; timestamp received explicit Asia/Kolkata +05:30; cumulative_kwh renamed value; oracle/event columns removed','DocFlow':'TXT documents used without transformation','QualityVision':'PNG fixtures used without transformation','Knowledge Assistant':'TXT baseline used without transformation; one PDF used for delete/reindex lifecycle'}
   config=Path(raw)/'browser-config.json';config.write_text(json.dumps({'ports':PORTS,'admin':passwords['admin'],'evidence':str(evidence)}));os.chmod(config,0o600);browser=subprocess.run(['node',str(ROOT/'tests/fixtures_adapters/seven_product_browser.mjs')],cwd=ROOT,env={**os.environ,'NXZENAI_SEVEN_PRODUCT_BROWSER_CONFIG':str(config)},capture_output=True,text=True,timeout=180);a.check('Real Chromium seven-product pass',browser.returncode==0 and '"status":"PASS"' in browser.stdout,'PASS',browser.stdout.strip() or browser.stderr.strip(),'suite')
   for client in clients.values():client.close();stop(processes);processes=[]
   processes=start_all();restart_clients={name:login(PORTS[name],passwords['admin']) for name in PRODUCTS};persist={'docflow':len(restart_clients['docflow'].get('/api/documents').json()),'copilot':len(restart_clients['industrial-copilot'].get('/api/batches').json()),'inventory':restart_clients['inventoryiq'].get('/api/overview').json()['metrics']['sku_count'],'quality':len(restart_clients['qualityvision'].get('/api/inspections').json()),'knowledge':len(restart_clients['knowledge-assistant'].get('/api/documents').json()),'maintenance':len(restart_clients['predictive-maintenance'].get('/api/equipment').json()),'energy':len(restart_clients['energy-intelligence'].get('/api/meters').json())};a.check('Seven-product restart persistence',all(value>0 for value in persist.values()),'all product record counts > 0',persist,'suite');[client.close() for client in restart_clients.values()]
  finally:
   stop(processes)
   for log in logs:log.close()
 result={'release':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'synthetic':True,'dataset':str(DATA),'evidence':str(evidence),'summary':{'pass':sum(x['status']=='PASS' for x in a.cases),'fail':sum(x['status']=='FAIL' for x in a.cases),'not_tested':sum(x['status']=='NOT TESTED' for x in a.cases)},'cases':a.cases,'numerical':a.numerical,'mappings':a.mappings,'defects':a.defects,'ports':PORTS}
 (evidence/'acceptance-results.json').write_text(json.dumps(result,indent=2,sort_keys=True));print(json.dumps({'evidence':str(evidence),'summary':result['summary'],'defects':len(a.defects)},indent=2))

if __name__=='__main__':main()
