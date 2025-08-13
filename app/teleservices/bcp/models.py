from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class BcpNotification(Base):
    __tablename__ = "bcp_notifications"

    id = Column(Integer, primary_key=True, index=True)
    operation_type = Column(String(255), nullable=False)
    date_time = Column(DateTime, nullable=True)
    operation_number = Column(String(255), nullable=False)
    ordering_company = Column(String(255), nullable=False)
    account_charge = Column(String(255), nullable=False)
    beneficiary = Column(String(255), nullable=False)
    account_destination = Column(String(255), nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(Boolean, nullable=False)
    observations = Column(String(255), nullable=True)
    created_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=True)