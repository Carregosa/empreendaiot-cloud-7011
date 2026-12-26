import os
import json
import redis

STUDENT_ID = os.getenv("STUDENT_ID", "7011")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")


def main():
    r = redis.from_url(REDIS_URL, decode_responses=True)
    events = [
        {"event_id": f"evt-{STUDENT_ID}-001", "device_id": "sensor-01", "temperature": 26.5, "humidity": 60.0},
        {"event_id": f"evt-{STUDENT_ID}-002", "device_id": "sensor-02", "temperature": 31.2, "humidity": 52.0},
        {"event_id": f"evt-{STUDENT_ID}-001", "device_id": "sensor-01", "temperature": 26.5, "humidity": 60.0},
        {"event_id": f"evt-{STUDENT_ID}-bad", "device_id": "sensor-03", "temperature": 999.0, "humidity": 50.0},
    ]

    for ev in events:
        r.rpush("iot:events", json.dumps(ev))
        print(f"[{STUDENT_ID}] [SIM] Publicado: {ev['event_id']}")


if __name__ == "__main__":
    main()
