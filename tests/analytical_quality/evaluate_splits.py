"""Deterministic, isolated analytical evaluation using actual FastAPI applications."""
import argparse,csv,importlib.util,io,json,math,os,random,struct,sys,tempfile,zlib
from datetime import datetime,timedelta,timezone
from pathlib import Path
from fastapi.testclient import TestClient

ROOT=Path(__file__).resolve().parents[2]
SEEDS={'development':17011,'calibration':29021,'holdout':43037}
PASSWORD='IsolatedAnalyticalEvaluation!123'

def load_app(product,tmp):
 tmp.mkdir(parents=True,exist_ok=True)
 os.environ['APP_DB']=str(tmp/f'{product}.db');os.environ['APP_CREDENTIAL_FILE']=str(tmp/f'{product}.credentials');os.environ['NXZENAI_ADMIN_PASSWORD']=PASSWORD
 name='analytical_'+product.replace('-','_')+'_'+tmp.name;spec=importlib.util.spec_from_file_location(name,ROOT/product/'app.py');module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
 client=TestClient(module.app);assert client.post('/api/auth/login',json={'username':'admin','password':PASSWORD}).status_code==200
 return module,client

def knowledge(split,tmp):
 _,client=load_app('knowledge-assistant',tmp)
 documents={
  'SOP-MNT-DEV':'''Rotating equipment alarm response. Trigger: recurring vibration or temperature alarms outside the approved envelope. Operator response: safely stop the affected equipment and notify the shift supervisor. Isolation: only trained and authorized maintenance staff may apply lockout/tagout. Never work on energized rotating equipment.''',
  'SOP-QA-DEV':'''Quarantine and release. Only an authorized quality reviewer may release a quarantined batch. Operators must preserve the hold and inspection evidence.''',
  'SOP-ENG-DEV':'''Meter reconciliation. A backdated cumulative meter reading must be rejected pending reconciliation or inserted with chronological recalculation by an authorized energy reviewer. Estimated tariff cost is not an invoice.'''}
 for title,text in documents.items():
  response=client.post('/api/documents',data={'title':title},files={'file':(title+'.txt',text.encode(),'text/plain')});assert response.status_code==200,response.text
 variants={
  'development':['What should the operator do after recurring vibration alarms?','Who is allowed to release a quarantined batch?','How is a backdated cumulative meter observation reconciled?'],
  'calibration':['What action follows repeated equipment vibration alerts?','Who may approve release of parts under quarantine?','Can an old meter value be inserted without reconciliation?'],
  'holdout':['After repeated vibration warnings, what is the safe operator response?','Which role can clear a held batch for release?','What control applies to a late cumulative energy reading?']}[split]
 supported=[('SOP-MNT-DEV',variants[0]),('SOP-QA-DEV',variants[1]),('SOP-ENG-DEV',variants[2])]
 unsupported=['What is the wireless network password?','What was the invoiced demand charge last December?','Which technician will fail the next safety assessment?']
 correct=refused=0;details=[]
 for expected,question in supported:
  body=client.post('/api/ask',json={'question':question}).json();actual=body['citations'][0]['title'] if body['citations'] else None;ok=body['supported'] and actual==expected;correct+=ok;details.append({'kind':'supported','expected':expected,'actual':actual,'ok':bool(ok)})
 for question in unsupported:
  body=client.post('/api/ask',json={'question':question}).json();ok=not body['supported'] and not body['citations'];refused+=ok;details.append({'kind':'unsupported','ok':bool(ok)})
 client.close();return {'supported_correct':correct,'supported_total':len(supported),'unsupported_refused':refused,'unsupported_total':len(unsupported),'details':details}

def png(width,height,pixels):
 raw=b''.join(b'\0'+bytes(pixels[y*width*3:(y+1)*width*3]) for y in range(height))
 def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')

def vision(split,tmp,seed):
 _,client=load_app('qualityvision',tmp);rng=random.Random(seed);width=height=96
 reference=[]
 for y in range(height):
  for x in range(width):
   base=105+(3*x+5*y)%13;reference.extend((base,base+2,base+4))
 raw=png(width,height,reference);base=client.post('/api/inspections',data={'product':'SYNTH-BRACKET-'+split,'batch':'REFERENCE','line':'Synthetic'},files={'image':('reference.png',raw,'image/png')}).json();tp=tn=fp=fn=0;cases=[]
 for index in range(20):
  defective=index<10;candidate=[];brightness=rng.choice((-18,-10,0,10,18))
  for value in reference:candidate.append(max(0,min(255,value+brightness+rng.choice((-1,0,0,0,1)))))
  if defective:
   size=rng.randint(5,10);left=rng.randint(12,width-size-12);top=rng.randint(12,height-size-12)
   for y in range(top,top+size):
    for x in range(left,left+size):
     offset=(y*width+x)*3;candidate[offset:offset+3]=[rng.randint(10,35)]*3
  body=client.post('/api/inspections',data={'product':'SYNTH-BRACKET-'+split,'batch':f'CAND-{index}','line':'Synthetic','reference_id':base['id']},files={'image':(f'candidate-{index}.png',png(width,height,candidate),'image/png')}).json();positive=body['result']=='needs_investigation'
  tp+=defective and positive;fn+=defective and not positive;fp+=(not defective) and positive;tn+=(not defective) and not positive;cases.append({'expected_defect':defective,'result':body['result'],'changed_area_pct':body['evidence']['changed_area_pct']})
 client.close();return {'tp':tp,'tn':tn,'fp':fp,'fn':fn,'recall':tp/max(1,tp+fn),'specificity':tn/max(1,tn+fp),'cases':cases}

def sensor_csv(values,start):
 out=io.StringIO();writer=csv.DictWriter(out,fieldnames=['timestamp','sensor','value','unit']);writer.writeheader()
 for index,value in enumerate(values):writer.writerow({'timestamp':(start+timedelta(hours=index)).isoformat(),'sensor':'vibration','value':round(value,5),'unit':'mm/s'})
 return out.getvalue().encode()

def maintenance(split,tmp,seed):
 _,client=load_app('predictive-maintenance',tmp);rng=random.Random(seed);start=datetime(2026,1,1,tzinfo=timezone.utc);events=[];incident_rows=[];asset_count=3;hours=24*30
 for asset in range(asset_count):
  identifier=f'{split.upper()}-ASSET-{asset}';created=client.post('/api/equipment',json={'identifier':identifier,'type':'Synthetic rotating equipment','site':'Synthetic evaluation','line':split,'metadata':{'synthetic':True,'split':split},'sensors':[{'name':'vibration','unit':'mm/s','min_value':0,'max_value':30,'warning_z':3,'critical_z':5}]}).json();values=[];event=None
  if asset<2:event=(24*(18+asset),24*(18+asset)+11);events.append((identifier,event))
  for hour in range(hours):
   value=4+1.2*math.sin(2*math.pi*(hour%24)/24)+rng.gauss(0,.08)
   if event and event[0]<=hour<=event[1]:value+=5+asset
   values.append(value)
  response=client.post(f"/api/equipment/{created['id']}/readings/import",files={'file':('sensor.csv',sensor_csv(values,start),'text/csv')});assert response.status_code==200,response.text
 alerts=client.get('/api/alerts').json()
 for alert in alerts:incident_rows.append(alert)
 matched=0;latencies=[];false=0
 for alert in alerts:
  event=next((window for identifier,window in events if identifier==alert['identifier']),None);begin=datetime.fromisoformat(alert['event_start']) if alert.get('event_start') else None
  if event and begin:
   onset=start+timedelta(hours=event[0]);end=start+timedelta(hours=event[1]+2)
   if onset<=begin<=end:matched+=1;latencies.append((begin-onset).total_seconds()/3600);continue
  false+=1
 client.close();asset_weeks=asset_count*30/7;return {'events':len(events),'matched_events':matched,'event_recall':matched/max(1,len(events)),'false_incidents':false,'false_incidents_per_asset_week':false/asset_weeks,'latency_hours':latencies,'incidents':len(alerts)}

def evaluate(split):
 seed=SEEDS[split]
 with tempfile.TemporaryDirectory(prefix='nxzenai-analytical-'+split+'-') as raw:
  root=Path(raw);return {'split':split,'seed':seed,'synthetic':True,'knowledge':knowledge(split,root/'ka'),'predictive_maintenance':maintenance(split,root/'pm',seed+1),'qualityvision':vision(split,root/'qv',seed+2)}

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--split',choices=SEEDS,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
 if args.split=='holdout' and args.output.exists():raise SystemExit('Refusing to rerun or overwrite an existing holdout result')
 result=evaluate(args.split);args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2,sort_keys=True));print(json.dumps({k:v for k,v in result.items() if k not in ('knowledge','predictive_maintenance','qualityvision')}|{'knowledge':{x:result['knowledge'][x] for x in ('supported_correct','supported_total','unsupported_refused','unsupported_total')},'predictive_maintenance':{x:result['predictive_maintenance'][x] for x in ('events','matched_events','false_incidents','false_incidents_per_asset_week')},'qualityvision':{x:result['qualityvision'][x] for x in ('tp','tn','fp','fn')}},indent=2))
if __name__=='__main__':main()
