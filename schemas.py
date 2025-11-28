from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, List

class DriverBase(BaseModel):
    name: str
    email: EmailStr

class DriverCreate(DriverBase):
    password: str

class DriverLogin(BaseModel):
    email: EmailStr
    password: str

class DriverOut(DriverBase):
    id: int
    class Config:
        from_attributes = True

class BusBase(BaseModel):
    bus_id: str
    bus_name: str
    total_seats: int
    route: str

class BusCreate(BusBase):
    pass

class BusUpdate(BaseModel):
    seats_available: Optional[int] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    current_stop: Optional[str] = None
    is_active: Optional[bool] = None

class SearchRequest(BaseModel):
    fromStop: str
    toStop: str
    userLocation: Optional[Dict] = None

class BookRequest(BaseModel):
    busId: str

class BusSearchResult(BaseModel):
    busId: str
    busName: str
    seatsAvailable: int
    eta: Optional[int]
    distanceKm: Optional[float]
    location: Dict
    currentStop: str
    routeStops: List[str]
