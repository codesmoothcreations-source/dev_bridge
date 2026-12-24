from datetime import datetime, timezone

from fastapi import FastAPI

app = FastAPI(title="DevBridge API", version="0.1.0")

@app.get("/")
def home() -> dict:
    return {'status' : 'active', "@" : datetime.now(timezone.utc)}