ComeGo - Smart Bus Agentic System (Python Backend)

Steps:
1. cd backend
2. python -m venv venv
3. venv\Scripts\activate   (Windows)  OR  source venv/bin/activate (Linux/Mac)
4. pip install -r requirements.txt
5. uvicorn app:app --reload --host 0.0.0.0 --port 8000

SQLite DB file: comego.db (auto created).
API base: http://localhost:8000
WebSocket: ws://localhost:8000/ws
