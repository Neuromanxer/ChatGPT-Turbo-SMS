# app/db/models.py
from sqlalchemy import Column, Integer, String, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

# app/db/models.py
from sqlalchemy import Column, Integer, String, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

# app/db/models.py
class Business(Base):
    __tablename__ = "businesses"

    id = Column(Integer, primary_key=True)

    name = Column(String)
    type = Column(String)
    phone_number = Column(String, unique=True)

    ai_sms_enabled = Column(Boolean, default=False)
    ai_call_enabled = Column(Boolean, default=False)

    stripe_customer_id = Column(String, nullable=True)
    stripe_subscription_id = Column(String, nullable=True)
    subscription_status = Column(String, default="inactive")

    questions = Column(Text)
    handoff_message = Column(Text)



class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True)
    phone = Column(String)
    transcript = Column(Text)
class UsageEvent(Base):
    __tablename__ = "usage_events"

    id = Column(Integer, primary_key=True)
    business_id = Column(Integer, ForeignKey("businesses.id"))
    channel = Column(String)  # 'sms' or 'voice'
    from_number = Column(String)
    timestamp = Column(BigInteger)