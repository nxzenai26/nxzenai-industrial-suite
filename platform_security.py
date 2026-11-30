"""Central identity, permissions, sessions, invitations and Google OIDC primitives."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from pathlib import Path
from urllib.parse import urlencode

import httpx

PRODUCTS = ("docflow", "copilot", "inventory", "quality", "maintenance", "energy")
ROLES = ("super_admin", "organization_admin", "manager", "operator", "reviewer", "viewer")
LEGACY_ROLE = {"super_admin":"admin", "organization_admin":"admin", "manager":"reviewer", "operator":"operator", "reviewer":"reviewer", "viewer":"viewer"}
PRODUCT_ACTIONS = {
    "docflow": ("documents.read", "documents.create", "documents.approve", "exports.read"),
    "copilot": ("production.read", "production.create", "actions.manage", "exports.read"),
    "inventory": ("stock.read", "movements.create", "requisitions.approve", "exports.read"),
    "quality": ("inspections.read", "inspections.create", "inspections.review", "exports.read"),
    "maintenance": ("equipment.read", "readings.create", "workorders.manage", "alerts.review", "exports.read"),
    "energy": ("meters.read", "readings.create", "actions.manage", "alerts.review", "exports.read"),
}
ROLE_ACTIONS = {
    "super_admin": "all", "organization_admin": "all",
    "manager": ("read", "review", "approve", "exports"),
    "operator": ("read", "create", "manage", "exports"),
    "reviewer": ("read", "review", "approve", "exports"),
    "viewer": ("read",),
}


def permissions_for(role: str, products) -> list[str]:
    allowed = ROLE_ACTIONS[role]
    result=[]
    for product in products:
        for action in PRODUCT_ACTIONS[product]:
            verb=action.rsplit(".",1)[-1]
            if allowed == "all" or any(x in verb for x in allowed): result.append(f"{product}.{action}")
    return sorted(result)


class PlatformStore:
    def __init__(self, path=None):
        self.path=Path(path or os.environ.get("NXZENAI_PLATFORM_DB", Path(__file__).with_name("platform.db")))
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS organizations(id TEXT PRIMARY KEY,name TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'active',created INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,external_sub TEXT UNIQUE NOT NULL,email TEXT UNIQUE NOT NULL,organization_id TEXT NOT NULL,role TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'active',created INTEGER NOT NULL,FOREIGN KEY(organization_id) REFERENCES organizations(id));
            CREATE TABLE IF NOT EXISTS product_grants(user_id INTEGER NOT NULL,product TEXT NOT NULL,PRIMARY KEY(user_id,product));
            CREATE TABLE IF NOT EXISTS invitations(id INTEGER PRIMARY KEY,email TEXT NOT NULL,organization_id TEXT NOT NULL,role TEXT NOT NULL,products TEXT NOT NULL,token_hash TEXT UNIQUE NOT NULL,expires INTEGER NOT NULL,used INTEGER NOT NULL DEFAULT 0,created_by INTEGER NOT NULL,created INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id INTEGER NOT NULL,csrf_hash TEXT NOT NULL,expires INTEGER NOT NULL,revoked INTEGER NOT NULL DEFAULT 0,created INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS oauth_transactions(state_hash TEXT PRIMARY KEY,nonce TEXT NOT NULL,verifier TEXT NOT NULL,flow TEXT NOT NULL,invite_token TEXT,expires INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS bootstrap_pending(token_hash TEXT PRIMARY KEY,identity_json TEXT NOT NULL,expires INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,actor TEXT NOT NULL,event TEXT NOT NULL,target TEXT,created INTEGER NOT NULL);
            """)

    def connect(self):
        c=sqlite3.connect(self.path,timeout=15);c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON");return c

    def audit(self, actor,event,target=""):
        with self.connect() as c:c.execute("INSERT INTO audit(actor,event,target,created) VALUES(?,?,?,?)",(actor,event,target,int(time.time())))

    def user_by_sub(self,sub):
        with self.connect() as c:
            row=c.execute("SELECT * FROM users WHERE external_sub=? AND status='active'",(sub,)).fetchone()
            if not row:return None
            user=dict(row);user["products"]=[x[0] for x in c.execute("SELECT product FROM product_grants WHERE user_id=?",(row["id"],))];return user

    def create_session(self,user_id,lifetime=28800):
        token=secrets.token_urlsafe(32);csrf=secrets.token_urlsafe(24);now=int(time.time())
        with self.connect() as c:c.execute("INSERT INTO sessions VALUES(?,?,?,?,0,?)",(_hash(token),user_id,_hash(csrf),now+lifetime,now))
        return token,csrf

    def session(self,token):
        if not token:return None
        with self.connect() as c:
            row=c.execute("SELECT s.*,u.external_sub,u.email,u.organization_id,u.role FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.revoked=0 AND s.expires>? AND u.status='active'",(_hash(token),int(time.time()))).fetchone()
            if not row:return None
            result=dict(row);result["products"]=[x[0] for x in c.execute("SELECT product FROM product_grants WHERE user_id=?",(row["user_id"],))];return result

    def revoke(self,token):
        with self.connect() as c:c.execute("UPDATE sessions SET revoked=1 WHERE token_hash=?",(_hash(token),))

    def invite(self,actor,email,org,role,products,lifetime=86400):
        if role not in ROLES or role=="super_admin":raise ValueError("Invalid invitation role")
        if not products or any(x not in PRODUCTS for x in products):raise ValueError("Invalid product grants")
        email=email.strip().casefold()
        if "@" not in email or email.startswith("@") or email.endswith("@"):raise ValueError("Invalid invitation email")
        token=secrets.token_urlsafe(32);now=int(time.time())
        with self.connect() as c:
            if not c.execute("SELECT 1 FROM organizations WHERE id=? AND status='active'",(org,)).fetchone():raise ValueError("Organization is not active")
            c.execute("INSERT INTO invitations(email,organization_id,role,products,token_hash,expires,created_by,created) VALUES(?,?,?,?,?,?,?,?)",(email,org,role,json.dumps(sorted(set(products))),_hash(token),now+lifetime,actor,now))
        self.audit(str(actor),"invitation.created",email);return token

    def register_invited(self,identity,invite_token):
        email=identity["email"].strip().casefold();now=int(time.time())
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            inv=c.execute("SELECT * FROM invitations WHERE token_hash=? AND used=0 AND expires>?",(_hash(invite_token),now)).fetchone()
            if not inv or inv["email"]!=email:raise PermissionError("No valid invitation matches this verified Google identity")
            if c.execute("SELECT 1 FROM users WHERE external_sub=? OR email=?",(identity["sub"],email)).fetchone():raise PermissionError("Identity is already associated with an account")
            cur=c.execute("INSERT INTO users(external_sub,email,organization_id,role,created) VALUES(?,?,?,?,?)",(identity["sub"],email,inv["organization_id"],inv["role"],now));uid=cur.lastrowid
            for product in json.loads(inv["products"]):c.execute("INSERT INTO product_grants VALUES(?,?)",(uid,product))
            c.execute("UPDATE invitations SET used=1 WHERE id=?",(inv["id"],));c.commit()
        self.audit(email,"registration.completed",inv["organization_id"]);return self.user_by_sub(identity["sub"])

    def bootstrap_super_admin(self,identity,secret):
        expected=os.environ.get("NXZENAI_BOOTSTRAP_TOKEN","")
        if len(expected)<24 or not hmac.compare_digest(secret,expected):raise PermissionError("Invalid bootstrap authorization")
        if identity["email"].casefold()!="bhargav@nxzenai.com" or not identity.get("email_verified"):raise PermissionError("Bootstrap identity is not eligible")
        now=int(time.time())
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            if c.execute("SELECT 1 FROM users WHERE role='super_admin'").fetchone():raise PermissionError("Super Administrator is already provisioned")
            c.execute("INSERT OR IGNORE INTO organizations VALUES('nxzenai','NxZenAI','active',?)",(now,))
            cur=c.execute("INSERT INTO users(external_sub,email,organization_id,role,created) VALUES(?,?,?,?,?)",(identity["sub"],identity["email"].casefold(),"nxzenai","super_admin",now));uid=cur.lastrowid
            for product in PRODUCTS:c.execute("INSERT INTO product_grants VALUES(?,?)",(uid,product))
            c.commit()
        self.audit(identity["email"],"super_admin.bootstrapped","nxzenai");return self.user_by_sub(identity["sub"])


def _hash(value):return hashlib.sha256(value.encode()).hexdigest()
def _b64d(value):return base64.urlsafe_b64decode(value+"="*(-len(value)%4))
def _b64e(value):return base64.urlsafe_b64encode(value).rstrip(b"=").decode()


class GoogleOIDC:
    AUTH="https://accounts.google.com/o/oauth2/v2/auth";TOKEN="https://oauth2.googleapis.com/token";JWKS="https://www.googleapis.com/oauth2/v3/certs"
    def __init__(self,client_id=None,client_secret=None,redirect_uri=None):
        self.client_id=client_id or os.environ.get("GOOGLE_OAUTH_CLIENT_ID","");self.client_secret=client_secret or os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET","");self.redirect_uri=redirect_uri or os.environ.get("GOOGLE_OAUTH_REDIRECT_URI","http://localhost:8100/auth/callback")
    @property
    def configured(self):return bool(self.client_id and self.client_secret)
    def authorization_url(self,state,nonce,verifier):
        challenge=_b64e(hashlib.sha256(verifier.encode()).digest())
        return self.AUTH+"?"+urlencode({"client_id":self.client_id,"redirect_uri":self.redirect_uri,"response_type":"code","scope":"openid email profile","state":state,"nonce":nonce,"code_challenge":challenge,"code_challenge_method":"S256","prompt":"select_account"})
    async def exchange(self,code,verifier):
        async with httpx.AsyncClient(timeout=12) as client:
            r=await client.post(self.TOKEN,data={"code":code,"client_id":self.client_id,"client_secret":self.client_secret,"redirect_uri":self.redirect_uri,"grant_type":"authorization_code","code_verifier":verifier});r.raise_for_status();return r.json()
    async def jwks(self):
        async with httpx.AsyncClient(timeout=12) as client:r=await client.get(self.JWKS);r.raise_for_status();return r.json()
    async def verify_id_token(self,token,nonce,jwks=None,now=None):
        try:h,p,s=token.split(".");header=json.loads(_b64d(h));claims=json.loads(_b64d(p))
        except Exception as exc:raise PermissionError("Malformed Google ID token") from exc
        if header.get("alg")!="RS256" or not header.get("kid"):raise PermissionError("Unsupported Google ID token")
        keys=(jwks or await self.jwks()).get("keys",[]);key=next((x for x in keys if x.get("kid")==header["kid"] and x.get("kty")=="RSA"),None)
        if not key or not _rsa_verify(f"{h}.{p}".encode(),_b64d(s),key):raise PermissionError("Google ID token signature verification failed")
        now=int(time.time() if now is None else now)
        if claims.get("iss") not in ("accounts.google.com","https://accounts.google.com") or claims.get("aud")!=self.client_id:raise PermissionError("Google ID token issuer or audience is invalid")
        if not isinstance(claims.get("exp"),int) or claims["exp"]<=now or claims.get("iat",now)>now+30:raise PermissionError("Google ID token has expired or is not yet valid")
        if not hmac.compare_digest(str(claims.get("nonce","")),nonce):raise PermissionError("Google ID token nonce is invalid")
        if claims.get("email_verified") is not True or not claims.get("sub") or not claims.get("email"):raise PermissionError("A verified Google email is required")
        return claims


def _rsa_verify(message,signature,jwk):
    try:
        n=int.from_bytes(_b64d(jwk["n"]),"big");e=int.from_bytes(_b64d(jwk["e"]),"big");k=(n.bit_length()+7)//8
        em=pow(int.from_bytes(signature,"big"),e,n).to_bytes(k,"big")
        digest_info=bytes.fromhex("3031300d060960864801650304020105000420")+hashlib.sha256(message).digest()
        padding=k-len(digest_info)-3
        return padding>=8 and hmac.compare_digest(em,b"\x00\x01"+b"\xff"*padding+b"\x00"+digest_info)
    except Exception:return False
