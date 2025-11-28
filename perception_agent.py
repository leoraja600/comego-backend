from sqlalchemy.orm import Session
from models import Bus

class PerceptionAgent:
    def get_active_buses(self, db: Session):
        return db.query(Bus).filter(Bus.is_active == True, Bus.seats_available > 0).all()

perception_agent = PerceptionAgent()
