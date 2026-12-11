from pydantic import BaseModel, ConfigDict, Field
from typing import Literal


class Driver(BaseModel):
    driver_id: str
    name: str
    home_area: str
    joined: str


class Opportunity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    day: str
    time_window: str
    area: str
    demand_level: str
    surge_multiplier: float
    reason: str
    estimated_uplift: float = Field(ge=0)
    estimated_uplift_percent: float = Field(ge=0, le=100)
    estimated_hourly_earnings: float = Field(ge=0)
    baseline_hourly_earnings: float = Field(ge=0)
    safety_note: str


class EarningsStrategy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    driver_id: str
    current_pattern: str
    suggested_changes: list[Opportunity]
    projected_uplift: float = Field(ge=0)
    safety_notes: list[str]
    disclaimer: str = "Earnings projections are estimates, not guarantees."
    review_status: Literal["draft", "pending_driver_review"] = "draft"


class DemandPoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    day: str
    area: str
    hour: str
    demand: int = Field(ge=0, le=100)
    surge_multiplier: float = Field(ge=1)
