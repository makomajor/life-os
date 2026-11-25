from typing import Literal
from pydantic import BaseModel, Field, ConfigDict
Area = Literal['Full Stack','Zettelkasten','Life OS','Fuel','Rhythm','Körper','Bücher']
Kind = Literal['Aufgabe','Projekt','Lernziel','Notiz','Buch','Vorlage','Idee']
Status = Literal['Offen','Aktiv','Geplant','Erledigt']
Priority = Literal['Hoch','Mittel','Niedrig']
class Item(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str = Field(min_length=1,max_length=100)
    title: str = Field(min_length=1,max_length=500)
    area: Area
    type: Kind
    status: Status
    priority: Priority
    notes: str = Field(default='',max_length=30000)
    progress: float = Field(default=0,ge=0,le=100)
class Log(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str
    date: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    kind: str = Field(max_length=100)
    text: str = Field(max_length=30000)
class State(BaseModel):
    model_config = ConfigDict(extra='forbid')
    items: list[Item] = Field(default_factory=list,max_length=5000)
    logs: list[Log] = Field(default_factory=list,max_length=10000)
    checks: dict[str,bool] = Field(default_factory=dict)
    context: str = Field(default='',max_length=30000)
    revision: int = Field(default=0,ge=0)
class Import(BaseModel):
    state: State
    expected_revision: int = Field(ge=0)
