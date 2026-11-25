import json,uuid
from datetime import datetime,date
from zoneinfo import ZoneInfo
from jsonschema import Draft202012Validator
from fastapi import Request
from fastapi.responses import JSONResponse,Response
from . import store
from .models import Item,Log
TOOLS=json.loads((store.ROOT/'backend/tools.json').read_text())
async def handle(req:Request):
    ident=None
    try:
        body=await req.json();ident=body.get('id');method=body.get('method')
        def reply(result):return JSONResponse({'jsonrpc':'2.0','id':ident,'result':result})
        if method=='server/discover':return reply({'supportedVersions':['2026-07-28','2025-06-18','2025-03-26'],'capabilities':{'tools':{}}})
        if method=='initialize':
            requested=body.get('params',{}).get('protocolVersion')
            version=requested if requested in ['2026-07-28','2025-06-18','2025-03-26'] else '2025-03-26'
            return reply({'protocolVersion':version,'capabilities':{'tools':{}},'serverInfo':{'name':'Life OS Local','version':'1.0.0'}})
        if method=='notifications/initialized':return Response(status_code=202)
        if method=='ping':return reply({})
        if method=='tools/list':return reply({'tools':TOOLS})
        if method!='tools/call':return JSONResponse({'jsonrpc':'2.0','id':ident,'error':{'code':-32601,'message':'Method not found'}})
        try:
            p=body.get('params',{});name=p.get('name');a=p.get('arguments',{})
            tool=next((t for t in TOOLS if t['name']==name),None)
            if not tool:raise ValueError('Unknown tool')
            Draft202012Validator(tool['inputSchema']).validate(a)
            s=store.read();revision=s.revision
            if name=='life_os_overview':
                result={'revision':revision,'context':s.context,'projects':[i.model_dump() for i in s.items if i.type=='Projekt'],'learning':[i.model_dump() for i in s.items if i.type=='Lernziel'],'open_tasks':[i.model_dump() for i in s.items if i.type=='Aufgabe' and i.status!='Erledigt'],'inbox':[i.model_dump() for i in s.items if i.type=='Idee'],'recent_journal':[l.model_dump() for l in s.logs[:20]],'routine_checkoffs':s.checks}
            elif name=='life_os_search':
                result={'revision':revision,'items':[i.model_dump() for i in s.items if (not a.get('area') or i.area==a['area']) and (not a.get('type') or i.type==a['type']) and (not a.get('query') or a['query'].lower() in (i.title+' '+i.notes).lower())]}
            else:
                expected=a.pop('expected_revision')
                if name=='life_os_create_entry':
                    entry=Item.model_validate({'id':str(uuid.uuid4()),'status':'Geplant','priority':'Mittel','notes':'','progress':0,**a});s.items.append(entry);result={'entry':entry.model_dump()}
                elif name=='life_os_update_entry':
                    old=next((i for i in s.items if i.id==a['id']),None)
                    if not old:raise ValueError('Eintrag nicht gefunden')
                    entry=Item.model_validate({**old.model_dump(),**a});s.items=[entry if i.id==entry.id else i for i in s.items];result={'entry':entry.model_dump()}
                elif name=='life_os_add_journal':
                    date.fromisoformat(a.get('date',datetime.now(ZoneInfo('Europe/Berlin')).date().isoformat()))
                    entry=Log(id=str(uuid.uuid4()),date=a.get('date',datetime.now(ZoneInfo('Europe/Berlin')).date().isoformat()),kind=a['kind'],text=a['text']);s.logs.insert(0,entry);result={'entry':entry.model_dump()}
                elif name=='life_os_update_context':s.context=a['context'];result={'context':s.context}
                else:raise ValueError('Unknown tool')
                result['revision']=store.save(s,expected).revision
            return reply({'content':[{'type':'text','text':json.dumps(result,ensure_ascii=False)}]})
        except Exception as e:return reply({'isError':True,'content':[{'type':'text','text':str(e)[:2000]}]})
    except Exception:return JSONResponse({'jsonrpc':'2.0','id':ident,'error':{'code':-32700,'message':'Invalid request'}},status_code=400)
