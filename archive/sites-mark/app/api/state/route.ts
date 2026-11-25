import {readState,writeState,stateSchema,Conflict} from '../../../lib/life-store';
// Sites enforces owner-private access on browser and service requests.
export async function GET(){try{return Response.json((await readState()).state,{headers:{'Cache-Control':'no-store'}})}catch{return Response.json({error:'Laden fehlgeschlagen'},{status:500})}}
export async function PUT(req:Request){try{const data=stateSchema.parse(await req.json());const state=await writeState(data,await readState());return Response.json({ok:true,revision:state.revision})}catch(e){return Response.json({error:e instanceof Conflict?e.message:'Speichern fehlgeschlagen'},{status:e instanceof Conflict?409:400})}}
