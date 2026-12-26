import os
import json
from datetime import datetime, timezone
from typing import Optional
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import redis

STUDENT_ID = os.getenv("STUDENT_ID", "7011")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")

app = FastAPI(title=f"EmpreendaIoT API - {STUDENT_ID}", version="1.0.0")


def get_redis():
    return redis.from_url(REDIS_URL, decode_responses=True)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={
            "error": "Bad Request",
            "message": "Dados de entrada inválidos.",
            "student_id": STUDENT_ID,
            "details": exc.errors(),
        },
    )


class TelemetryEvent(BaseModel):
    event_id: str = Field(..., min_length=3, max_length=64)
    device_id: str = Field(..., min_length=2, max_length=32)
    temperature: float = Field(..., ge=-40, le=125)
    humidity: float = Field(..., ge=0, le=100)
    timestamp: Optional[str] = None


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "empreendaiot-api",
        "version": "1.0.0",
        "student_id": STUDENT_ID,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/events", status_code=202)
def ingest_event(event: TelemetryEvent):
    r = get_redis()
    payload = event.model_dump()
    payload["timestamp"] = payload["timestamp"] or datetime.now(timezone.utc).isoformat()
    r.rpush("iot:events", json.dumps(payload))
    return {"accepted": True, "event_id": event.event_id, "student_id": STUDENT_ID}


@app.get("/summary")
def get_summary():
    r = get_redis()
    processed_count = int(r.get("stats:processed") or 0)
    duplicate_count = int(r.get("stats:duplicates") or 0)
    dlq_count = r.llen("iot:dlq")
    temp_sum = float(r.get("stats:temp_sum") or 0.0)
    avg_temp = round(temp_sum / processed_count, 2) if processed_count > 0 else 0.0

    status_ia = "ALERTA_CALOR" if avg_temp > 35.0 else "NORMAL"

    return {
        "student_id": STUDENT_ID,
        "processed_events": processed_count,
        "duplicates_ignored": duplicate_count,
        "dlq_events": dlq_count,
        "avg_temperature_c": avg_temp,
        "ai_status": status_ia,
    }
