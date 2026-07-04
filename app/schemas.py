from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from app.models import TaskStatus


# ---------- Embryo ----------

class EmbryoCreate(BaseModel):
    code: str
    donor_id: str
    notes: Optional[str] = None


class EmbryoResponse(BaseModel):
    id: int
    code: str
    donor_id: str
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# ---------- AnalysisTask ----------

class TaskCreate(BaseModel):
    embryo_id: int


class TaskUpdate(BaseModel):
    status: Optional[TaskStatus] = None
    score: Optional[float] = None
    result_json: Optional[str] = None


class TaskResponse(BaseModel):
    id: int
    embryo_id: int
    status: TaskStatus
    score: Optional[float]
    result_json: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
