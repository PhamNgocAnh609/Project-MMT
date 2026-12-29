"""BÊN NHẬN: nghe TCP, kiểm tra số thứ tự, trả ACK.

TCP là luồng byte, không giữ ranh giới giữa các gói. Vì vậy mỗi gói của bài
được kết thúc bằng ký tự xuống dòng, bên nhận đọc từng dòng.

Dạng gói tin (chữ thường để dễ đọc trong Wireshark):
    DATA|0|"Ngoc"  gói dữ liệu, số thứ tự 0, nội dung Ngoc
    ACK|0|NEW      đã nhận gói 0 (NEW: gói mới, DUP: gói trùng)
    END            bên gửi báo hết, xin lại toàn bộ nội dung
    TEXT|...       nội dung bên nhận đã ghép được
NEW/DUP chỉ để vẽ hình cho dễ hiểu, bên gửi không dựa vào đó để quyết định.
"""
import os
import socket
import threading

# Mặc định chỉ nghe trong máy. Docker Compose đổi thành 0.0.0.0.
HOST = os.getenv("RECEIVER_BIND", "127.0.0.1")
PORT = int(os.getenv("RECEIVER_PORT", "9000"))
# Giả lập đường truyền xa: chờ một lúc rồi mới gửi ACK (đây gần như là RTT).
ACK_DELAY_MS = int(os.getenv("ACK_DELAY_MS", "100"))


def handle(state, packet):
    """Xử lý một gói tin, trả về câu trả lời. state là trạng thái của một kết nối."""
    kind, _, rest = packet.partition("|")

    if kind == "DATA":
        seq, _, text = rest.partition("|")
        seq = int(seq)
        if seq == state["expected"]:        # đúng gói đang chờ
            state["text"] += text[1:-1]     # -> nhận, bỏ dấu ngoặc kép hai đầu
            state["expected"] = 1 - state["expected"]  # -> chờ số còn lại (0 <-> 1)
            return f"ACK|{seq}|NEW"
        return f"ACK|{seq}|DUP"             # gói trùng: bỏ nội dung nhưng VẪN gửi ACK

    if kind == "END":
        return "TEXT|" + state["text"]

    return None


def send_later(conn, reply, delay_ms):
    """Gửi câu trả lời sau delay_ms, trong lúc đó vẫn nhận tiếp được gói khác."""
    def send():
        try:
            conn.sendall((reply + "\n").encode())
        except OSError:                     # bên gửi đã đóng kết nối
            pass
    threading.Timer(delay_ms / 1000, send).start()


def serve_connection(conn, addr, ack_delay_ms):
    """Phục vụ một kết nối TCP. Mỗi kết nối là một lần gửi, có trạng thái riêng."""
    state = {"expected": 0, "text": ""}
    # Gửi ngay từng gói nhỏ, không để TCP gom lại (thuật toán Nagle).
    conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    try:
        with conn, conn.makefile("r", encoding="utf-8", newline="\n") as lines:
            for line in lines:              # mỗi dòng là một gói
                packet = line.rstrip("\n")
                reply = handle(state, packet)
                if reply is None:
                    continue
                print(f"{addr[0]}:{addr[1]}  nhận {packet!r}  trả {reply!r}", flush=True)
                send_later(conn, reply, ack_delay_ms)
    except (OSError, ValueError):           # mất kết nối hoặc gói sai định dạng: đóng
        pass


def serve(server, ack_delay_ms=ACK_DELAY_MS):
    while True:
        conn, addr = server.accept()        # bắt tay ba bước xong, có kết nối mới
        threading.Thread(target=serve_connection, args=(conn, addr, ack_delay_ms), daemon=True).start()


if __name__ == "__main__":
    tcp = socket.create_server((HOST, PORT))
    print(f"Bên nhận đang nghe TCP cổng {PORT}", flush=True)
    serve(tcp)
