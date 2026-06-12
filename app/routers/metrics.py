from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List, Optional
import math

from app.database import get_db
from app.models.metric import Metric
from app.schemas import MetricCreate, MetricUpdate, MetricInDB, AnomalyReport

router = APIRouter()

@router.get("/", response_model=List[MetricInDB])
def read_metrics(
    skip: int = 0,
    limit: int = 100,
    device_name: Optional[str] = Query(None),
    metric_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(Metric)
    if device_name:
        query = query.filter(Metric.device_name == device_name)
    if metric_type:
        query = query.filter(Metric.metric_type == metric_type)
    if status:
        query = query.filter(Metric.status == status)
    metrics = query.offset(skip).limit(limit).all()
    return metrics

@router.get("/{metric_id}", response_model=MetricInDB)
def read_metric(metric_id: int, db: Session = Depends(get_db)):
    metric = db.query(Metric).filter(Metric.id == metric_id).first()
    if metric is None:
        raise HTTPException(status_code=404, detail="Metric not found")
    return metric

@router.post("/", response_model=MetricInDB)
def create_metric(metric: MetricCreate, db: Session = Depends(get_db)):
    db_metric = Metric(**metric.dict())
    db.add(db_metric)
    db.commit()
    db.refresh(db_metric)
    return db_metric

@router.put("/{metric_id}", response_model=MetricInDB)
def update_metric(metric_id: int, metric: MetricUpdate, db: Session = Depends(get_db)):
    db_metric = db.query(Metric).filter(Metric.id == metric_id).first()
    if db_metric is None:
        raise HTTPException(status_code=404, detail="Metric not found")
    update_data = metric.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_metric, key, value)
    db.commit()
    db.refresh(db_metric)
    return db_metric

@router.delete("/{metric_id}")
def delete_metric(metric_id: int, db: Session = Depends(get_db)):
    db_metric = db.query(Metric).filter(Metric.id == metric_id).first()
    if db_metric is None:
        raise HTTPException(status_code=404, detail="Metric not found")
    db.delete(db_metric)
    db.commit()
    return {"message": "Metric deleted successfully"}

@router.get("/{metric_id}/anomaly", response_model=AnomalyReport)
def get_anomaly_report(metric_id: int, db: Session = Depends(get_db)):
    # Get the specific metric
    metric = db.query(Metric).filter(Metric.id == metric_id).first()
    if metric is None:
        raise HTTPException(status_code=404, detail="Metric not found")

    # We need historical data for the same device to compute moving average and std
    # For simplicity, we'll use all previous metrics of the same device (excluding current) to compute mean and std
    # In a real scenario, we might use a window of the last N readings.
    historical_metrics = db.query(Metric).filter(
        Metric.device_name == metric.device_name,
        Metric.id != metric.id  # exclude the current metric
    ).order_by(desc(Metric.timestamp)).limit(100).all()  # last 100 readings

    if len(historical_metrics) < 2:
        # Not enough data to compute std, we can't determine anomaly
        # We'll return a report indicating insufficient data
        return AnomalyReport(
            metric_id=metric.id,
            device_name=metric.device_name,
            reading_value=metric.reading_value,
            historical_mean=0.0,
            historical_std=0.0,
            is_anomaly=False,
            anomaly_score=0.0,
            timestamp=metric.timestamp
        )

    readings = [m.reading_value for m in historical_metrics]
    mean = sum(readings) / len(readings)
    variance = sum((x - mean) ** 2 for x in readings) / len(readings)
    std = math.sqrt(variance) if variance > 0 else 0.0

    # Calculate anomaly score: how many standard deviations away from the mean
    if std == 0:
        anomaly_score = 0.0
    else:
        anomaly_score = abs(metric.reading_value - mean) / std

    # Consider it an anomaly if beyond 2 standard deviations
    is_anomaly = anomaly_score > 2.0

    return AnomalyReport(
        metric_id=metric.id,
        device_name=metric.device_name,
        reading_value=metric.reading_value,
        historical_mean=mean,
        historical_std=std,
        is_anomaly=is_anomaly,
        anomaly_score=anomaly_score,
        timestamp=metric.timestamp
    )
