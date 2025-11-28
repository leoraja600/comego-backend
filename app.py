from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import Base, engine, SessionLocal
from models import Driver, Bus
from schemas import DriverCreate, DriverLogin, DriverOut, BusCreate, BusUpdate, SearchRequest, BookRequest, BusSearchResult
from auth import get_db, hash_password, verify_password, create_access_token, get_current_driver
from agents.perception_agent import perception_agent
from agents.prediction_agent import prediction_agent
from agents.ticket_agent import ticket_agent
from ws_manager import manager

Base.metadata.create_all(bind=engine)

app = FastAPI(title="ComeGo - Smart Bus Agentic System (Python Backend)")

origins = ["http://localhost:5173", "http://127.0.0.1:5173", "*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_websocket_headers(request, call_next):
    response = await call_next(request)
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "*"
    return response

@app.post("/api/driver/register", response_model=DriverOut)
def register_driver(payload: DriverCreate, db: Session = Depends(get_db)):
    if db.query(Driver).filter(Driver.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already exists")
    driver = Driver(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
    )
    db.add(driver)
    db.commit()
    db.refresh(driver)
    return driver

@app.post("/api/driver/login")
def login_driver(payload: DriverLogin, db: Session = Depends(get_db)):
    driver = db.query(Driver).filter(Driver.email == payload.email).first()
    if not driver or not verify_password(payload.password, driver.password_hash):
        raise HTTPException(status_code=400, detail="Invalid credentials")
    token = create_access_token(driver.id)
    return {
        "msg": "Login successful",
        "token": token,
        "driver": {"id": driver.id, "name": driver.name, "email": driver.email},
    }

@app.post("/api/driver/bus/register")
def register_bus(
    payload: BusCreate,
    db: Session = Depends(get_db),
    driver: Driver = Depends(get_current_driver),
):
    if db.query(Bus).filter(Bus.bus_id == payload.bus_id).first():
        raise HTTPException(status_code=400, detail="Bus ID already exists")
    bus = Bus(
        bus_id=payload.bus_id,
        bus_name=payload.bus_name,
        total_seats=payload.total_seats,
        seats_available=payload.total_seats,
        route=payload.route,
        driver_id=driver.id,
        is_active=True,
    )
    db.add(bus)
    db.commit()
    db.refresh(bus)
    return {"msg": "Bus registered", "bus": bus}

@app.get("/api/driver/bus/me")
def get_my_bus(
    db: Session = Depends(get_db),
    driver: Driver = Depends(get_current_driver),
):
    bus = db.query(Bus).filter(Bus.driver_id == driver.id).first()
    return bus

@app.post("/api/driver/bus/update")
async def update_bus(
    payload: BusUpdate,
    db: Session = Depends(get_db),
    driver: Driver = Depends(get_current_driver),
):
    bus = db.query(Bus).filter(Bus.driver_id == driver.id).first()
    if not bus:
        raise HTTPException(status_code=404, detail="Bus not found")

    if payload.seats_available is not None:
        bus.seats_available = payload.seats_available
    if payload.lat is not None:
        bus.lat = payload.lat
    if payload.lng is not None:
        bus.lng = payload.lng
    if payload.current_stop is not None:
        bus.current_stop = payload.current_stop
    if payload.is_active is not None:
        bus.is_active = payload.is_active

    db.commit()
    db.refresh(bus)

    await manager.broadcast(
        {
            "type": "bus_update",
            "busId": bus.bus_id,
            "busName": bus.bus_name,
            "seatsAvailable": bus.seats_available,
            "location": {"lat": bus.lat, "lng": bus.lng},
            "currentStop": bus.current_stop,
            "isActive": bus.is_active,
        }
    )

    return {"msg": "Bus updated", "bus": bus}

@app.post("/api/user/search", response_model=list[BusSearchResult])
def user_search(payload: SearchRequest, db: Session = Depends(get_db)):
    from_stop = payload.fromStop.strip()
    to_stop = payload.toStop.strip()
    user_loc = payload.userLocation

    buses = perception_agent.get_active_buses(db)
    results = []

    for bus in buses:
        stops = [s.strip() for s in bus.route.split(",") if s.strip()]
        if from_stop in stops and to_stop in stops:
            if stops.index(from_stop) < stops.index(to_stop):
                # distance based on user location if provided
                distance_km = None
                eta = None
                if user_loc and bus.lat and bus.lng:
                    distance_km = prediction_agent.distance_km(
                        user_loc.get("lat"), user_loc.get("lng"),
                        bus.lat, bus.lng
                    )
                    eta = prediction_agent.estimate_eta_from_location(distance_km)
                else:
                    eta = prediction_agent.estimate_eta_from_stop(bus, to_stop)

                results.append(
                    BusSearchResult(
                        busId=bus.bus_id,
                        busName=bus.bus_name,
                        seatsAvailable=bus.seats_available,
                        eta=eta,
                        distanceKm=round(distance_km, 2) if distance_km is not None else None,
                        location={"lat": bus.lat, "lng": bus.lng},
                        currentStop=bus.current_stop,
                        routeStops=stops,
                    )
                )
    return results

@app.post("/api/user/book")
async def user_book(payload: BookRequest, db: Session = Depends(get_db)):
    ok, msg, bus = ticket_agent.book_seat(db, payload.busId)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    await manager.broadcast(
        {
            "type": "bus_update",
            "busId": bus.bus_id,
            "busName": bus.bus_name,
            "seatsAvailable": bus.seats_available,
            "location": {"lat": bus.lat, "lng": bus.lng},
            "currentStop": bus.current_stop,
            "isActive": bus.is_active,
        }
    )
    return {"success": True, "msg": msg}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
