from pathlib import Path
import csv, hashlib, io, os, sqlite3, sys
from datetime import datetime, timezone
import fitz
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE=Path(__file__).resolve().parent;sys.path.insert(0,str(BASE.parent))
from shared.auth import install_security,require_roles
from shared.csv_security import neutralize_csv_dict
DB=Path(os.environ.get('APP_DB',BASE/'qualityvision.db'))
MODEL='reference-pixel-comparison/1.0';MAX_BYTES=5_000_000;MAX_DIM=6000
app=FastAPI(title='NxZenAI QualityVision',version='1.0.0');app.mount('/static',StaticFiles(directory=BASE/'static'),name='static')

def connect():
 c=sqlite3.connect(DB,timeout=15);c.row_factory=sqlite3.Row
 c.execute('''CREATE TABLE IF NOT EXISTS inspections(id INTEGER PRIMARY KEY AUTOINCREMENT,filename TEXT NOT NULL,content_type TEXT NOT NULL,sha256 TEXT UNIQUE NOT NULL,size INTEGER NOT NULL,width INTEGER NOT NULL,height INTEGER NOT NULL,product TEXT NOT NULL,batch TEXT NOT NULL,line TEXT NOT NULL,reference_id INTEGER,result TEXT NOT NULL,score REAL,confidence REAL,uncertainty TEXT NOT NULL,model_version TEXT NOT NULL,status TEXT NOT NULL,creator TEXT NOT NULL,created TEXT NOT NULL,content BLOB NOT NULL,deleted INTEGER NOT NULL DEFAULT 0)''')
 c.execute('''CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY AUTOINCREMENT,inspection_id INTEGER NOT NULL,actor TEXT NOT NULL,decision TEXT NOT NULL,note TEXT NOT NULL,created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')
 c.execute('''CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT,actor TEXT NOT NULL,event TEXT NOT NULL,inspection_id INTEGER,created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''');c.commit();return c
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
 samples=bytes(p.samples);channels=p.n
 if channels<3:gray=samples[::channels];vector=(sum(gray)/len(gray),)*3
 else:
  count=p.width*p.height;vector=tuple(sum(samples[i::channels])/count for i in range(3))
 return kind,p.width,p.height,vector
def row_dict(row):
 d=dict(row);d.pop('content',None);d['is_reference']=d['reference_id'] is None;return d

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
 mime,width,height,vector=decode(raw);name=Path(image.filename or 'inspection').name;digest=hashlib.sha256(raw).hexdigest()
 product=product.strip()[:120];batch=batch.strip()[:120];line=line.strip()[:120]
 if not all((product,batch,line)):raise HTTPException(422,'Product, batch and line are required')
 result='reference_baseline';score=None;confidence=None;uncertainty='Reference baseline; no automated defect claim.'
 with connect() as c:
  reference=None
  if reference_id:
   reference=c.execute('SELECT * FROM inspections WHERE id=? AND deleted=0',(reference_id,)).fetchone()
   if not reference:raise HTTPException(422,'Reference inspection not found')
   if reference['product'].casefold()!=product.casefold():raise HTTPException(422,'Reference product does not match inspection product')
   if reference['width']!=width or reference['height']!=height:raise HTTPException(422,'Inspection dimensions must match the reference image')
   _,_,_,ref_vector=decode(reference['content']);distance=sum(abs(a-b) for a,b in zip(vector,ref_vector))/(3*255);score=round(max(0,100*(1-distance)),2)
   result='within_reference' if score>=85 else 'needs_investigation';confidence=round(min(99,50+abs(score-85)*2),1);uncertainty='Demonstration color-statistic similarity; lighting and alignment can dominate the score.'
  try:
   cur=c.execute('''INSERT INTO inspections(filename,content_type,sha256,size,width,height,product,batch,line,reference_id,result,score,confidence,uncertainty,model_version,status,creator,created,content) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',(name,mime,digest,len(raw),width,height,product,batch,line,reference_id,result,score,confidence,uncertainty,MODEL,'pending',request.state.user,datetime.now(timezone.utc).isoformat(),raw));item=cur.lastrowid;c.commit()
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
