from sqlalchemy import Column, Integer, String, Boolean, DateTime, Numeric
from sqlalchemy.sql import func
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Conciliations(Base):
    __tablename__ = "conciliations"

    id = Column(Integer, primary_key=True, index=True)
    collector_id = Column(Integer, nullable=False)
    conciliations_type = Column(Integer, nullable=False)
    period = Column(String, nullable=False)
    amount = Column(Numeric, nullable=False)
    amount_collector = Column(Numeric, nullable=False)
    difference_amounts = Column(Numeric, nullable=False)
    conciliations_state = Column(Boolean, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    created_by = Column(Integer, nullable=True)