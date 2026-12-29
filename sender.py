"""BÊN GỬI: giao thức Stop-and-wait trên TCP, có giả lập mất gói.

TCP bên dưới đã tự có ACK và truyền lại. Stop-and-wait ở đây là một lớp nữa,
do chương trình tự làm ở tầng ứng dụng. Việc mất gói cũng được giả lập ở lớp này.
"""
import random
import socket
import time

CHUNK = 4          # mỗi gói chở 4 ký tự
MAX_TRIES = 30     # gửi một gói quá số lần này thì bỏ cuộc


class Channel:
    """Kênh truyền có mất gói: quyết định gói nào "rơi" trên đường.

    scenario: "none" không mất, "data" mất gói DATA thứ 2,
              "ack" mất ACK thứ 2, "random" mất ngẫu nhiên theo loss (0 đến 1).
    """

    def __init__(self, scenario="none", loss=0.0):
        self.scenario = scenario
        self.loss = loss
        self.count = {"data": 0, "ack": 0}

    def drops(self, kind):
        self.count[kind] += 1
        if self.scenario == "random":
            return random.random() < self.loss
        return self.scenario == kind and self.count[kind] == 2


class Connection:
    """Kết nối TCP tới bên nhận. Mỗi gói là một dòng, kết thúc bằng ký tự xuống dòng."""

    def __init__(self, address):
        self.sock = socket.create_connection(address, timeout=3)   # bắt tay ba bước
        # Gửi ngay từng gói nhỏ, không để TCP gom lại (thuật toán Nagle).
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.buffer = b""

    def send(self, packet):
        self.sock.sendall((packet + "\n").encode())

    def receive(self, timeout):
        """Trả về một gói, hoặc None nếu hết giờ."""
        deadline = time.monotonic() + timeout
        while b"\n" not in self.buffer:       # một lần recv có thể chưa đủ một gói
            left = deadline - time.monotonic()
            if left <= 0:
                return None
            self.sock.settimeout(left)
            try:
                data = self.sock.recv(2048)
            except socket.timeout:
                return None
            if not data:
                raise ConnectionError("Bên nhận đã đóng kết nối")
            self.buffer += data
        line, _, self.buffer = self.buffer.partition(b"\n")   # hoặc nhiều hơn một gói
        return line.decode()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.sock.close()


def send_message(message, address, timeout, channel):
    """Gửi message tới address. Trả về (nhật ký sự kiện, nội dung bên nhận ghép được)."""
    events = []

    def log(kind, **info):
        events.append({"t": round((time.monotonic() - start) * 1000), "type": kind, **info})

    with Connection(address) as conn:
        start = time.monotonic()                          # tính giờ sau khi đã kết nối
        chunks = [message[i:i + CHUNK] for i in range(0, len(message), CHUNK)]
        for i, text in enumerate(chunks):
            seq = i % 2                                   # số thứ tự luân phiên 0, 1
            for attempt in range(1, MAX_TRIES + 1):
                # 1. Gửi gói (hoặc làm mất nó)
                lost = channel.drops("data")
                log("data", packet=i + 1, seq=seq, text=text, attempt=attempt, lost=lost)
                if not lost:
                    conn.send(f'DATA|{seq}|"{text}"')
                # 2. DỪNG và CHỜ ACK
                if wait_for_ack(conn, seq, timeout, channel, log):
                    break                                 # 3a. có ACK: sang gói tiếp theo
                log("timeout", packet=i + 1, seq=seq)     # 3b. hết giờ: vòng lặp gửi lại
            else:
                raise TimeoutError(f"Gói {i + 1} đã gửi {MAX_TRIES} lần mà không có ACK")
        log("done")
        return events, ask_result(conn)


def wait_for_ack(conn, seq, timeout, channel, log):
    """Chờ ACK đúng số seq. Trả về False nếu hết giờ."""
    deadline = time.monotonic() + timeout
    while (left := deadline - time.monotonic()) > 0:
        packet = conn.receive(left)
        if packet is None:
            break
        _, ack_seq, note = packet.split("|")
        ack_seq = int(ack_seq)
        lost = channel.drops("ack")
        expected = ack_seq == seq
        log("ack", seq=ack_seq, note=note, lost=lost, expected=expected)
        if expected and not lost:
            return True
        # ACK bị mất, hoặc ACK cũ đến muộn: bỏ qua, chờ tiếp
    return False


def ask_result(conn):
    """Hỏi bên nhận đã ghép được gì (bước kiểm tra, không đi qua kênh mất gói)."""
    conn.send("END")
    while (packet := conn.receive(3)) is not None:
        kind, _, text = packet.partition("|")
        if kind == "TEXT":                                # bỏ qua các ACK đến muộn
            return text
    raise TimeoutError("Không nhận được nội dung từ bên nhận")
