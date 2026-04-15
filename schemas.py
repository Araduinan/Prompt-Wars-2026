from pydantic import BaseModel
from typing import List, Optional


class RouteRequest(BaseModel):
    origin: str
    destination: str
    travel_mode: str = "walking"
    time_of_day: Optional[str] = "night"


class SafetySegment(BaseModel):
    instruction: str
    polyline: str
    safety_score: int
    is_grounded: bool
    grounded_reasons: List[str]
    grounding_metadata: str  # e.g., "3 active shops nearby"


class RouteResponse(BaseModel):
    route_id: str
    total_safety_score: int
    segments: List[SafetySegment]
    grounded_reasons: List[str]
    actionable_insight: str  # e.g., "This route is 5 mins longer but fully lit."