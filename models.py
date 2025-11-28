from sqlalchemy import Column, Integer, String, Boolean, Float, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

class Driver(Base):
    __tablename__ = "drivers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)

    bus = relationship("Bus", back_populates="driver", uselist=False)

class Bus(Base):
    __tablename__ = "buses"
    id = Column(Integer, primary_key=True, index=True)
    bus_id = Column(String, unique=True, index=True, nullable=False)
    bus_name = Column(String, nullable=False)
    total_seats = Column(Integer, default=40)
    seats_available = Column(Integer, default=40)
    route = Column(String, default="")  # comma separated stops
    lat = Column(Float, default=0.0)
    lng = Column(Float, default=0.0)
    current_stop = Column(String, default="")
    is_active = Column(Boolean, default=True)

    driver_id = Column(Integer, ForeignKey("drivers.id"))
    driver = relationship("Driver", back_populates="bus")
