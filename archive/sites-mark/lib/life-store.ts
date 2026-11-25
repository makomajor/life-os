import {z} from 'zod';
import {and,eq} from 'drizzle-orm';
import {getDb} from '../db';
import {records} from '../db/schema';
import {defaultState,defaultContext,type State} from './life-data';
export const itemFields={title:z.string().trim().min(1).max(500),area:z.enum(['Full Stack','Zettelkasten','Life OS','Fuel','Rhythm','Körper','Bücher']),type:z.enum(['Aufgabe','Projekt','Lernziel','Notiz','Buch','Vorlage','Idee']),status:z.enum(['Offen','Aktiv','Geplant','Erledigt']),priority:z.enum(['Hoch','Mittel','Niedrig']),notes:z.string().max(30000),progress:z.number().min(0).max(100)};
export const itemSchema=z.object({id:z.string().min(1).max(100),...itemFields});
export const stateSchema=z.object({items:z.array(itemSchema).max(5000),logs:z.array(z.object({id:z.string(),date:z.string(),kind:z.string().max(100),text:z.string().max(30000)})).max(10000),checks:z.record(z.string(),z.boolean()),context:z.string().max(30000),revision:z.number().int().nonnegative()});
export async function readState(){const rows=await getDb().select().from(records).where(eq(records.id,'life-os'));const raw=rows[0]?.data;const state:State=raw?{...defaultState(),...JSON.parse(raw)}:defaultState();state.context??=defaultContext;state.revision??=0;return {state,raw};}
export class Conflict extends Error{constructor(){super('Die Daten haben sich geändert. Bitte neu laden und Änderungen erneut prüfen.')}}
export async function writeState(next:State,previous:Awaited<ReturnType<typeof readState>>){if(next.revision!==previous.state.revision)throw new Conflict();const state=stateSchema.parse({...next,revision:next.revision+1});const data=JSON.stringify(state);const db=getDb();const result=previous.raw?await db.update(records).set({data}).where(and(eq(records.id,'life-os'),eq(records.data,previous.raw))).returning({id:records.id}):await db.insert(records).values({id:'life-os',data}).onConflictDoNothing().returning({id:records.id});if(!result.length)throw new Conflict();return state;}
