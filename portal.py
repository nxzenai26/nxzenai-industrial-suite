"""NxZenAI single-origin identity gateway for the six-product client pilot."""
import hashlib, html, json, os, secrets, sqlite3, time
from contextlib import asynccontextmanager
from urllib.parse import quote
import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from pydantic import BaseModel, Field
from platform_security import GoogleOIDC, LEGACY_ROLE, PRODUCTS, PlatformStore, permissions_for
from shared.gateway_identity import HEADER, issue

PRODUCT_CONFIG={
 "docflow":("DocFlow","Procurement evidence, matching and guarded approvals.",os.environ.get("NXZENAI_DOCFLOW_INTERNAL_URL","http://127.0.0.1:8101")),
 "copilot":("Industrial Copilot","Production KPIs, OEE, downtime and corrective actions.",os.environ.get("NXZENAI_COPILOT_INTERNAL_URL","http://127.0.0.1:8102")),
 "inventory":("InventoryIQ","Stock ledger, replenishment and integration reconciliation.",os.environ.get("NXZENAI_INVENTORY_INTERNAL_URL","http://127.0.0.1:8103")),
 "quality":("QualityVision","Reference comparison with mandatory human review.",os.environ.get("NXZENAI_QUALITY_INTERNAL_URL","http://127.0.0.1:8104")),
 "maintenance":("Predictive Maintenance","Statistical anomalies, alerts and work orders.",os.environ.get("NXZENAI_MAINTENANCE_INTERNAL_URL","http://127.0.0.1:8106")),
 "energy":("Energy Intelligence","Meter intervals, demand, estimated cost and actions.",os.environ.get("NXZENAI_ENERGY_INTERNAL_URL","http://127.0.0.1:8107"))}
AUDIENCE={"docflow":"docflow","copilot":"industrial-copilot","inventory":"inventoryiq","quality":"qualityvision","maintenance":"predictive-maintenance","energy":"energy-intelligence"}
COOKIE="nxzenai_platform_session";CSRF_COOKIE="nxzenai_csrf";HOP={"connection","keep-alive","proxy-authenticate","proxy-authorization","te","trailers","transfer-encoding","upgrade","host","content-length","cookie",HEADER}
def route_path(target):return target.partition("?")[0] or "/"
def _store(req):return req.app.state.store
def _session(req):return _store(req).session(req.cookies.get(COOKIE,""))
def _principal(s):return {"sub":s["external_sub"],"email":s["email"],"org":s["organization_id"],"role":s["role"],"legacy_role":LEGACY_ROLE[s["role"]],"permissions":permissions_for(s["role"],s["products"]),"sid":s["token_hash"][:20]}
def _require(req,roles=None):
 s=_session(req)
 if not s:raise HTTPException(401,"Google sign-in required")
 if roles and s["role"] not in roles:raise HTTPException(403,"Insufficient platform permission")
 return s
def _csrf(req,s):
 supplied=req.headers.get("x-csrf-token","");cookie=req.cookies.get(CSRF_COOKIE,"")
 if not supplied or not secrets.compare_digest(supplied,cookie) or hashlib.sha256(cookie.encode()).hexdigest()!=s["csrf_hash"]:raise HTTPException(403,"Invalid CSRF token")
def _secure():return os.environ.get("NXZENAI_ENV")=="production" or os.environ.get("NXZENAI_SECURE_COOKIE")=="1"
def _can_proxy(s,product,path,method):
 permissions=set(permissions_for(s["role"],s["products"]));available=[x for x in permissions if x.startswith(product+".")]
 if method in ("GET","HEAD","OPTIONS"):return any(x.endswith(".read") for x in available)
 lowered=path.casefold()
 if any(x in lowered for x in ("approve","review","acknowledge")):return any(x.endswith((".approve",".review")) for x in available)
 return any(x.endswith((".create",".manage")) for x in available)
def _set_session(response,token,csrf):
 response.set_cookie(COOKIE,token,httponly=True,secure=_secure(),samesite="lax",max_age=28800,path="/");response.set_cookie(CSRF_COOKIE,csrf,httponly=False,secure=_secure(),samesite="strict",max_age=28800,path="/")

@asynccontextmanager
async def lifespan(app):
 if app.state.store is None:app.state.store=PlatformStore()
 app.state.http=httpx.AsyncClient(timeout=30,follow_redirects=False);yield;await app.state.http.aclose()
app=FastAPI(title="NxZenAI Unified Industrial Suite",lifespan=lifespan);app.state.store=None;app.state.oidc=GoogleOIDC()

@app.middleware("http")
async def security_headers(req,call_next):
 response=await call_next(req);response.headers.update({"X-Content-Type-Options":"nosniff","X-Frame-Options":"DENY","Referrer-Policy":"no-referrer","Permissions-Policy":"camera=(), microphone=(), geolocation=()","Content-Security-Policy":"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'","Cache-Control":"no-store"});return response

def shell(title,body,s=None):
 nav=''.join(f'<a href="/{p}/">{html.escape(PRODUCT_CONFIG[p][0])}</a>' for p in (s or {}).get("products",[]))
 if s:nav+=('<a href="/admin/">Administration</a>' if s["role"] in ("super_admin","organization_admin") else '')+'<button id="logout">Sign out</button>'
 user=f'<span>{html.escape(s["email"])} · {html.escape(s["role"].replace("_"," ").title())}</span>' if s else ''
 return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)} · NxZenAI</title><style>
:root{{--navy:#07172f;--blue:#2764ff;--cyan:#38d9c5;--ink:#17233b;--muted:#65728a;--bg:#f3f6fb}}*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px Inter,system-ui,sans-serif}}header{{min-height:68px;background:var(--navy);color:#fff;display:flex;align-items:center;gap:28px;padding:10px 28px}}.brand{{font-weight:800;font-size:21px}}.brand i{{color:var(--cyan);font-style:normal}}nav{{display:flex;gap:8px;flex:1;flex-wrap:wrap}}a{{color:inherit}}nav a{{color:#dce7fa;text-decoration:none;padding:8px}}header span{{font-size:13px;color:#b9c8e0}}button,.button{{border:0;border-radius:8px;background:var(--blue);color:#fff;padding:10px 16px;font-weight:700;cursor:pointer;text-decoration:none}}nav button{{background:transparent;border:1px solid #60708b}}main{{max-width:1180px;margin:auto;padding:34px}}.hero{{background:linear-gradient(125deg,var(--navy),#123b71);color:#fff;border-radius:18px;padding:32px}}.eyebrow{{color:var(--cyan);text-transform:uppercase;letter-spacing:.12em;font-size:12px;font-weight:800}}h1{{margin:.4em 0}}.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin-top:24px}}.card{{background:#fff;border:1px solid #dce3ef;border-radius:14px;padding:22px;box-shadow:0 6px 20px #13264a0d}}.card p,.muted{{color:var(--muted);line-height:1.6}}.status{{color:#087d62;font-weight:800}}:focus-visible{{outline:3px solid #61e6d4;outline-offset:2px}}pre{{white-space:pre-wrap;overflow:auto}}@media(max-width:900px){{.grid{{grid-template-columns:1fr 1fr}}nav{{display:none}}}}@media(max-width:600px){{.grid{{grid-template-columns:1fr}}main{{padding:18px}}header span{{display:none}}}}</style></head><body><header><div class="brand">N<i>x</i>ZenAI</div><nav>{nav}</nav>{user}</header><main>{body}</main><script>const c=document.cookie.match(/(?:^|; )nxzenai_csrf=([^;]+)/);document.getElementById('logout')?.addEventListener('click',async()=>{{await fetch('/auth/logout',{{method:'POST',headers:{{'X-CSRF-Token':decodeURIComponent(c?.[1]||'')}}}});location='/login'}});</script></body></html>'''

@app.get("/health")
def health():return {"status":"healthy","service":"nxzenai-gateway","active_products":6,"knowledge_assistant":"disabled"}
@app.get("/api/products")
def products(req:Request):
 s=_require(req);return {"products":[{"id":p,"name":PRODUCT_CONFIG[p][0],"url":f"/{p}/"} for p in s["products"]],"authentication":"Central verified Google identity"}
@app.get("/",response_class=HTMLResponse)
async def dashboard(req:Request):
 s=_session(req)
 if not s:return RedirectResponse("/login",303)
 cards=[]
 for p in s["products"]:
  name,description,url=PRODUCT_CONFIG[p];available=False
  try:available=(await req.app.state.http.get(url+"/api/health")).status_code==200
  except httpx.HTTPError:pass
  cards.append(f'<article class="card"><div class="eyebrow">{p}</div><h2>{html.escape(name)}</h2><p>{html.escape(description)}</p><p class="status">{"Available" if available else "Temporarily unavailable"}</p><a class="button" href="/{p}/">Open module</a></article>')
 return shell("Industrial Suite",'<section class="hero"><div class="eyebrow">Applied AI for industrial operations</div><h1>One secure workspace. Six operational products.</h1><p>Client-demo environment · synthetic data is identified within each module · not an enterprise-production claim.</p></section><section class="grid">'+''.join(cards)+'</section>',s)
@app.get("/login",response_class=HTMLResponse)
def login(req:Request,error:str=""):
 if _session(req):return RedirectResponse("/",303)
 message=f'<p role="alert">{html.escape(error)}</p>' if error else ''
 action='<a class="button" href="/auth/google?flow=login">Continue with Google</a>' if req.app.state.oidc.configured else '<p><b>Google OAuth configuration is required.</b></p><p class="muted">See release-docs/GOOGLE_OAUTH_SETUP.md.</p>'
 return shell("Sign in",f'<section class="card" style="max-width:520px;margin:8vh auto"><div class="eyebrow">Secure access</div><h1>Sign in to NxZenAI</h1>{message}<p>Use a verified, provisioned Google account.</p>{action}<p><a href="/register">Have an invitation? Register</a></p></section>')
@app.get("/register",response_class=HTMLResponse)
def register(req:Request,invite:str=""):
 action=f'<a class="button" href="/auth/google?flow=register&amp;invite={quote(invite)}">Continue with Google</a>' if req.app.state.oidc.configured else '<p>Google OAuth configuration is pending.</p>'
 return shell("Register",f'<section class="card" style="max-width:560px;margin:auto"><div class="eyebrow">Invitation required</div><h1>Register your verified Google identity</h1><p>Access is granted only when your verified email matches an active invitation.</p>{action}</section>')
@app.get("/auth/google")
def google_start(req:Request,flow:str="login",invite:str=""):
 oidc=req.app.state.oidc
 if not oidc.configured:raise HTTPException(503,"Google OAuth is not configured")
 if flow not in ("login","register","bootstrap"):raise HTTPException(400,"Invalid authentication flow")
 state=secrets.token_urlsafe(32);nonce=secrets.token_urlsafe(24);verifier=secrets.token_urlsafe(48);now=int(time.time())
 with _store(req).connect() as c:c.execute("INSERT INTO oauth_transactions VALUES(?,?,?,?,?,?)",(hashlib.sha256(state.encode()).hexdigest(),nonce,verifier,flow,invite or None,now+600))
 return RedirectResponse(oidc.authorization_url(state,nonce,verifier),303)
@app.get("/auth/callback")
async def callback(req:Request,state:str="",code:str="",error:str=""):
 if error:return RedirectResponse("/login?error="+quote("Google sign-in was not completed"),303)
 with _store(req).connect() as c:
  c.execute("BEGIN IMMEDIATE");tx=c.execute("SELECT * FROM oauth_transactions WHERE state_hash=? AND expires>?",(hashlib.sha256(state.encode()).hexdigest(),int(time.time()))).fetchone()
  if not tx:raise HTTPException(400,"Invalid or expired OAuth state")
  c.execute("DELETE FROM oauth_transactions WHERE state_hash=?",(tx["state_hash"],));c.commit()
 try:
  tokens=await req.app.state.oidc.exchange(code,tx["verifier"]);identity=await req.app.state.oidc.verify_id_token(tokens.get("id_token",""),tx["nonce"]);user=_store(req).user_by_sub(identity["sub"])
  if user and user["email"]!=identity["email"].casefold():raise PermissionError("Verified email no longer matches the provisioned account")
  if tx["flow"]=="register":user=_store(req).register_invited(identity,tx["invite_token"] or "")
  if tx["flow"]=="bootstrap":
   pending=secrets.token_urlsafe(32)
   with _store(req).connect() as c:c.execute("INSERT INTO bootstrap_pending VALUES(?,?,?)",(hashlib.sha256(pending.encode()).hexdigest(),json.dumps({"sub":identity["sub"],"email":identity["email"],"email_verified":identity["email_verified"]}),int(time.time())+300))
   return HTMLResponse(shell("Bootstrap Super Administrator",f'<section class="card" style="max-width:560px;margin:auto"><h1>Complete restricted bootstrap</h1><p>The Google identity is verified. Enter the server-side one-time bootstrap secret.</p><form method="post" action="/auth/bootstrap"><input type="hidden" name="pending" value="{pending}"><label for="secret">Bootstrap secret</label><input id="secret" name="secret" type="password" required minlength="24" autocomplete="off"><p><button>Provision Super Administrator</button></p></form></section>'))
  if not user:raise PermissionError("This verified Google account has not been invited or provisioned")
  token,csrf=_store(req).create_session(user["id"]);_store(req).audit(user["email"],"session.created",user["organization_id"]);response=RedirectResponse("/",303);_set_session(response,token,csrf);return response
 except (httpx.HTTPError,PermissionError,KeyError) as exc:return RedirectResponse("/login?error="+quote(str(exc)[:180]),303)
@app.post("/auth/bootstrap")
async def bootstrap(req:Request):
 form=await req.form();pending=str(form.get("pending", ""));secret=str(form.get("secret", ""))
 with _store(req).connect() as c:
  c.execute("BEGIN IMMEDIATE");row=c.execute("SELECT * FROM bootstrap_pending WHERE token_hash=? AND expires>?",(hashlib.sha256(pending.encode()).hexdigest(),int(time.time()))).fetchone()
  if not row:raise HTTPException(400,"Bootstrap verification has expired")
  c.execute("DELETE FROM bootstrap_pending WHERE token_hash=?",(row["token_hash"],));c.commit()
 identity=json.loads(row["identity_json"])
 try:user=_store(req).bootstrap_super_admin(identity,secret)
 except PermissionError as exc:raise HTTPException(403,str(exc))
 token,csrf=_store(req).create_session(user["id"]);response=RedirectResponse("/",303);_set_session(response,token,csrf);return response
@app.post("/auth/logout")
def logout(req:Request):
 s=_require(req);_csrf(req,s);_store(req).revoke(req.cookies.get(COOKIE,""));_store(req).audit(s["email"],"session.revoked",str(s["user_id"]));response=JSONResponse({"ok":True});response.delete_cookie(COOKIE,path="/");response.delete_cookie(CSRF_COOKIE,path="/");return response
@app.get("/api/auth/me")
def me(req:Request):
 s=_require(req);return {"email":s["email"],"organization":s["organization_id"],"role":s["role"],"products":s["products"],"permissions":permissions_for(s["role"],s["products"])}

class InvitationInput(BaseModel):
 email:str=Field(min_length=3,max_length=254);organization_id:str=Field(min_length=1,max_length=80);role:str;products:list[str]
class OrganizationInput(BaseModel):
 id:str=Field(min_length=2,max_length=80,pattern=r'^[a-z0-9][a-z0-9-]*$');name:str=Field(min_length=2,max_length=120)
class UserAccessInput(BaseModel):
 role:str;status:str;products:list[str]
@app.post("/api/admin/invitations")
def invite(data:InvitationInput,req:Request):
 s=_require(req,("super_admin","organization_admin"));_csrf(req,s)
 if s["role"]=="organization_admin" and data.organization_id!=s["organization_id"]:raise HTTPException(403,"Organization administrators cannot invite users to another organization")
 try:token=_store(req).invite(s["user_id"],data.email,data.organization_id,data.role,data.products)
 except (ValueError,sqlite3.IntegrityError) as exc:raise HTTPException(422,str(exc))
 return {"registration_url":"/register?invite="+token,"expires_in":86400}
@app.post("/api/admin/organizations")
def create_organization(data:OrganizationInput,req:Request):
 s=_require(req,("super_admin",));_csrf(req,s)
 try:
  with _store(req).connect() as c:c.execute("INSERT INTO organizations VALUES(?,?,?,?)",(data.id,data.name.strip(),"active",int(time.time())))
 except sqlite3.IntegrityError:raise HTTPException(409,"Organization already exists")
 _store(req).audit(s["email"],"organization.created",data.id);return {"id":data.id,"name":data.name.strip(),"status":"active"}
@app.put("/api/admin/users/{user_id}/access")
def update_user_access(user_id:int,data:UserAccessInput,req:Request):
 s=_require(req,("super_admin","organization_admin"));_csrf(req,s)
 if data.role not in ("organization_admin","manager","operator","reviewer","viewer") or data.status not in ("active","suspended"):raise HTTPException(422,"Invalid role or account status")
 if not data.products or any(p not in PRODUCTS for p in data.products):raise HTTPException(422,"Invalid product grants")
 with _store(req).connect() as c:
  c.execute("BEGIN IMMEDIATE");target=c.execute("SELECT * FROM users WHERE id=?",(user_id,)).fetchone()
  if not target:raise HTTPException(404,"User not found")
  if target["role"]=="super_admin" or user_id==s["user_id"]:raise HTTPException(403,"This account cannot be changed through ordinary administration")
  if s["role"]=="organization_admin" and (target["organization_id"]!=s["organization_id"] or data.role=="organization_admin"):raise HTTPException(403,"Organization administrator scope exceeded")
  c.execute("UPDATE users SET role=?,status=? WHERE id=?",(data.role,data.status,user_id));c.execute("DELETE FROM product_grants WHERE user_id=?",(user_id,))
  for product in sorted(set(data.products)):c.execute("INSERT INTO product_grants VALUES(?,?)",(user_id,product))
  if data.status=="suspended":c.execute("UPDATE sessions SET revoked=1 WHERE user_id=?",(user_id,))
  c.commit()
 _store(req).audit(s["email"],"user.access.updated",str(user_id));return {"id":user_id,"role":data.role,"status":data.status,"products":sorted(set(data.products))}
@app.post("/api/admin/users/{user_id}/revoke-sessions")
def revoke_user_sessions(user_id:int,req:Request):
 s=_require(req,("super_admin","organization_admin"));_csrf(req,s)
 with _store(req).connect() as c:
  target=c.execute("SELECT * FROM users WHERE id=?",(user_id,)).fetchone()
  if not target:raise HTTPException(404,"User not found")
  if s["role"]=="organization_admin" and target["organization_id"]!=s["organization_id"]:raise HTTPException(403,"Organization administrator scope exceeded")
  changed=c.execute("UPDATE sessions SET revoked=1 WHERE user_id=? AND revoked=0",(user_id,)).rowcount
 _store(req).audit(s["email"],"user.sessions.revoked",str(user_id));return {"user_id":user_id,"revoked_sessions":changed}
@app.get("/api/admin/overview")
def overview(req:Request):
 s=_require(req,("super_admin","organization_admin"));where="" if s["role"]=="super_admin" else " WHERE organization_id=?";args=() if not where else (s["organization_id"],)
 with _store(req).connect() as c:
  users=[]
  for row in c.execute("SELECT id,email,organization_id,role,status,created FROM users"+where+" ORDER BY email",args).fetchall():
   item=dict(row);item["products"]=[x[0] for x in c.execute("SELECT product FROM product_grants WHERE user_id=?",(row["id"],))];item["active_sessions"]=c.execute("SELECT COUNT(*) FROM sessions WHERE user_id=? AND revoked=0 AND expires>?",(row["id"],int(time.time()))).fetchone()[0];users.append(item)
  orgs=[dict(x) for x in c.execute("SELECT * FROM organizations ORDER BY name")] if s["role"]=="super_admin" else [dict(x) for x in c.execute("SELECT * FROM organizations WHERE id=?",(s["organization_id"],))];audits=[dict(x) for x in c.execute("SELECT actor,event,target,created FROM audit ORDER BY id DESC LIMIT 100")]
 return {"users":users,"organizations":orgs,"audit":audits,"permission_registry":{r:{p:permissions_for(r,[p]) for p in PRODUCTS} for r in ("organization_admin","manager","operator","reviewer","viewer")}}
@app.get("/admin/",response_class=HTMLResponse)
def admin(req:Request):
 s=_require(req,("super_admin","organization_admin"));body='''<div class="eyebrow">Platform governance</div><h1>Administration</h1><div class="grid"><section class="card"><h2>Invitations</h2><p>Create email-bound invitations using explicit organization, role and product grants.</p><form id="invite"><input name="email" type="email" placeholder="user@example.com" required><input name="organization_id" placeholder="organization id" required><select name="role"><option>viewer</option><option>operator</option><option>reviewer</option><option>manager</option><option>organization_admin</option></select><input name="products" value="docflow,copilot,inventory,quality,maintenance,energy" required><button>Issue invitation</button></form><pre id="inviteResult"></pre></section><section class="card"><h2>Organizations</h2><p>Organization administrators are restricted to their assigned organization. This candidate uses dedicated service/database sets per organization.</p></section><section class="card"><h2>Audit and sessions</h2><p>Use the protected APIs to suspend accounts, change grants, and revoke user sessions. Every change creates an audit event.</p></section></div><section class="card" style="margin-top:20px"><h2>Administrative evidence</h2><pre id="data">Loading…</pre></section><script>const csrf=decodeURIComponent((document.cookie.match(/(?:^|; )nxzenai_csrf=([^;]+)/)||[])[1]||'');fetch('/api/admin/overview').then(r=>r.json()).then(x=>data.textContent=JSON.stringify(x,null,2)).catch(()=>data.textContent='Unable to load administration data');invite.onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target),payload={email:f.get('email'),organization_id:f.get('organization_id'),role:f.get('role'),products:String(f.get('products')).split(',').map(x=>x.trim()).filter(Boolean)};const r=await fetch('/api/admin/invitations',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify(payload)});inviteResult.textContent=JSON.stringify(await r.json(),null,2)}</script>''';return shell("Administration",body,s)

def _rewrite(content,content_type,prefix):
 if not any(x in content_type for x in ("text/html","text/css","javascript")):return content
 text=content.decode("utf-8",errors="replace")
 for marker in ('"/api',"'/api",'"/static',"'/static"):text=text.replace(marker,marker[0]+prefix+marker[1:])
 return text.replace('href="/"',f'href="{prefix}/"').encode()
@app.api_route("/{product}/{path:path}",methods=["GET","POST","PUT","PATCH","DELETE","OPTIONS","HEAD"])
async def proxy(product:str,path:str,req:Request):
 if product in ("knowledge-assistant","knowledge","training-hub","training"):raise HTTPException(404,"Module is not available in this client release")
 if product not in PRODUCT_CONFIG:raise HTTPException(404,"Unknown module")
 s=_require(req)
 if product not in s["products"]:raise HTTPException(403,"This product is not assigned to your account")
 if not _can_proxy(s,product,path,req.method):raise HTTPException(403,"The assigned role does not permit this product action")
 if req.method not in ("GET","HEAD","OPTIONS"):
  origin=req.headers.get("origin","")
  if origin and origin not in {"http://localhost:8100","http://127.0.0.1:8100"}:raise HTTPException(403,"Invalid request origin")
 target=PRODUCT_CONFIG[product][2]+"/"+path+("?"+req.url.query if req.url.query else "");headers={k:v for k,v in req.headers.items() if k.lower() not in HOP};headers[HEADER]=issue(_principal(s),AUDIENCE[product]);headers["x-forwarded-prefix"]="/"+product
 try:r=await req.app.state.http.request(req.method,target,headers=headers,content=await req.body())
 except httpx.HTTPError:raise HTTPException(502,"Product service is unavailable")
 out={k:v for k,v in r.headers.items() if k.lower() not in HOP and k.lower() not in ("set-cookie","content-security-policy","x-frame-options","content-type")};location=r.headers.get("location")
 if location:out["location"]="/login" if location.startswith("/login") else (f"/{product}/" if location=="/" else f"/{product}{location}")
 return Response(_rewrite(r.content,r.headers.get("content-type",""),"/"+product),status_code=r.status_code,headers=out,media_type=r.headers.get("content-type"))
if __name__=="__main__":
 import uvicorn
 uvicorn.run("portal:app",host="127.0.0.1",port=int(os.environ.get("NXZENAI_PORTAL_PORT","8100")))
