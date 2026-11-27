from pathlib import Path
import csv, hashlib, io, json, math, os, sqlite3, sys
from datetime import datetime, timezone
import fitz
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE=Path(__file__).resolve().parent;sys.path.insert(0,str(BASE.parent))
from shared.auth import install_security,require_roles
from shared.csv_security import neutralize_csv_dict
DB=Path(os.environ.get('APP_DB',BASE/'qualityvision.db'))
MODEL='registered-local-difference/2.0';MAX_BYTES=5_000_000;MAX_DIM=6000;PIXEL_THRESHOLD=25;AREA_THRESHOLD_PCT=.10;MAX_SHIFT=8
app=FastAPI(title='NxZenAI QualityVision',version='1.0.0');app.mount('/static',StaticFiles(directory=BASE/'static'),name='static')

@app.exception_handler(RequestValidationError)
async def validation_error(_request,exc):
 messages=[]
 for error in exc.errors():
  field='.'.join(str(x) for x in error.get('loc',()) if x not in ('body','query','path'))
  messages.append((field+': ' if field else '')+error.get('msg','Invalid value'))
 return JSONResponse(status_code=422,content={'detail':'; '.join(messages) or 'Invalid request'})

def connect():
 c=sqlite3.connect(DB,timeout=15);c.row_factory=sqlite3.Row
 c.execute('''CREATE TABLE IF NOT EXISTS inspections(id INTEGER PRIMARY KEY AUTOINCREMENT,filename TEXT NOT NULL,content_type TEXT NOT NULL,sha256 TEXT UNIQUE NOT NULL,size INTEGER NOT NULL,width INTEGER NOT NULL,height INTEGER NOT NULL,product TEXT NOT NULL,batch TEXT NOT NULL,line TEXT NOT NULL,reference_id INTEGER,result TEXT NOT NULL,score REAL,confidence REAL,uncertainty TEXT NOT NULL,model_version TEXT NOT NULL,status TEXT NOT NULL,creator TEXT NOT NULL,created TEXT NOT NULL,content BLOB NOT NULL,deleted INTEGER NOT NULL DEFAULT 0)''')
 c.execute('''CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY AUTOINCREMENT,inspection_id INTEGER NOT NULL,actor TEXT NOT NULL,decision TEXT NOT NULL,note TEXT NOT NULL,created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')
 c.execute('''CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT,actor TEXT NOT NULL,event TEXT NOT NULL,inspection_id INTEGER,created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')
 columns={x[1] for x in c.execute('PRAGMA table_info(inspections)')}
 if 'evidence_json' not in columns:c.execute("ALTER TABLE inspections ADD COLUMN evidence_json TEXT NOT NULL DEFAULT '{}'")
 c.commit();return c
connect().close();security_event=install_security(app,DB,BASE)

def audit(actor,event,item=None):
 with connect() as c:c.execute('INSERT INTO audit(actor,event,inspection_id) VALUES(?,?,?)',(actor,event,item));c.commit()
def decode(raw):
 if raw.startswith(b'\x89PNG\r\n\x1a\n'):kind='image/png'
 elif raw.startswith(b'\xff\xd8\xff'):kind='image/jpeg'
 else:raise HTTPException(415,'Only signature-valid PNG and JPEG images are supported')
 try:p=fitz.Pixmap(raw)
 except Exception:raise HTTPException(422,'Image cannot be decoded safely')
 if p.width<16 or p.height<16 or p.width>MAX_DIM or p.height>MAX_DIM:raise HTTPException(422,'Image dimensions must be between 16 and 6000 pixels')
 return kind,p.width,p.height,{'samples':bytes(p.samples),'channels':p.n}
def compare(candidate,reference,include_mask=False):
 width,height=candidate['width'],candidate['height'];cs,rs=candidate['pixels']['samples'],reference['pixels']['samples'];cn,rn=candidate['pixels']['channels'],reference['pixels']['channels']
 def gray(samples,channels,index):
  return samples[index] if channels<3 else (samples[index]+samples[index+1]+samples[index+2])/3
 step=max(4,min(width,height)//80);best=None;max_shift=min(MAX_SHIFT,min(width,height)//20);shifts=range(-max_shift,max_shift+1,2) if max_shift else (0,)
 for dy in shifts:
  for dx in shifts:
   pairs=[]
   for y in range(max(0,-dy),min(height,height-dy),step):
    for x in range(max(0,-dx),min(width,width-dx),step):pairs.append((gray(cs,cn,(y*width+x)*cn),gray(rs,rn,((y+dy)*width+x+dx)*rn)))
   cm=sum(x[0] for x in pairs)/len(pairs);rm=sum(x[1] for x in pairs)/len(pairs);cost=sum(abs((a-cm)-(b-rm)) for a,b in pairs)/len(pairs)
   if best is None or cost<best[0]:best=(cost,dx,dy)
 registration_error,dx,dy=best;x0,x1=max(0,-dx),min(width,width-dx);y0,y1=max(0,-dy),min(height,height-dy);count=(x1-x0)*(y1-y0)
 sums_c=[0.,0.,0.];sums_r=[0.,0.,0.];squares_c=[0.,0.,0.];squares_r=[0.,0.,0.]
 for y in range(y0,y1):
  for x in range(x0,x1):
   ci=(y*width+x)*cn;ri=((y+dy)*width+x+dx)*rn
   for channel in range(3):
    cv=cs[ci+channel] if cn>=3 else cs[ci];rv=rs[ri+channel] if rn>=3 else rs[ri];sums_c[channel]+=cv;sums_r[channel]+=rv;squares_c[channel]+=cv*cv;squares_r[channel]+=rv*rv
 means_c=[x/count for x in sums_c];means_r=[x/count for x in sums_r];std_c=[math.sqrt(max(0,squares_c[i]/count-means_c[i]**2)) for i in range(3)];std_r=[math.sqrt(max(0,squares_r[i]/count-means_r[i]**2)) for i in range(3)]
 mask=bytearray(width*height) if include_mask else None;changed=0;bbox=[width,height,-1,-1]
 for y in range(y0,y1):
  for x in range(x0,x1):
   ci=(y*width+x)*cn;ri=((y+dy)*width+x+dx)*rn;difference=0
   for channel in range(3):
    cv=cs[ci+channel] if cn>=3 else cs[ci];rv=rs[ri+channel] if rn>=3 else rs[ri];scale=std_r[channel]/std_c[channel] if std_c[channel]>=5 and std_r[channel]>=5 else 1;adjusted=(cv-means_c[channel])*scale+means_r[channel];difference=max(difference,abs(adjusted-rv))
   if difference>PIXEL_THRESHOLD:
    changed+=1;bbox=[min(bbox[0],x),min(bbox[1],y),max(bbox[2],x),max(bbox[3],y)]
    if mask is not None:mask[y*width+x]=255
 area=100*changed/count;registration_ok=registration_error<=20;result='needs_investigation' if not registration_ok or area>=AREA_THRESHOLD_PCT else 'within_reference'
 evidence={'method':'registered localized illumination-normalized pixel difference','registration_dx':dx,'registration_dy':dy,'registration_error':round(registration_error,3),'registration_ok':registration_ok,'changed_pixels':changed,'compared_pixels':count,'changed_area_pct':round(area,4),'pixel_difference_threshold':PIXEL_THRESHOLD,'area_threshold_pct':AREA_THRESHOLD_PCT,'bounding_box':bbox if changed else None,'human_review_required':True}
 pgm=(f'P5\n{width} {height}\n255\n'.encode()+bytes(mask)) if mask is not None else None
 return result,round(max(0,100-area),2),evidence,pgm
def row_dict(row):
 d=dict(row);d.pop('content',None);d['is_reference']=d['reference_id'] is None
 if 'evidence_json' in d:
  try:d['evidence']=json.loads(d.pop('evidence_json'))
  except json.JSONDecodeError:d['evidence']={}
 return d

@app.get('/',response_class=HTMLResponse)
def page():return (BASE/'static/index.html').read_text()
@app.get('/api/health')
def health():return {'status':'healthy','service':'qualityvision','model':MODEL}
@app.get('/api/inspections')
def inspections(product:str='',status:str=''):
 query='SELECT * FROM inspections WHERE deleted=0';args=[]
 if product:query+=' AND product=?';args.append(product)
 if status:query+=' AND status=?';args.append(status)
 with connect() as c:return [row_dict(x) for x in c.execute(query+' ORDER BY id DESC',args)]
@app.post('/api/inspections')
async def upload(request:Request,image:UploadFile=File(...),product:str=Form(...),batch:str=Form(...),line:str=Form(...),reference_id:int|None=Form(None)):
 require_roles(request,'admin','operator','uploader');raw=await image.read(MAX_BYTES+1)
 if len(raw)>MAX_BYTES:raise HTTPException(413,'Maximum image size is 5 MB')
 if not raw:raise HTTPException(422,'Image is empty')
 mime,width,height,pixels=decode(raw);name=Path(image.filename or 'inspection').name;digest=hashlib.sha256(raw).hexdigest()
 product=product.strip()[:120];batch=batch.strip()[:120];line=line.strip()[:120]
 if not all((product,batch,line)):raise HTTPException(422,'Product, batch and line are required')
 result='reference_baseline';score=None;confidence=None;uncertainty='Reference baseline for a localized comparison heuristic; no trained-model or automated defect claim.';evidence={'method':'reference baseline','human_review_required':True}
 with connect() as c:
  reference=None
  if reference_id:
   reference=c.execute('SELECT * FROM inspections WHERE id=? AND deleted=0',(reference_id,)).fetchone()
   if not reference:raise HTTPException(422,'Reference inspection not found')
   if reference['product'].casefold()!=product.casefold():raise HTTPException(422,'Reference product does not match inspection product')
   if reference['width']!=width or reference['height']!=height:raise HTTPException(422,'Inspection dimensions must match the reference image')
   _,_,_,ref_pixels=decode(reference['content']);result,score,evidence,_=compare({'width':width,'height':height,'pixels':pixels},{'width':width,'height':height,'pixels':ref_pixels});uncertainty='Localized registered comparison heuristic; human review remains mandatory and industrial defect accuracy is not validated.'
  try:
   cur=c.execute('''INSERT INTO inspections(filename,content_type,sha256,size,width,height,product,batch,line,reference_id,result,score,confidence,uncertainty,model_version,status,creator,created,content,evidence_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',(name,mime,digest,len(raw),width,height,product,batch,line,reference_id,result,score,confidence,uncertainty,MODEL,'pending',request.state.user,datetime.now(timezone.utc).isoformat(),raw,json.dumps(evidence,sort_keys=True)));item=cur.lastrowid;c.commit()
  except sqlite3.IntegrityError:raise HTTPException(409,'This exact image was already uploaded')
 audit(request.state.user,'uploaded and analyzed',item);security_event(request.state.user,'quality inspection upload');
 with connect() as c:return row_dict(c.execute('SELECT * FROM inspections WHERE id=?',(item,)).fetchone())
@app.get('/api/inspections/{item}')
def detail(item:int):
 with connect() as c:
  row=c.execute('SELECT * FROM inspections WHERE id=? AND deleted=0',(item,)).fetchone()
  if not row:raise HTTPException(404,'Inspection not found')
  reviews=[dict(x) for x in c.execute('SELECT actor,decision,note,created FROM reviews WHERE inspection_id=? ORDER BY id',(item,))]
 return {'inspection':row_dict(row),'reviews':reviews}
@app.get('/api/inspections/{item}/image')
def original(item:int):
 with connect() as c:row=c.execute('SELECT filename,content_type,sha256,content FROM inspections WHERE id=? AND deleted=0',(item,)).fetchone()
 if not row:raise HTTPException(404,'Inspection not found')
 return Response(row['content'],media_type=row['content_type'],headers={'X-Content-SHA256':row['sha256'],'Content-Disposition':f'inline; filename="{Path(row["filename"]).name}"'})
@app.get('/api/inspections/{item}/evidence.pgm')
def evidence_mask(item:int):
 with connect() as c:
  row=c.execute('SELECT * FROM inspections WHERE id=? AND deleted=0',(item,)).fetchone()
  if not row:raise HTTPException(404,'Inspection not found')
  if not row['reference_id']:raise HTTPException(409,'Reference baselines do not have a difference mask')
  reference=c.execute('SELECT * FROM inspections WHERE id=? AND deleted=0',(row['reference_id'],)).fetchone()
  if not reference:raise HTTPException(409,'Reference inspection is unavailable')
 _,width,height,pixels=decode(row['content']);_,_,_,ref_pixels=decode(reference['content']);_,_,_,mask=compare({'width':width,'height':height,'pixels':pixels},{'width':width,'height':height,'pixels':ref_pixels},True)
 return Response(mask,media_type='image/x-portable-graymap',headers={'Content-Disposition':f'inline; filename="inspection-{item}-evidence.pgm"'})
class Decision(BaseModel):
 decision:str
 note:str=Field(min_length=3,max_length=500)
@app.post('/api/inspections/{item}/review')
def review(item:int,data:Decision,request:Request):
 require_roles(request,'admin','reviewer')
 if data.decision not in ('accepted','rejected','needs_investigation'):raise HTTPException(422,'Invalid review decision')
 with connect() as c:
  c.execute('BEGIN IMMEDIATE');row=c.execute('SELECT * FROM inspections WHERE id=? AND deleted=0',(item,)).fetchone()
  if not row:raise HTTPException(404,'Inspection not found')
  if row['status']!='pending':raise HTTPException(409,'Inspection has already been reviewed')
  if row['creator']==request.state.user:raise HTTPException(403,'Maker-checker separation: inspection creator cannot review it')
  changed=c.execute('UPDATE inspections SET status=? WHERE id=? AND status="pending"',(data.decision,item))
  if changed.rowcount!=1:raise HTTPException(409,'Inspection was reviewed concurrently')
  c.execute('INSERT INTO reviews(inspection_id,actor,decision,note) VALUES(?,?,?,?)',(item,request.state.user,data.decision,data.note));c.commit()
 audit(request.state.user,'reviewed '+data.decision,item);return {'id':item,'status':data.decision}
@app.get('/api/audit')
def history(request:Request):
 require_roles(request,'admin','reviewer')
 with connect() as c:return [dict(x) for x in c.execute('SELECT * FROM audit ORDER BY id DESC LIMIT 200')]
@app.get('/api/export.csv')
def export_csv():
 with connect() as c:rows=[row_dict(x) for x in c.execute('SELECT * FROM inspections WHERE deleted=0 ORDER BY id')]
 out=io.StringIO();fields=['id','filename','sha256','product','batch','line','reference_id','result','score','confidence','uncertainty','model_version','status','creator','created'];w=csv.DictWriter(out,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(neutralize_csv_dict(row) for row in rows)
 return StreamingResponse(iter([out.getvalue()]),media_type='text/csv',headers={'Content-Disposition':'attachment; filename="quality-inspections.csv"'})
