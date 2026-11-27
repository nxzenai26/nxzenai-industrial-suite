from pathlib import Path
import hashlib, math, os, re, sqlite3, sys, unicodedata
from datetime import datetime, timezone
import fitz
from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE=Path(__file__).resolve().parent;sys.path.insert(0,str(BASE.parent))
from shared.auth import install_security,require_roles
DB=Path(os.environ.get('APP_DB',BASE/'knowledge.db'));MAX_BYTES=3_000_000;MAX_PAGES=30;INDEX_VERSION='lexical-document-bm25/2.1'
app=FastAPI(title='NxZenAI Industrial Knowledge Assistant',version='1.0.0');app.mount('/static',StaticFiles(directory=BASE/'static'),name='static')

def connect():
 c=sqlite3.connect(DB,timeout=15);c.row_factory=sqlite3.Row
 c.execute('''CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,filename TEXT NOT NULL,content_type TEXT NOT NULL,sha256 TEXT UNIQUE NOT NULL,size INTEGER NOT NULL,pages INTEGER NOT NULL,status TEXT NOT NULL,creator TEXT NOT NULL,created TEXT NOT NULL,content BLOB NOT NULL,deleted INTEGER NOT NULL DEFAULT 0,index_version TEXT NOT NULL)''')
 c.execute('''CREATE TABLE IF NOT EXISTS chunks(id INTEGER PRIMARY KEY AUTOINCREMENT,document_id INTEGER NOT NULL,ordinal INTEGER NOT NULL,page INTEGER,section TEXT NOT NULL,text TEXT NOT NULL,search_text TEXT NOT NULL)''')
 c.execute('''CREATE TABLE IF NOT EXISTS queries(id INTEGER PRIMARY KEY AUTOINCREMENT,actor TEXT NOT NULL,question TEXT NOT NULL,supported INTEGER NOT NULL,document_ids TEXT NOT NULL,created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')
 c.execute('''CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT,actor TEXT NOT NULL,event TEXT NOT NULL,document_id INTEGER,created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''');c.commit();return c
connect().close();security_event=install_security(app,DB,BASE)
def audit(actor,event,item=None):
 with connect() as c:c.execute('INSERT INTO audit(actor,event,document_id) VALUES(?,?,?)',(actor,event,item));c.commit()
STOPWORDS={'a','after','an','and','are','can','do','does','for','from','handle','handled','how','i','in','is','it','may','of','on','should','that','the','this','to','under','use','used','was','what','when','where','which','who','with','without'}
SYNONYMS={'alarms':'alarm','alerts':'alarm','warning':'alarm','warnings':'alarm','alarm':'alarm','recurring':'repeat','repeated':'repeat','repeat':'repeat','repair':'maintenance','repairs':'maintenance','maintain':'maintenance','maintenance':'maintenance','loto':'lockout','authorised':'authorized','authorization':'authorized','authorisation':'authorized','stopped':'stop','stopping':'stop','stops':'stop','safely':'safe','reconciled':'reconcile','reconciliation':'reconcile','recalculation':'reconcile','observation':'reading','observations':'reading','values':'reading','value':'reading','old':'backdated','late':'backdated','quarantined':'quarantine','held':'quarantine','hold':'quarantine','parts':'material','part':'material','batch':'material','invoice':'invoice','bill':'invoice','approve':'release','approved':'release','clear':'release','cleared':'release','deviation':'deviate','deviates':'deviate','deviating':'deviate','notify':'notify','notification':'notify','inform':'notify','report':'notify','check':'verify','checked':'verify','inspection':'verify','inspect':'verify'}
def terms(text):
 text=unicodedata.normalize('NFKC',text).casefold().replace('lock-out','lockout').replace('tag-out','tagout')
 output=[]
 for token in re.findall(r'[a-z0-9]+',text):
  if len(token)<2 or token in STOPWORDS:continue
  if token not in SYNONYMS and len(token)>4 and token.endswith('s') and not token.endswith('ss'):token=token[:-1]
  output.append(SYNONYMS.get(token,token))
 return output
def extract(raw,name):
 if name.lower().endswith('.pdf'):
  if not raw.startswith(b'%PDF'):raise HTTPException(415,'PDF signature is invalid')
  try:
   doc=fitz.open(stream=raw,filetype='pdf')
   if len(doc)>MAX_PAGES:raise HTTPException(422,'PDF is limited to 30 pages')
   pages=[p.get_text().strip() for p in doc];doc.close()
  except HTTPException:raise
  except Exception:raise HTTPException(422,'PDF cannot be parsed safely')
  if not any(pages):raise HTTPException(422,'No extractable PDF text; OCR is not enabled for this module')
  return pages,'application/pdf'
 if name.lower().endswith('.txt'):
  if b'\x00' in raw:raise HTTPException(415,'TXT file contains binary data')
  try:text=raw.decode('utf-8')
  except UnicodeDecodeError:raise HTTPException(422,'TXT must be valid UTF-8')
  if not text.strip():raise HTTPException(422,'Document contains no text')
  return [text],'text/plain'
 raise HTTPException(415,'Only PDF and UTF-8 TXT are supported')
def chunks(pages):
 output=[];ordinal=0
 for page_no,page in enumerate(pages,1):
  section=f'Page {page_no}'
  for paragraph in re.split(r'\n\s*\n|(?<=\.)\s+(?=[A-Z])',page):
   paragraph=' '.join(paragraph.split())
   if not paragraph:continue
   if len(paragraph)>1600:
    pieces=[paragraph[i:i+1200] for i in range(0,len(paragraph),1200)]
   else:pieces=[paragraph]
   for piece in pieces:
    ordinal+=1;output.append((ordinal,page_no,section,piece,' '.join(terms(piece))))
  if ordinal>500:raise HTTPException(422,'Document produced too many index chunks')
 return output
def index_document(connection,item,pages):
 connection.execute('DELETE FROM chunks WHERE document_id=?',(item,));connection.executemany('INSERT INTO chunks(document_id,ordinal,page,section,text,search_text) VALUES(?,?,?,?,?,?)',[(item,*x) for x in chunks(pages)])
def public(row):d=dict(row);d.pop('content',None);return d

@app.get('/',response_class=HTMLResponse)
def page():return (BASE/'static/index.html').read_text()
@app.get('/api/health')
def health():return {'status':'healthy','service':'knowledge-assistant','retrieval':INDEX_VERSION,'generation':'extractive-only'}
@app.get('/api/documents')
def documents(search:str=''):
 q='SELECT * FROM documents WHERE deleted=0';args=[]
 if search:q+=' AND (title LIKE ? OR filename LIKE ?)';args += [f'%{search}%',f'%{search}%']
 with connect() as c:return [public(x) for x in c.execute(q+' ORDER BY id DESC',args)]
@app.post('/api/documents')
async def upload(request:Request,file:UploadFile=File(...),title:str=Form(...)):
 require_roles(request,'admin','operator','uploader');name=Path(file.filename or 'document').name;raw=await file.read(MAX_BYTES+1)
 if len(raw)>MAX_BYTES:raise HTTPException(413,'Maximum document size is 3 MB')
 pages,mime=extract(raw,name);digest=hashlib.sha256(raw).hexdigest();title=title.strip()[:160]
 if not title:raise HTTPException(422,'Title is required')
 with connect() as c:
  try:
   c.execute('BEGIN IMMEDIATE');cur=c.execute('INSERT INTO documents(title,filename,content_type,sha256,size,pages,status,creator,created,content,index_version) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(title,name,mime,digest,len(raw),len(pages),'indexed',request.state.user,datetime.now(timezone.utc).isoformat(),raw,INDEX_VERSION));item=cur.lastrowid;index_document(c,item,pages);c.commit()
  except sqlite3.IntegrityError:raise HTTPException(409,'This exact document was already uploaded')
 audit(request.state.user,'uploaded and indexed',item);security_event(request.state.user,'knowledge document upload');return {'id':item,'status':'indexed','chunks':len(chunks(pages)),'sha256':digest,'pages':len(pages)}
@app.get('/api/documents/{item}')
def detail(item:int):
 with connect() as c:
  row=c.execute('SELECT * FROM documents WHERE id=? AND deleted=0',(item,)).fetchone()
  if not row:raise HTTPException(404,'Document not found')
  count=c.execute('SELECT COUNT(*) FROM chunks WHERE document_id=?',(item,)).fetchone()[0]
 return {**public(row),'chunks':count}
@app.get('/api/documents/{item}/original')
def original(item:int):
 with connect() as c:row=c.execute('SELECT filename,content_type,sha256,content FROM documents WHERE id=? AND deleted=0',(item,)).fetchone()
 if not row:raise HTTPException(404,'Document not found')
 return Response(row['content'],media_type=row['content_type'],headers={'X-Content-SHA256':row['sha256'],'Content-Disposition':f'inline; filename="{Path(row["filename"]).name}"'})
@app.post('/api/documents/{item}/reindex')
def reindex(item:int,request:Request):
 require_roles(request,'admin','operator')
 with connect() as c:
  row=c.execute('SELECT * FROM documents WHERE id=? AND deleted=0',(item,)).fetchone()
  if not row:raise HTTPException(404,'Document not found')
  pages,_=extract(row['content'],row['filename']);c.execute('BEGIN IMMEDIATE');index_document(c,item,pages);c.execute('UPDATE documents SET status="indexed",index_version=? WHERE id=?',(INDEX_VERSION,item));c.commit()
 audit(request.state.user,'reindexed',item);return {'id':item,'status':'indexed'}
@app.delete('/api/documents/{item}')
def delete(item:int,request:Request):
 require_roles(request,'admin')
 with connect() as c:
  c.execute('BEGIN IMMEDIATE');changed=c.execute('UPDATE documents SET deleted=1,status="deleted" WHERE id=? AND deleted=0',(item,))
  if changed.rowcount!=1:raise HTTPException(404,'Document not found')
  c.execute('DELETE FROM chunks WHERE document_id=?',(item,));c.commit()
 audit(request.state.user,'soft-deleted and deindexed',item);return {'id':item,'status':'deleted'}
class Question(BaseModel):question:str=Field(min_length=3,max_length=500)
def retrieve(question,limit=5):
 query=set(terms(question))
 if not query:return []
 with connect() as c:rows=[dict(x) for x in c.execute('''SELECT c.*,d.title,d.filename FROM chunks c JOIN documents d ON d.id=c.document_id WHERE d.deleted=0 AND d.status='indexed' ORDER BY c.document_id,c.ordinal''')]
 if not rows:return []
 token_rows=[terms(row['text']) for row in rows];count=len(rows);avg_len=sum(map(len,token_rows))/count
 frequency={term:sum(term in set(words) for words in token_rows) for term in query}
 idf={term:math.log(1+(count-frequency[term]+.5)/(frequency[term]+.5)) for term in query};total_weight=sum(idf.values()) or 1;ranked=[]
 for index,row in enumerate(rows):
  neighbours=[index]
  if index and rows[index-1]['document_id']==row['document_id'] and rows[index-1]['page']==row['page']:neighbours.insert(0,index-1)
  if index+1<count and rows[index+1]['document_id']==row['document_id'] and rows[index+1]['page']==row['page']:neighbours.append(index+1)
  words=[]
  for neighbour in neighbours:words.extend(token_rows[neighbour])
  counts={term:words.count(term) for term in query};matched={term for term,value in counts.items() if value}
  if not matched:continue
  length=max(1,len(words));score=0
  for term in query:
   tf=counts[term]
   if tf:score+=idf[term]*(tf*2.2)/(tf+1.2*(.25+.75*length/max(1,avg_len*len(neighbours))))
  coverage=sum(idf[term] for term in matched)/total_weight;passage=' '.join(rows[neighbour]['text'] for neighbour in neighbours);document_terms=set(term for position,words_in_row in enumerate(token_rows) if rows[position]['document_id']==row['document_id'] for term in words_in_row);document_matched=query&document_terms;document_coverage=sum(idf[term] for term in document_matched)/total_weight
  ranked.append({**row,'passage':passage,'score':round(score,3),'coverage':round(coverage,3),'document_coverage':round(document_coverage,3),'matched_terms':sorted(matched)})
 ranked.sort(key=lambda x:(x['document_coverage'],x['score'],x['coverage'],len(x['matched_terms']),-x['document_id'],-x['ordinal']),reverse=True)
 if not ranked:return []
 best_document=ranked[0]['document_id'];return [x for x in ranked if x['document_id']==best_document][:limit]
@app.get('/api/search')
def search(q:str=Query(min_length=2,max_length=300)):return retrieve(q)
@app.post('/api/ask')
def ask(data:Question,request:Request):
 hits=retrieve(data.question);supported=bool(hits and hits[0]['document_coverage']>=0.52 and len(hits[0]['matched_terms'])>=2)
 if supported:
  citations=[{'chunk_id':x['id'],'document_id':x['document_id'],'title':x['title'],'filename':x['filename'],'page':x['page'],'section':x['section'],'passage':x['passage'],'score':x['score'],'coverage':x['coverage'],'document_coverage':x['document_coverage'],'matched_terms':x['matched_terms']} for x in hits[:3]]
  answer='Evidence found: '+citations[0]['passage']
 else:citations=[];answer='Insufficient evidence in the indexed knowledge library. No answer was generated.'
 with connect() as c:c.execute('INSERT INTO queries(actor,question,supported,document_ids) VALUES(?,?,?,?)',(request.state.user,data.question,int(supported),','.join(str(x['document_id']) for x in citations)));c.commit()
 audit(request.state.user,'asked supported question' if supported else 'asked unsupported question');return {'supported':supported,'answer':answer,'citations':citations,'method':'document-aware BM25 lexical retrieval with extractive evidence; no LLM generation'}
@app.get('/api/chunks/{item}')
def passage(item:int):
 with connect() as c:row=c.execute('''SELECT c.*,d.title FROM chunks c JOIN documents d ON d.id=c.document_id WHERE c.id=? AND d.deleted=0''',(item,)).fetchone()
 if not row:raise HTTPException(404,'Passage not found')
 return dict(row)
@app.get('/api/queries')
def query_history(request:Request):
 require_roles(request,'admin','reviewer')
 with connect() as c:return [dict(x) for x in c.execute('SELECT * FROM queries ORDER BY id DESC LIMIT 100')]
@app.get('/api/audit')
def audit_history(request:Request):
 require_roles(request,'admin','reviewer')
 with connect() as c:return [dict(x) for x in c.execute('SELECT * FROM audit ORDER BY id DESC LIMIT 200')]
