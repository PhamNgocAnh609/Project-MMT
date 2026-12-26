"""BÊN NHẬN: nghe UDP, kiểm tra số thứ tự, trả ACK.

Dạng gói tin (chữ thường để dễ đọc trong Wireshark):
    DATA|0|Ngoc    gói dữ liệu, số thứ tự 0, nội dung "Ngoc"
    ACK|0|NEW      đã nhận gói 0 (NEW: gói mới, DUP: gói trùng)
    END            bên gửi báo hết, xin lại toàn bộ nội dung
    TEXT|...       nội dung bên nhận đã ghép được
NEW/DUP chỉ để vẽ hình cho dễ hiểu, bên gửi không dựa vào đó để quyết định.
"""
import os
import socket
import threading

PORT = int(os.getenv("RECEIVER_PORT", "9000"))
# Giả lập đường truyền xa: chờ một lúc rồi mới gửi ACK (đây gần như là RTT).
ACK_DELAY_MS = int(os.getenv("ACK_DELAY_MS", "100"))


def handle(sessions, addr, packet):
    """Xử lý một gói tin, trả về câu trả lời. sessions nhớ trạng thái của từng bên gửi."""
    kind, _, rest = packet.partition("|")

    if kind == "DATA":
        seq, _, text = rest.partition("|")
        seq = int(seq)
        s = sessions.setdefault(addr, {"expected": 0, "text": ""})
        if seq == s["expected"]:            # đúng gói đang chờ
            s["text"] += text               # -> nhận
            s["expected"] = 1 - s["expected"]  # -> chuyển sang chờ số còn lại (0 <-> 1)
            return f"ACK|{seq}|NEW"
        return f"ACK|{seq}|DUP"             # gói trùng: bỏ nội dung nhưng VẪN gửi ACK

    if kind == "END":
        s = sessions.pop(addr, {"text": ""})
        return "TEXT|" + s["text"]

    return None


def serve(sock, ack_delay_ms=ACK_DELAY_MS):
    sessions = {}
    while True:
        data, addr = sock.recvfrom(2048)
        try:
            packet = data.decode()
            reply = handle(sessions, addr, packet)
        except ValueError:                  # gói không đúng định dạng: bỏ qua
            continue
        if reply is None:
            continue
        print(f"{addr[0]}:{addr[1]}  nhận {packet!r}  trả {reply!r}", flush=True)
        threading.Timer(ack_delay_ms / 1000, sock.sendto, (reply.encode(), addr)).start()


if __name__ == "__main__":
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.bind(("0.0.0.0", PORT))
    print(f"Bên nhận đang nghe UDP cổng {PORT}", flush=True)
    serve(udp)
