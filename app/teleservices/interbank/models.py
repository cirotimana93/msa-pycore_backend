from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class IbkNotification(Base):
    __tablename__ = "ibk_notifications"

    id = Column(Integer, primary_key=True, index=True)
    ordering_company = Column(String(255), nullable=False)
    beneficiary = Column(String(255), nullable=False)
    account_charge = Column(String(255), nullable=False)
    account_destination = Column(String(255), nullable=False)
    payment_status = Column(String(255), nullable=False)
    number_application = Column(String(255), nullable=False)
    amount = Column(Float, nullable=False)
    date_time = Column(DateTime(timezone=True), nullable=True)
    status = Column(Boolean, nullable=False)
    observations = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=True)
