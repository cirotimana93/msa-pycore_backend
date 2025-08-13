from sqlalchemy import Column, Integer, String, DateTime, Enum
from sqlalchemy.ext.declarative import declarative_base
import enum


Base = declarative_base()

class EventHVStatus(enum.Enum):
    new = "new"
    pending = "pending"
    completed = "completed"
    associated = "associated"
    
    
class EventHV(Base):
    __tablename__ = "event_hv"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String, nullable=False)
    event_time = Column(DateTime, nullable=False)
    dvr_name = Column(String, nullable=False)
    dvr_serial_number = Column(String, nullable=False)
    camera_name = Column(String)
    status = Column(Enum(EventHVStatus), default=EventHVStatus.new)
    observations = Column(String)
    attachment = Column(String)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    inbox_date = Column(DateTime)
    external_id = Column(String)