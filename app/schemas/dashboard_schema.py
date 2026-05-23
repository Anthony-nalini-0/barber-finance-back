from pydantic import BaseModel
from typing import Optional

class MonthlyGoalUpdate(BaseModel):
    goal: float

class DailyGoalUpdate(BaseModel):
    daily_goal: float
