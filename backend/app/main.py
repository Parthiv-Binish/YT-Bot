import os, hmac, secrets, json, logging
from datetime import datetime, timezone, date
from urllib.parse import urlencode
from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("ytbot")
DATABASE_URL = os.getenv("DATABASE_URL", "")
if DATABASE_URL.startswith("postgres://"): DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
if DATABASE_URL and DATABASE_URL.startswith("postgresql://"): DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
engine = create_engine(DATABASE_URL, pool_pre_ping=True) if DATABASE_URL else None
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")
SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]
app = FastAPI(title="YT-Bot API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=[FRONTEND_URL], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])

def db():
    if not engine: raise HTTPException(503, "DATABASE_URL is not configured. Add a free PostgreSQL database.")
    return engine.connect()

def init_db():
    if not engine: return
    with engine.begin() as c:
        c.execute(text("""CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)"""))
        c.execute(text("""CREATE TABLE IF NOT EXISTS rules (id SERIAL PRIMARY KEY, keyword TEXT NOT NULL, reply TEXT NOT NULL, enabled BOOLEAN NOT NULL DEFAULT TRUE, priority INTEGER NOT NULL DEFAULT 10)"""))
        c.execute(text("""CREATE TABLE IF NOT EXISTS replied (comment_id TEXT PRIMARY KEY, replied_at TIMESTAMPTZ NOT NULL DEFAULT NOW())"""))
        c.execute(text("""CREATE TABLE IF NOT EXISTS runs (id SERIAL PRIMARY KEY, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), scanned INTEGER NOT NULL, replied INTEGER NOT NULL, skipped INTEGER NOT NULL, dry_run BOOLEAN NOT NULL)"""))
        c.execute(text("INSERT INTO settings(key,value) VALUES ('dry_run','true'),('enabled','false'),('daily_limit','30'),('run_limit','10') ON CONFLICT (key) DO NOTHING"))
        count=c.execute(text("SELECT COUNT(*) FROM rules")).scalar()
        if not count:
            c.execute(text("INSERT INTO rules(keyword,reply,priority) VALUES (:k,:r,:p)"),[
                {"k":"thanks","r":"Thanks for watching! Appreciate your support 🙌","p":1},
                {"k":"nice video","r":"Glad you enjoyed it! Thanks for watching.","p":2},
                {"k":"hello","r":"Hey! Thanks for stopping by.","p":3},
            ])

@app.on_event("startup")
def startup(): init_db()

def setting(key, default=None):
    with db() as c:
        v=c.execute(text("SELECT value FROM settings WHERE key=:k"),{"k":key}).scalar()
    return v if v is not None else default

def put_setting(key,value):
    with db() as c: c.execute(text("INSERT INTO settings(key,value) VALUES (:k,:v) ON CONFLICT(key) DO UPDATE SET value=EXCLUDED.value"),{"k":key,"v":str(value)})

def admin_ok(value):
    expected=os.getenv("ADMIN_PASSWORD","")
    return bool(expected and value and hmac.compare_digest(value, expected))

def require_admin(auth):
    token=(auth or "").removeprefix("Bearer ").strip()
    if not admin_ok(token): raise HTTPException(401,"Invalid dashboard password")

def oauth_config():
    cid=os.getenv("GOOGLE_CLIENT_ID",""); secret=os.getenv("GOOGLE_CLIENT_SECRET","")
    if not cid or not secret: raise HTTPException(503,"Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in Render.")
    return {"web":{"client_id":cid,"client_secret":secret,"redirect_uris":[BACKEND_URL+"/api/auth/callback"],"auth_uri":"https://accounts.google.com/o/oauth2/auth","token_uri":"https://oauth2.googleapis.com/token"}}

def get_credentials():
    from google.oauth2.credentials import Credentials
    with db() as c: row=c.execute(text("SELECT value FROM settings WHERE key='oauth_token'")).scalar()
    if not row: return None
    data=json.loads(row)
    return Credentials.from_authorized_user_info(data, SCOPES)

def youtube():
    creds=get_credentials()
    if not creds: raise HTTPException(400,"Connect your YouTube channel first.")
    return build("youtube","v3",credentials=creds,cache_discovery=False)

class Login(BaseModel): password:str
class SettingUpdate(BaseModel): enabled:bool|None=None; dry_run:bool|None=None; daily_limit:int|None=Field(default=None,ge=1,le=100); run_limit:int|None=Field(default=None,ge=1,le=50)
class RuleIn(BaseModel): keyword:str=Field(min_length=1,max_length=100); reply:str=Field(min_length=1,max_length=500); enabled:bool=True; priority:int=Field(default=10,ge=1,le=1000)

@app.get("/health")
def health(): return {"ok":True,"service":"yt-bot-api","database":bool(engine)}

@app.post("/api/login")
def login(data:Login):
    if not admin_ok(data.password): raise HTTPException(401,"Incorrect password")
    return {"token":data.password}

@app.get("/api/status")
def status(authorization:str|None=Header(default=None)):
    require_admin(authorization)
    connected=bool(get_credentials())
    channel=None
    if connected:
        try:
            res=youtube().channels().list(part="snippet",mine=True).execute()
            if res.get("items"): channel={"title":res["items"][0]["snippet"]["title"],"id":res["items"][0]["id"]}
        except Exception as e: log.warning("Channel check failed: %s",e)
    with db() as c:
        rules=c.execute(text("SELECT COUNT(*) FROM rules")).scalar()
        runs=c.execute(text("SELECT scanned,replied,skipped,created_at,dry_run FROM runs ORDER BY id DESC LIMIT 1")).mappings().first()
        total=c.execute(text("SELECT COUNT(*) FROM replied WHERE replied_at::date=CURRENT_DATE")).scalar()
    return {"connected":connected,"channel":channel,"enabled":setting("enabled","false")=="true","dry_run":setting("dry_run","true")=="true","daily_limit":int(setting("daily_limit","30")),"run_limit":int(setting("run_limit","10")),"rules":rules,"replied_today":total,"last_run":dict(runs) if runs else None}

@app.get("/api/auth/start")
def auth_start(authorization:str|None=Header(default=None)):
    require_admin(authorization)
    flow=Flow.from_client_config(oauth_config(),scopes=SCOPES,redirect_uri=BACKEND_URL+"/api/auth/callback")
    url,state=flow.authorization_url(access_type="offline",include_granted_scopes="true",prompt="consent")
    put_setting("oauth_state",state)
    return {"url":url}

@app.get("/api/auth/callback")
def auth_callback(request:Request,state:str,code:str|None=None,error:str|None=None):
    if error: return RedirectResponse(FRONTEND_URL+"/?oauth=error")
    if not secrets.compare_digest(state,setting("oauth_state","")): raise HTTPException(400,"OAuth state mismatch")
    flow=Flow.from_client_config(oauth_config(),scopes=SCOPES,state=state,redirect_uri=BACKEND_URL+"/api/auth/callback")
    flow.fetch_token(code=code)
    creds=flow.credentials
    # Store the token only in the private database; restrict database access and rotate OAuth secrets if exposed.
    put_setting("oauth_token",creds.to_json())
    put_setting("oauth_state","")
    try:
        yt=build("youtube","v3",credentials=creds,cache_discovery=False)
        items=yt.channels().list(part="snippet",mine=True).execute().get("items",[])
        if not items: raise RuntimeError("No YouTube channel found for this Google account")
        put_setting("channel_id",items[0]["id"])
    except Exception:
        log.exception("Could not verify channel")
        return RedirectResponse(FRONTEND_URL+"/?oauth=error")
    return RedirectResponse(FRONTEND_URL+"/?oauth=success")

@app.get("/api/rules")
def list_rules(authorization:str|None=Header(default=None)):
    require_admin(authorization)
    with db() as c: rows=c.execute(text("SELECT id,keyword,reply,enabled,priority FROM rules ORDER BY priority,id")).mappings().all()
    return [dict(x) for x in rows]

@app.post("/api/rules")
def add_rule(rule:RuleIn,authorization:str|None=Header(default=None)):
    require_admin(authorization)
    with db() as c:
        row=c.execute(text("INSERT INTO rules(keyword,reply,enabled,priority) VALUES (:k,:r,:e,:p) RETURNING id,keyword,reply,enabled,priority"),{"k":rule.keyword.lower(),"r":rule.reply,"e":rule.enabled,"p":rule.priority}).mappings().one()
    return dict(row)

@app.delete("/api/rules/{rule_id}")
def delete_rule(rule_id:int,authorization:str|None=Header(default=None)):
    require_admin(authorization)
    with db() as c: c.execute(text("DELETE FROM rules WHERE id=:id"),{"id":rule_id})
    return {"ok":True}

@app.patch("/api/settings")
def update_settings(data:SettingUpdate,authorization:str|None=Header(default=None)):
    require_admin(authorization)
    if data.enabled is not None: put_setting("enabled",str(data.enabled).lower())
    if data.dry_run is not None: put_setting("dry_run",str(data.dry_run).lower())
    if data.daily_limit is not None: put_setting("daily_limit",data.daily_limit)
    if data.run_limit is not None: put_setting("run_limit",data.run_limit)
    return {"ok":True}

def make_reply(comment,rules):
    low=comment.lower()
    for r in rules:
        if r["enabled"] and r["keyword"].strip().lower() in low: return r["reply"]
    return None

@app.post("/api/run")
def run_bot(authorization:str|None=Header(default=None),x_cron_secret:str|None=Header(default=None)):
    cron=os.getenv("CRON_SECRET","")
    is_cron=bool(cron and x_cron_secret and hmac.compare_digest(cron,x_cron_secret))
    if not is_cron: require_admin(authorization)
    if setting("enabled","false")!="true" and is_cron: return {"ok":True,"skipped":True,"message":"Automation is paused."}
    if not get_credentials(): raise HTTPException(400,"Connect your channel first.")
    dry=setting("dry_run","true")=="true"
    daily_limit=int(setting("daily_limit","30")); run_limit=int(setting("run_limit","10"))
    with db() as c:
        rules=[dict(x) for x in c.execute(text("SELECT id,keyword,reply,enabled,priority FROM rules ORDER BY priority,id")).mappings().all()]
        already=int(c.execute(text("SELECT COUNT(*) FROM replied WHERE replied_at::date=CURRENT_DATE")).scalar())
        replied_today=already
    remaining=max(0,daily_limit-replied_today)
    yt=youtube()
    channel_id=setting("channel_id","")
    # Own-channel scope: only inspect uploads from the OAuth-verified channel.
    ch=yt.channels().list(part="contentDetails",mine=True).execute().get("items",[])
    if not ch: raise HTTPException(403,"No channel available for this account.")
    uploads=ch[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    video_ids=[]
    page=yt.playlistItems().list(part="contentDetails",playlistId=uploads,maxResults=15).execute()
    video_ids=[x["contentDetails"]["videoId"] for x in page.get("items",[])]
    scanned=posted=skipped=0
    for vid in video_ids:
        if posted>=min(run_limit,remaining): break
        threads=yt.commentThreads().list(part="snippet,replies",videoId=vid,maxResults=100,order="time").execute()
        for item in threads.get("items",[]):
            if posted>=min(run_limit,remaining): break
            top=item["snippet"]["topLevelComment"]; cid=top["id"]; sn=top["snippet"]
            scanned+=1
            if sn.get("authorChannelId",{}).get("value")==channel_id or item["snippet"].get("totalReplyCount",0)>0:
                skipped+=1; continue
            with db() as c: exists=c.execute(text("SELECT 1 FROM replied WHERE comment_id=:id"),{"id":cid}).first()
            if exists: skipped+=1; continue
            reply=make_reply(sn.get("textOriginal",""),rules)
            if not reply: skipped+=1; continue
            if not dry:
                yt.comments().insert(part="snippet",body={"snippet":{"parentId":cid,"textOriginal":reply}}).execute()
                with db() as c: c.execute(text("INSERT INTO replied(comment_id) VALUES (:id) ON CONFLICT DO NOTHING"),{"id":cid})
                posted+=1
            else: skipped+=1
    with db() as c:
        c.execute(text("INSERT INTO runs(scanned,replied,skipped,dry_run) VALUES (:s,:r,:k,:d)"),{"s":scanned,"r":posted,"k":skipped,"d":dry})
    return {"ok":True,"scanned":scanned,"replied":posted,"skipped":skipped,"dry_run":dry,"message":"Dry run complete; no replies were posted." if dry else "Run complete."}

@app.get("/api/history")
def history(authorization:str|None=Header(default=None)):
    require_admin(authorization)
    with db() as c: rows=c.execute(text("SELECT id,created_at,scanned,replied,skipped,dry_run FROM runs ORDER BY id DESC LIMIT 20")).mappings().all()
    return [dict(x) for x in rows]
