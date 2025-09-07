from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field
from typing import Optional


class ScheduleType(str, Enum):
    CRON = "cron"
    INTERVAL = "interval"


class JobBase(BaseModel):
    job_name: str = Field(..., min_length=1, max_length=255)
    job_description: Optional[str] = Field(None, max_length=1000)
    job_type: str = Field(..., min_length=1, max_length=50)
    schedule_type: ScheduleType
    schedule_expression: str = Field(..., min_length=1, max_length=255)
    is_active: bool = True


class JobCreate(JobBase):
    pass


class JobUpdate(BaseModel):
    job_name: Optional[str] = Field(None, min_length=1, max_length=255)
    job_description: Optional[str] = Field(None, max_length=1000)
    job_type: Optional[str] = Field(None, min_length=1, max_length=50)
    schedule_type: Optional[ScheduleType] = None
    schedule_expression: Optional[str] = Field(None, min_length=1, max_length=255)
    is_active: Optional[bool] = None


class Job(JobBase):
    job_id: int
    created_time: datetime
    modified_time: Optional[datetime] = None
    last_run_timestamp: Optional[datetime] = None
    next_run_timestamp: Optional[datetime] = None
    
    class Config:
        from_attributes = True