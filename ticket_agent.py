from sqlalchemy.orm import Session
from models import Bus

class TicketAgent:
    def book_seat(self, db: Session, bus_id: str):
        bus = db.query(Bus).filter(Bus.bus_id == bus_id).first()
        if not bus:
            return False, "Bus not found", None
        if bus.seats_available <= 0:
            return False, "No seats available", None
        bus.seats_available -= 1
        db.commit()
        db.refresh(bus)
        return True, "Seat booked", bus

ticket_agent = TicketAgent()
