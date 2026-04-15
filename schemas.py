from pydantic import BaseModel, Field, field_validator
from typing import List, Optional


class RouteRequest(BaseModel):
    origin: str = Field(min_length=2, max_length=120)
    destination: str = Field(min_length=2, max_length=120)
    travel_mode: str = Field(default="walking", max_length=20)
    time_of_day: Optional[str] = Field(default="night", max_length=20)

    @field_validator("origin", "destination", "travel_mode", "time_of_day")
    @classmethod
    def _normalize_text(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        return " ".join(value.strip().split())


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