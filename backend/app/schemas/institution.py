from datetime import datetime
from typing import Optional, Dict
from pydantic import BaseModel


class InstitutionBase(BaseModel):
    name: str
    slug: str
    domain: Optional[str] = None
    plan: str = "free"
    logo_url: Optional[str] = None
    primary_color: str = "#8B5CF6"


class InstitutionCreate(InstitutionBase):
    pass


class InstitutionUpdate(BaseModel):
    name: Optional[str] = None
    domain: Optional[str] = None
    plan: Optional[str] = None
    logo_url: Optional[str] = None
    primary_color: Optional[str] = None
    is_active: Optional[bool] = None
    settings_json: Optional[str] = None


class InstitutionResponse(InstitutionBase):
    id: int
    is_active: bool
    settings_json: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SuperAdminOverview(BaseModel):
    total_institutions: int
    active_institutions: int
    total_users: int
    total_events: int
    total_registrations: int
    plan_distribution: Dict[str, int]
    system_health: str = "operational"
