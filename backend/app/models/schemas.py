from pydantic import BaseModel
from typing import List, Optional, Literal


class PhasePick(BaseModel):
    id: str
    type: str  # 'P' or 'S'
    time: float
    confidence: float
    method: str


class Station(BaseModel):
    id: str
    name: str
    latitude: float
    longitude: float
    elevation: float


class SeismicEvent(BaseModel):
    id: str
    magnitude: float
    depth: float
    origin_time: str
    location: str


ReviewStatus = Literal["pending", "confirmed", "rejected", "modified"]


class ReviewTask(BaseModel):
    id: str
    pick_id: str
    type: str
    time: float
    confidence: float
    method: str
    station_id: Optional[str] = None
    event_id: Optional[str] = None
    filename: Optional[str] = None
    status: ReviewStatus = "pending"
    reviewer_note: Optional[str] = None
    reviewed_at: Optional[str] = None
    created_at: str


class ReviewTaskUpdate(BaseModel):
    status: ReviewStatus
    reviewer_note: Optional[str] = None
    modified_time: Optional[float] = None
    modified_type: Optional[str] = None
