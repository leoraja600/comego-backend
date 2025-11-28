from math import radians, sin, cos, sqrt, atan2

class PredictionAgent:
    def estimate_eta_from_stop(self, bus, user_stop: str):
        if not bus.route:
            return None
        stops = [s.strip() for s in bus.route.split(",") if s.strip()]
        try:
            idx = stops.index(user_stop)
        except ValueError:
            return None
        return (idx + 1) * 5  # minutes

    def distance_km(self, lat1, lng1, lat2, lng2):
        R = 6371
        dlat = radians(lat2 - lat1)
        dlng = radians(lng2 - lng1)
        a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        return R * c

    def estimate_eta_from_location(self, distance_km: float, avg_speed_kmph: float = 30.0):
        if distance_km is None:
            return None
        if distance_km <= 0.1:
            return 1
        minutes = (distance_km / avg_speed_kmph) * 60.0
        return int(round(minutes))

prediction_agent = PredictionAgent()
