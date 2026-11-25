import time
from contextlib import asynccontextmanager
from urllib.parse import urlsplit
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import JSONResponse,FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel,Field
from . import auth,store
from .models import State,Import
from .mcp import handle

@asynccontextmanager
async def lifespan(app):
    if not (store.DATA/'auth.json').exists():raise RuntimeError('Zuerst python -m backend.setup ausführen.')
    store.backup()
    yield
app=FastAPI(title='Life OS Local',lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost'])
failures=[]
@app.middleware('http')
async def boundary(req:Request,call_next):
    if req.method not in ('GET','HEAD','OPTIONS'):
        origin=req.headers.get('origin')
        if origin and origin!=str(req.base_url).rstrip('/'):
            return JSONResponse({'error':'Origin not allowed'},403)
    if req.url.path.startswith('/api/') and not auth.authenticated(req):
        return JSONResponse({'error':'Anmeldung erforderlich'},401)
    if req.url.path=='/mcp' and not auth.bearer(req):
        return JSONResponse({'error':'Lokaler MCP-Schlüssel erforderlich'},401)
    res=await call_next(req)
    res.headers['X-Content-Type-Options']='nosniff'
    res.headers['X-Frame-Options']='DENY'
    res.headers['Referrer-Policy']='same-origin'
    res.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'"
    if req.url.path.startswith(('/api/','/auth/')):res.headers['Cache-Control']='no-store'
    return res
class Login(BaseModel): password:str=Field(max_length=1000)
@app.get('/health')
def health():return {'ok':True,'mode':'local'}
@app.get('/auth/status')
def status(req:Request):return {'authenticated':auth.authenticated(req)}
@app.post('/auth/login')
def login(data:Login):
    now=time.monotonic();failures[:]=[v for v in failures if now-v<60]
    if len(failures)>=10:raise HTTPException(429,'Zu viele Versuche. Eine Minute warten.')
    if not auth.verify(data.password):
        failures.append(now);raise HTTPException(401,'Anmeldung fehlgeschlagen')
    failures.clear();r=JSONResponse({'ok':True});r.set_cookie(auth.COOKIE,auth.session(),httponly=True,samesite='strict',max_age=86400,path='/');return r
@app.post('/auth/logout')
def logout():
    r=JSONResponse({'ok':True});r.delete_cookie(auth.COOKIE,path='/');return r
@app.get('/api/state')
def get_state():return store.read()
@app.put('/api/state')
def put_state(data:State):
    try:return {'ok':True,'revision':store.save(data,data.revision).revision}
    except store.Conflict as e:raise HTTPException(409,str(e))
@app.post('/api/import')
def import_state(data:Import):
    store.backup()
    try:return {'ok':True,'revision':store.save(data.state,data.expected_revision).revision}
    except store.Conflict as e:raise HTTPException(409,str(e))
@app.post('/mcp')
async def mcp(req:Request):return await handle(req)
app.mount('/assets',StaticFiles(directory=store.ROOT/'static/assets'),name='assets')
@app.get('/')
def index():return FileResponse(store.ROOT/'static/index.html')
