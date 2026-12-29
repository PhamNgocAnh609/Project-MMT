"""Máy chủ web: phục vụ trang index.html và chạy bên gửi khi người dùng bấm nút."""
import os
import socket
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from sender import Channel, send_message

RECEIVER = (os.getenv("RECEIVER_HOST", "127.0.0.1"), int(os.getenv("RECEIVER_PORT", "9000")))

app = FastAPI(title="Stop-and-wait")


class RunRequest(BaseModel):
    # Không cho xuống dòng, vì đó là ký tự kết thúc gói.
    message: str = Field(min_length=1, max_length=60, pattern=r"^[^\n]+$")
    timeout_ms: int = Field(300, ge=50, le=1000)
    scenario: Literal["none", "data", "ack", "random"] = "none"
    loss_percent: int = Field(30, ge=0, le=50)


@app.get("/")
def index():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/run")
def run(req: RunRequest):
    channel = Channel(req.scenario, req.loss_percent / 100)
    try:
        events, received = send_message(req.message, RECEIVER, req.timeout_ms / 1000, channel)
    except socket.gaierror:
        raise HTTPException(503, "Không tìm thấy bên nhận. Container receiver đã chạy chưa?")
    except TimeoutError as e:  # gồm cả socket.timeout
        raise HTTPException(504, f"Bên nhận không trả lời. {e}")
    except ConnectionError:    # chưa bật receiver, hoặc receiver vừa tắt
        raise HTTPException(503, "Không kết nối được với bên nhận. Bạn đã chạy receiver.py chưa?")
    sent = sum(e["type"] == "data" for e in events)
    packets = max(e.get("packet", 0) for e in events)
    return {
        "events": events,
        "received": received,
        "correct": received == req.message,
        "packets": packets,
        "sent": sent,
        "retransmissions": sent - packets,
        "time_ms": events[-1]["t"],
    }
