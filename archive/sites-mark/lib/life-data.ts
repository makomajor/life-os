export type Item={id:string,title:string,area:string,type:string,status:string,priority:string,notes:string,progress:number};
export type Log={id:string,date:string,kind:string,text:string};
export const initial:Item[]=[
{id:'p1',title:'Self-Improvement API',area:'Full Stack',type:'Projekt',status:'Aktiv',priority:'Hoch',notes:'FastAPI · SQLAlchemy · PostgreSQL\nNächster Meilenstein: Dashboard und WeightLog verbinden.',progress:40},
{id:'p2',title:'Fuel – Ernährung mit System',area:'Fuel',type:'Projekt',status:'Aktiv',priority:'Mittel',notes:'Meal-Prep, Lebensmittel und Tagesprotokolle an einem Ort.',progress:25},
{id:'p3',title:'Rhythm – Bewegung im Alltag',area:'Rhythm',type:'Projekt',status:'Aktiv',priority:'Mittel',notes:'Trainingsblöcke für einen klaren 14-Tage-Rhythmus entwickeln.',progress:15},
{id:'t1',title:'WeightLog: Endpunkt und Schema planen',area:'Full Stack',type:'Aufgabe',status:'Offen',priority:'Hoch',notes:'Für Self-Improvement API: Route, Service und Repository skizzieren.',progress:0},
{id:'t2',title:'Eine permanente Notiz zu REST schreiben',area:'Zettelkasten',type:'Aufgabe',status:'Offen',priority:'Mittel',notes:'In eigenen Worten erklären und mit API-Grundlagen verknüpfen.',progress:0},
{id:'t3',title:'Trainingswoche vorbereiten',area:'Körper',type:'Aufgabe',status:'Offen',priority:'Mittel',notes:'Kraft, Ausdauer und Erholung aufeinander abstimmen.',progress:0},
{id:'l1',title:'FastAPI & saubere Architektur',area:'Full Stack',type:'Lernziel',status:'Aktiv',priority:'Hoch',notes:'Routes → Services → Repositories\nÜbung: einen vollständigen CRUD-Endpunkt bauen.',progress:35},
{id:'l2',title:'JavaScript & DOM verstehen',area:'Full Stack',type:'Lernziel',status:'Aktiv',priority:'Mittel',notes:'DOM-Baum, Events und Browser-APIs mit einer kleinen App üben.',progress:20},
{id:'n1',title:'Von flüchtigen zu permanenten Notizen',area:'Zettelkasten',type:'Notiz',status:'Aktiv',priority:'Mittel',notes:'Eine Idee pro Notiz. In eigenen Worten formulieren. Bestehende Gedanken verlinken.\n\nObsidian: [[Zettelkasten]] → [[Wissensaufbau]]',progress:0},
{id:'b1',title:'Meine nächste Lektüre',area:'Bücher',type:'Buch',status:'Geplant',priority:'Mittel',notes:'Buchtitel ergänzen, Lesefortschritt pflegen und Kerngedanken festhalten.',progress:0}];

export const defaultContext = `Sprache im Workspace: Deutsch. Kommunikation im Chat gern auf Russisch.
Schwerpunkte: Junior Full Stack, Python/FastAPI, Obsidian-Zettelkasten, Life OS, Fuel, Rhythm, körperliche Entwicklung und Bücher.
Tagesplanung: frühes Aufstehen, Morgenroutine, Training, anschließend Arbeit/Studium. Zeiten sind ein Planungsentwurf.
Arbeitsweise: überschaubare nächste Schritte; vorhandene Projekte weiterentwickeln.
Hinweis: Startprojekte und Fortschrittswerte sind Beispiele, keine bestätigten Ist-Werte.
Aktuelle verfügbare Zeit, konkrete Wochenziele und Einschränkungen bitte gemeinsam klären.`;
export type State={items:Item[];logs:Log[];checks:Record<string,boolean>;context:string;revision:number};
export function defaultState():State{return {items:initial,logs:[],checks:{},context:defaultContext,revision:0};}
