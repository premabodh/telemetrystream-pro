from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, func
from app.database import Base

class Metric(Base):
    __tablename__ = "metrics"

    id = Column(Integer, primary_key=True, index=True)
    device_name = Column(String, index=True)
    metric_type = Column(String)
    reading_value = Column(Float)
    upper_threshold = Column(Float, nullable=True)
    status = Column(String)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<Metric(id={self.id}, device_name='{self.device_name}', metric_type='{self.metric_type}', reading_value={self.reading_value})>"
