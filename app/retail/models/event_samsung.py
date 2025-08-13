from sqlalchemy import Column, Integer, String, DateTime, Text, Enum
from sqlalchemy.ext.declarative import declarative_base
import enum
Base = declarative_base()

class EventSamsungStatus(enum.Enum):
    new = "new"
    pending = "pending"
    completed = "completed"
    associated = "associated"
    
class EventSamsung(Base):
    __tablename__ = "event_samsung"

    id = Column(Integer, primary_key=True, index=True)
    mac_address = Column(String(255), nullable=False)
    event_name = Column(Text, nullable=True)
    event_time = Column(DateTime, nullable=False)
    status = Column(Enum(EventSamsungStatus), default=EventSamsungStatus.new)
    observations = Column(Text, nullable=True)
    attachment = Column(String(255), nullable=True)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    inbox_date = Column(DateTime, nullable=True)
    external_id = Column(String(255), nullable=True)