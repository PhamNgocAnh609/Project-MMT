"""Chạy: python -m pytest"""
import socket
import threading

import pytest
from fastapi.testclient import TestClient

import web
from receiver import serve
from sender import Channel, send_message

MSG = "Xin chào các bạn"  # 16 ký tự = 4 gói


@pytest.fixture(scope="module")
def address():
    """Bật một bên nhận thật (UDP) ở cổng trống, ACK chậm 50 ms."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))
    threading.Thread(target=serve, args=(sock, 50), daemon=True).start()
    return sock.getsockname()


def types(events):
    return [e["type"] for e in events]


def test_no_loss(address):
    events, received = send_message(MSG, address, 0.3, Channel("none"))
    assert received == MSG
    assert types(events) == ["data", "ack"] * 4 + ["done"]
    assert [e["seq"] for e in events if e["type"] == "data"] == [0, 1, 0, 1]


def test_lost_data_is_sent_again(address):
    events, received = send_message(MSG, address, 0.2, Channel("data"))
    assert received == MSG
    assert types(events).count("timeout") == 1
    assert types(events).count("data") == 5
    assert not any(e.get("note") == "DUP" for e in events)  # bên nhận chỉ thấy gói một lần


def test_lost_ack_creates_duplicate_but_text_is_correct(address):
    events, received = send_message(MSG, address, 0.2, Channel("ack"))
    assert received == MSG
    assert [e.get("note") for e in events].count("DUP") == 1


def test_timeout_shorter_than_rtt(address):
    events, received = send_message(MSG, address, 0.03, Channel("none"))
    assert received == MSG                      # vẫn đúng
    assert types(events).count("data") > 4      # nhưng gửi thừa


def test_random_loss(address):
    for _ in range(5):
        _, received = send_message(MSG, address, 0.07, Channel("random", 0.3))
        assert received == MSG


def test_web_api(address, monkeypatch):
    monkeypatch.setattr(web, "RECEIVER", address)
    client = TestClient(web.app)
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/").status_code == 200
    r = client.post("/api/run", json={"message": MSG, "scenario": "ack"}).json()
    assert r["correct"] and r["packets"] == 4 and r["retransmissions"] == 1
    assert client.post("/api/run", json={"message": ""}).status_code == 422
