from enum import Enum

from pydantic import BaseModel, Field, field_validator
from datetime import date, time
from typing import Optional
    
class TaskStatus(str, Enum):
    """
    Enum representing the status of a task.
    """
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    OVERDUE = "overdue"

    def get_display(self) -> str:
        return {
            TaskStatus.NOT_STARTED: "未开始",
            TaskStatus.IN_PROGRESS: "进行中",
            TaskStatus.DONE: "已完成",
            TaskStatus.OVERDUE: "已逾期",
        }[self]

    def get_color(self) -> str:
        return {
            TaskStatus.NOT_STARTED: "#d5dce8",
            TaskStatus.IN_PROGRESS: "#5a6a8a",
            TaskStatus.DONE: "#4a7a5c",
            TaskStatus.OVERDUE: "#b15353",
        }[self]

class TaskCreate(BaseModel):
    """
    Model for creating a new task.
    """
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=500)
    plan_date: date
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    user_id: int

class TaskUpdate(BaseModel):
    """
    Model for updating an existing task. 
    All fields are optional to allow partial updates.
    """
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=500)
    plan_date: Optional[date] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    user_id: Optional[int] = None

class TaskToggleDone(BaseModel):
    """
    Model for toggling the completion status of a task.
    """
    is_done: bool

class TaskBackoutOpt(BaseModel):
    """
    Model for backout or restore the task
    """
    new_status: int
    old_status: int

class TaskRemarkUpdate(BaseModel):
    """
    Model for updating only the description of a task.
    """
    remark: str = Field(..., min_length=1, max_length=500)

# Response model for returning task data in API responses
class TaskResponse(BaseModel):
    """
    Model for returning task data in API responses.
    """
    id: int
    name: str
    description: str = Field("")
    status: int
    plan_date: date
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    is_done: bool
    remark: str = Field("")
    user_id: int
    created_at: str
    updated_at: str

    @field_validator('description', mode='before')
    @classmethod
    def normalize_description(cls, v: any) -> str:
        return v if v is not None else ""
    
    @field_validator('remark', mode='before')
    @classmethod
    def normalize_remark(cls, v: any) -> str:
        return v if v is not None else ""

    class Config:
        from_attributes = True