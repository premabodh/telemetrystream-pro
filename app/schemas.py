from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class MetricBase(BaseModel):
    device_name: str = Field(..., example="device_001")
    metric_type: str = Field(..., example="temperature")
    reading_value: float = Field(..., example=23.5)
    upper_threshold: Optional[float] = Field(None, example=30.0)
    status: str = Field(..., example="normal")

class MetricCreate(MetricBase):
    pass

class MetricUpdate(BaseModel):
    device_name: Optional[str] = None
    metric_type: Optional[str] = None
    reading_value: Optional[float] = None
    upper_threshold: Optional[float] = None
    status: Optional[str] = None

class MetricInDBBase(MetricBase):
    id: int
    timestamp: datetime

    class Config:
        orm_mode = True

class Metric(MetricInDBBase):
    pass

class MetricInDB(MetricInDBBase):
    pass

class AnomalyReport(BaseModel):
    metric_id: int
    device_name: str
    reading_value: float
    historical_mean: float
    historical_std: float
    is_anomaly: bool
    anomaly_score: float  # number of standard deviations from mean
    timestamp: datetime
