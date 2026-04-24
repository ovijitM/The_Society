from pydantic import BaseModel, Field
from typing import Dict, List

class Needs(BaseModel):
    food: float = 100.0
    money: float = 0.0
    knowledge: float = 0.0
    social: float = 100.0


class MemoryEvent(BaseModel):
    tick: int
    event_type: str
    content: str


class Identity(BaseModel):
    personality: str = "balanced"
    long_term_goal: str = "survive and improve life quality"


class AgentState(BaseModel):
    id: str
    role: str
    skills: Dict[str, float] = Field(default_factory=dict)
    needs: Needs = Field(default_factory=Needs)
    identity: Identity = Field(default_factory=Identity)
    memory: List[MemoryEvent] = Field(default_factory=list)
    relationships: Dict[str, float] = Field(default_factory=dict)
    alive: bool = True
