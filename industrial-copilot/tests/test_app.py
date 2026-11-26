import os,sys, tempfile, pathlib, sqlite3, csv, io, hashlib
from fastapi.testclient import TestClient
test_root=pathlib.Path(tempfile.mkdtemp())
os.environ['APP_DB']=str(test_root/'test.db')
os.environ['APP_CREDENTIAL_FILE']=str(test_root/'admin_credentials')
os.environ['NXZENAI_INTEGRATION_KEY']='isolated-test-integration-key'
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from app import app
client=TestClient(app)
password=(test_root/'admin_credentials').read_text().split('Password: ')[1].strip()
def login():
 r=client.post('/api/auth/login',json={'username':'admin','password':password})
 assert r.status_code==200,r.text
 return client

def test_import_dedup_oee_pareto_actions():
 assert client.get('/api/report').status_code==401
 login()
 data=(pathlib.Path(__file__).resolve().parents[1]/'samples/production.csv').read_bytes()
 r=client.post('/api/production/upload',files={'file':('production.csv',data,'text/csv')});assert r.status_code==200,r.text
 batch=r.json()['batch_id'];r2=client.post('/api/production/upload',files={'file':('production.csv',data,'text/csv')});assert r2.status_code==409
 source=client.get(f'/api/batches/{batch}/source');assert source.status_code==200 and source.headers['x-content-sha256']==hashlib.sha256(data).hexdigest()
 report=client.get('/api/report').json();assert report['kpi']['actual']==2712 and report['oee']['oee_pct']>0
 assert len(report['downtime_pareto'])>=2
 filtered=client.get('/api/report?line=Line%201&shift=A').json();assert all(x['line']=='Line 1' and x['shift']=='A' for x in filtered['records'])
 action=client.post('/api/actions',json={'batch_id':batch,'line':'Line 1','title':'Investigate recurring stop','owner':'Supervisor'});assert action.status_code==200,action.text
 aid=action.json()['id'];assert client.post(f'/api/actions/{aid}/close').status_code==200
 assert client.post(f'/api/actions/{aid}/close').status_code==409
 assert client.get('/api/actions').json()[0]['status']=='closed'
 exported=client.get(f'/api/report/export.csv?batch_id={batch}&line=Line%201&shift=A');assert exported.status_code==200
 rows=list(csv.DictReader(io.StringIO(exported.text)));assert rows and all(x['line']=='Line 1' and x['shift']=='A' for x in rows)
 assert {'rejected_units','downtime_reason','row_availability_pct','row_performance_pct','row_quality_pct','row_oee_pct','aggregate_oee_pct'}.issubset(rows[0])
 assert client.get(f'/api/integration/v1/production/{report["records"][0].get("id",1)}').status_code in (401,404)
 contract=client.get('/api/integration/v1/production/1',headers={'X-NxZenAI-Integration-Key':'isolated-test-integration-key','X-Correlation-ID':'test-copilot-contract'});assert contract.status_code==200
 assert contract.json()['source_fingerprint']

def test_duplicate_rows_rejected():
 login()
 line='date,shift,line,planned,actual,defects,downtime_min\n2026-11-19,A,L1,100,95,2,5\n2026-11-19,A,L1,100,95,2,5\n'
 r=client.post('/api/production/upload',files={'file':('bad.csv',line,'text/csv')})
 assert r.status_code==422,r.text

def test_v3_trends_alerts_action_evidence():
 login()
 r=client.get('/api/report').json()
 assert len(r['daily_trends'])>=1
 assert isinstance(r['alerts'],list)
 batch=r['batch']['id']
 assert client.post('/api/actions',json={'batch_id':batch,'line':'Unknown line','title':'Unsafe line assignment','owner':'Supervisor'}).status_code==422
 aid=client.get('/api/actions').json()[0]['id']
 history=client.get(f'/api/actions/{aid}/history').json()
 assert [x['event'] for x in history]==['created','closed']
 assert client.get('/api/batches').json()

def test_invalid_oee_inputs_and_authorization():
 login()
 bad_cases=[
  '2026-12-01,A,L1,100,95,2,5,Stop,480,475,inf',
  '2026-12-02,A,L1,100,95,2,10,Stop,480,475,50',
  '2026-12-03,A,L1,100,95,2,-1,Stop,480,481,50',
  '2026-12-04,A,L1,1000000001,95,2,5,Stop,480,475,50',
 ]
 header='date,shift,line,planned,actual,defects,downtime_min,downtime_reason,planned_time_min,run_time_min,ideal_cycle_seconds\n'
 for i,row in enumerate(bad_cases):
  response=client.post('/api/production/upload',files={'file':(f'bad-oee-{i}.csv',(header+row+'\n').encode(),'text/csv')})
  assert response.status_code==422,response.text
 assert client.post('/api/auth/users',json={'username':'reviewer1','password':'StrongReviewerPassword2026!','role':'reviewer'}).status_code==200
 reviewer=TestClient(app);assert reviewer.post('/api/auth/login',json={'username':'reviewer1','password':'StrongReviewerPassword2026!'}).status_code==200
 valid='date,shift,line,planned,actual,defects,downtime_min\n2026-12-05,A,L1,100,95,2,5\n'
 assert reviewer.post('/api/production/upload',files={'file':('unauthorized.csv',valid.encode(),'text/csv')}).status_code==403
 batch=client.get('/api/batches').json()[0]['id']
 assert reviewer.post('/api/actions',json={'batch_id':batch,'line':'Line 1','title':'Unauthorized action','owner':'Reviewer'}).status_code==403

def test_batch_persists_for_new_client():
 with sqlite3.connect(os.environ['APP_DB']) as db:
  assert db.execute('SELECT COUNT(*) FROM batches').fetchone()[0]>=1
 restarted=TestClient(app);login_response=restarted.post('/api/auth/login',json={'username':'admin','password':password})
 assert login_response.status_code==200
 assert restarted.get('/api/batches').json()

def test_row_level_oee_export_and_formula_neutralization():
 login()
 content='''date,shift,line,planned,actual,defects,downtime_min,downtime_reason,planned_time_min,run_time_min,ideal_cycle_seconds
2027-01-01,A,OEE-Line,100,90,9,10,"\t=CMD()",100,90,60
2027-01-02,A,OEE-Line,100,80,0,20,Normal,100,80,30
'''
 uploaded=client.post('/api/production/upload',files={'file':('row-oee.csv',content.encode(),'text/csv')});assert uploaded.status_code==200,uploaded.text
 exported=client.get(f"/api/report/export.csv?batch_id={uploaded.json()['batch_id']}&line=OEE-Line&shift=A");assert exported.status_code==200
 rows=list(csv.DictReader(io.StringIO(exported.text)));assert [float(row['row_oee_pct']) for row in rows]==[81.0,40.0]
 assert rows[0]['aggregate_oee_pct']==rows[1]['aggregate_oee_pct'] and rows[0]['aggregate_oee_pct'] not in {rows[0]['row_oee_pct'],rows[1]['row_oee_pct']}
 assert rows[0]['downtime_reason'].startswith("'=")
