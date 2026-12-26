import os
import json
import time
import redis

STUDENT_ID = os.getenv("STUDENT_ID", "7011")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")


def process_message(r: redis.Redis, raw: str):
    try:
        data = json.loads(raw)
        required = ("event_id", "device_id", "temperature", "humidity")
        if not all(k in data for k in required):
            raise ValueError("Campos obrigatórios ausentes")
        temp = float(data["temperature"])
        hum = float(data["humidity"])
        if not (-40 <= temp <= 125) or not (0 <= hum <= 100):
            raise ValueError("Leitura fora da faixa física aceitável")
    except Exception as e:
        r.rpush("iot:dlq", json.dumps({"raw": raw, "reason": str(e), "student_id": STUDENT_ID}))
        print(f"[{STUDENT_ID}] [DLQ] Evento inválido isolado: {e} | payload={raw}")
        return

    event_id = data["event_id"]

    if r.sismember("iot:processed_ids", event_id):
        r.incr("stats:duplicates")
        print(f"[{STUDENT_ID}] [DUPLICADO] Ignorado event_id={event_id}")
        return

    r.incr("stats:processed")
    r.incrbyfloat("stats:temp_sum", temp)

    r.sadd("iot:processed_ids", event_id)
    print(f"[{STUDENT_ID}] [ACK] Processado event_id={event_id} device={data['device_id']} temp={temp}C")


def main():
    r = redis.from_url(REDIS_URL, decode_responses=True)
    print(f"[{STUDENT_ID}] Worker IoT iniciado. Aguardando eventos em iot:events...")
    while True:
        item = r.blpop("iot:events", timeout=5)
        if item:
            _, raw = item
            process_message(r, raw)
        else:
            time.sleep(0.5)


if __name__ == "__main__":
    main()
