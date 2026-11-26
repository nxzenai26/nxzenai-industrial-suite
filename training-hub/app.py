from pathlib import Path
import csv,io,os,sqlite3,sys
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import HTMLResponse,StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
BASE=Path(__file__).resolve().parent;sys.path.insert(0,str(BASE.parent))
from shared.auth import install_security,require_roles
from shared.csv_security import neutralize_csv_row
DB=Path(os.environ.get('APP_DB',BASE/'training.db'));STUDIO_URL=os.environ.get('NXZENAI_STUDIO_URL','').strip();ROLES=('admin','trainer','learner')
app=FastAPI(title='NxZenAI Industrial Training Hub',version='1.0.0');app.mount('/static',StaticFiles(directory=BASE/'static'),name='static')
PATHWAYS=[('procurement','Procurement automation'),('manufacturing','Manufacturing analytics'),('inventory','Inventory planning'),('vision','Computer vision inspection'),('knowledge','Industrial knowledge retrieval'),('maintenance','Predictive maintenance'),('energy','Energy analysis')]
def connect():
 c=sqlite3.connect(DB,timeout=20);c.row_factory=sqlite3.Row
 c.execute('CREATE TABLE IF NOT EXISTS pathways(id INTEGER PRIMARY KEY AUTOINCREMENT,code TEXT UNIQUE NOT NULL,title TEXT NOT NULL,description TEXT NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS exercises(id INTEGER PRIMARY KEY AUTOINCREMENT,pathway_id INTEGER NOT NULL,title TEXT NOT NULL,instructions TEXT NOT NULL,dataset_name TEXT NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS assignments(id INTEGER PRIMARY KEY AUTOINCREMENT,exercise_id INTEGER NOT NULL,learner TEXT NOT NULL,assigned_by TEXT NOT NULL,status TEXT NOT NULL DEFAULT "assigned",created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,UNIQUE(exercise_id,learner))')
 c.execute('CREATE TABLE IF NOT EXISTS submissions(id INTEGER PRIMARY KEY AUTOINCREMENT,assignment_id INTEGER UNIQUE NOT NULL,learner TEXT NOT NULL,evidence TEXT NOT NULL,status TEXT NOT NULL DEFAULT "submitted",created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)')
 c.execute('CREATE TABLE IF NOT EXISTS assessments(id INTEGER PRIMARY KEY AUTOINCREMENT,submission_id INTEGER UNIQUE NOT NULL,trainer TEXT NOT NULL,decision TEXT NOT NULL,feedback TEXT NOT NULL,created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)')
 c.execute('CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT,actor TEXT NOT NULL,event TEXT NOT NULL,entity TEXT NOT NULL,entity_id INTEGER,created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)')
 for code,title in PATHWAYS:
  c.execute('INSERT OR IGNORE INTO pathways(code,title,description) VALUES(?,?,?)',(code,title,f'Practical local-pilot pathway for {title.lower()} using synthetic evidence.'))
  pid=c.execute('SELECT id FROM pathways WHERE code=?',(code,)).fetchone()[0]
  if not c.execute('SELECT 1 FROM exercises WHERE pathway_id=?',(pid,)).fetchone():c.execute('INSERT INTO exercises(pathway_id,title,instructions,dataset_name) VALUES(?,?,?,?)',(pid,f'{title} evidence exercise',f'Use the supplied synthetic dataset to complete a traceable {title.lower()} analysis. Submit findings, assumptions, validation checks and limitations. External NxZenAI Studio access is not required for local completion.',f'{code}-synthetic.csv'))
 c.commit();return c
connect().close();security_event=install_security(app,DB,BASE,ROLES)
def audit(actor,event,entity,item=None):
 with connect() as c:c.execute('INSERT INTO audit(actor,event,entity,entity_id) VALUES(?,?,?,?)',(actor,event,entity,item));c.commit()
@app.get('/',response_class=HTMLResponse)
def page():return (BASE/'static/index.html').read_text()
@app.get('/api/health')
def health():return {'status':'healthy','service':'training-hub','studio_sync':False,'studio_configured':bool(STUDIO_URL)}
@app.get('/api/studio')
def studio():return {'configured':bool(STUDIO_URL),'launch_url':STUDIO_URL or None,'sso':False,'progress_sync':False,'message':'External Studio launch only; local completions are not synchronized.' if STUDIO_URL else 'Studio launch URL is not configured; all assignments and progress are local.'}
@app.get('/api/pathways')
def pathways():
 with connect() as c:return [dict(x) for x in c.execute('''SELECT p.*,COUNT(e.id) exercises FROM pathways p LEFT JOIN exercises e ON e.pathway_id=p.id GROUP BY p.id ORDER BY p.id''')]
@app.get('/api/exercises')
def exercises():
 with connect() as c:return [dict(x) for x in c.execute('''SELECT e.*,p.code pathway_code,p.title pathway_title FROM exercises e JOIN pathways p ON p.id=e.pathway_id ORDER BY e.id''')]
@app.get('/api/exercises/{item}/dataset.csv')
def dataset(item:int):
 with connect() as c:row=c.execute('''SELECT e.*,p.code FROM exercises e JOIN pathways p ON p.id=e.pathway_id WHERE e.id=?''',(item,)).fetchone()
 if not row:raise HTTPException(404,'Exercise not found')
 out=io.StringIO();w=csv.writer(out);w.writerow(['record_id','metric','value','label']);w.writerows(neutralize_csv_row(values) for values in [[1,row['code']+'_metric',10,'synthetic_normal'],[2,row['code']+'_metric',25,'synthetic_review']]);return StreamingResponse(iter([out.getvalue()]),media_type='text/csv',headers={'Content-Disposition':f'attachment; filename="{row["dataset_name"]}"'})
class Assignment(BaseModel):exercise_id:int;learner:str=Field(min_length=3,max_length=80,pattern=r'^[A-Za-z0-9_.-]+$')
@app.post('/api/assignments')
def assign(data:Assignment,request:Request):
 require_roles(request,'admin','trainer')
 with connect() as c:
  user=c.execute('SELECT role FROM local_users WHERE username=?',(data.learner,)).fetchone()
  if not user or user[0]!='learner':raise HTTPException(422,'Learner account not found')
  if not c.execute('SELECT 1 FROM exercises WHERE id=?',(data.exercise_id,)).fetchone():raise HTTPException(404,'Exercise not found')
  try:cur=c.execute('INSERT INTO assignments(exercise_id,learner,assigned_by) VALUES(?,?,?)',(data.exercise_id,data.learner,request.state.user));item=cur.lastrowid;c.commit()
  except sqlite3.IntegrityError:raise HTTPException(409,'Exercise is already assigned to this learner')
 audit(request.state.user,'assigned','assignment',item);return {'id':item,'status':'assigned'}
@app.get('/api/assignments')
def assignments(request:Request):
 where='WHERE a.learner=?' if request.state.role=='learner' else '';args=(request.state.user,) if where else ()
 with connect() as c:return [dict(x) for x in c.execute(f'''SELECT a.*,e.title exercise_title,e.instructions,e.dataset_name,p.title pathway_title,s.id submission_id,s.status submission_status FROM assignments a JOIN exercises e ON e.id=a.exercise_id JOIN pathways p ON p.id=e.pathway_id LEFT JOIN submissions s ON s.assignment_id=a.id {where} ORDER BY a.id DESC''',args)]
class Submission(BaseModel):evidence:str=Field(min_length=20,max_length=5000)
@app.post('/api/assignments/{item}/submit')
def submit(item:int,data:Submission,request:Request):
 require_roles(request,'learner')
 with connect() as c:
  assignment=c.execute('SELECT * FROM assignments WHERE id=? AND learner=?',(item,request.state.user)).fetchone()
  if not assignment:raise HTTPException(404,'Assigned exercise not found')
  try:
   c.execute('BEGIN IMMEDIATE');cur=c.execute('INSERT INTO submissions(assignment_id,learner,evidence) VALUES(?,?,?)',(item,request.state.user,data.evidence));submission=cur.lastrowid;c.execute('UPDATE assignments SET status="submitted" WHERE id=?',(item,));c.commit()
  except sqlite3.IntegrityError:raise HTTPException(409,'Evidence was already submitted for this assignment')
 audit(request.state.user,'submitted','submission',submission);return {'id':submission,'status':'submitted'}
class Assessment(BaseModel):decision:str;feedback:str=Field(min_length=5,max_length=2000)
@app.post('/api/submissions/{item}/assess')
def assess(item:int,data:Assessment,request:Request):
 require_roles(request,'admin','trainer')
 if data.decision not in ('competent','needs_revision'):raise HTTPException(422,'Decision must be competent or needs_revision')
 with connect() as c:
  c.execute('BEGIN IMMEDIATE');submission=c.execute('SELECT * FROM submissions WHERE id=?',(item,)).fetchone()
  if not submission:raise HTTPException(404,'Submission not found')
  try:c.execute('INSERT INTO assessments(submission_id,trainer,decision,feedback) VALUES(?,?,?,?)',(item,request.state.user,data.decision,data.feedback))
  except sqlite3.IntegrityError:raise HTTPException(409,'Submission has already been assessed')
  c.execute('UPDATE submissions SET status=?,updated=CURRENT_TIMESTAMP WHERE id=?',(data.decision,item));c.execute('UPDATE assignments SET status=? WHERE id=?',(data.decision,submission['assignment_id']));c.commit()
 audit(request.state.user,'assessed '+data.decision,'submission',item);return {'id':item,'status':data.decision}
@app.get('/api/submissions')
def submissions(request:Request):
 require_roles(request,'admin','trainer')
 with connect() as c:return [dict(x) for x in c.execute('''SELECT s.*,e.title exercise_title,p.title pathway_title,a.feedback,a.decision,a.trainer FROM submissions s JOIN assignments x ON x.id=s.assignment_id JOIN exercises e ON e.id=x.exercise_id JOIN pathways p ON p.id=e.pathway_id LEFT JOIN assessments a ON a.submission_id=s.id ORDER BY s.id DESC''')]
@app.get('/api/progress')
def progress(request:Request,learner:str=''):
 who=request.state.user if request.state.role=='learner' else learner
 if not who:raise HTTPException(422,'Learner is required')
 if request.state.role not in ('admin','trainer','learner'):raise HTTPException(403,'Insufficient permission')
 with connect() as c:
  rows=[dict(x) for x in c.execute('''SELECT a.status,e.title exercise,p.title pathway FROM assignments a JOIN exercises e ON e.id=a.exercise_id JOIN pathways p ON p.id=e.pathway_id WHERE a.learner=? ORDER BY a.id''',(who,))]
 return {'learner':who,'assigned':len(rows),'competent':sum(x['status']=='competent' for x in rows),'needs_revision':sum(x['status']=='needs_revision' for x in rows),'records':rows,'source':'local only; not synchronized with NxZenAI Studio'}
@app.get('/api/audit')
def history(request:Request):
 require_roles(request,'admin','trainer')
 with connect() as c:return [dict(x) for x in c.execute('SELECT * FROM audit ORDER BY id DESC LIMIT 200')]
