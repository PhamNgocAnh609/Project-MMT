"""BÊN GỬI: giao thức Stop-and-wait trên UDP, có giả lập mất gói."""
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


def send_message(message, address, timeout, channel):
    """Gửi message tới address. Trả về (nhật ký sự kiện, nội dung bên nhận ghép được)."""
    events = []
    start = time.monotonic()

    def log(kind, **info):
        events.append({"t": round((time.monotonic() - start) * 1000), "type": kind, **info})

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        chunks = [message[i:i + CHUNK] for i in range(0, len(message), CHUNK)]
        for i, text in enumerate(chunks):
            seq = i % 2                                   # số thứ tự luân phiên 0, 1
            for attempt in range(1, MAX_TRIES + 1):
                # 1. Gửi gói (hoặc làm mất nó)
                lost = channel.drops("data")
                log("data", packet=i + 1, seq=seq, text=text, attempt=attempt, lost=lost)
                if not lost:
                    sock.sendto(f"DATA|{seq}|{text}".encode(), address)
                # 2. DỪNG và CHỜ ACK
                if wait_for_ack(sock, seq, timeout, channel, log):
                    break                                 # 3a. có ACK: sang gói tiếp theo
                log("timeout", packet=i + 1, seq=seq)     # 3b. hết giờ: vòng lặp gửi lại
            else:
                raise TimeoutError(f"Gói {i + 1} đã gửi {MAX_TRIES} lần mà không có ACK")
        log("done")
        return events, ask_result(sock, address)


def wait_for_ack(sock, seq, timeout, channel, log):
    """Chờ ACK đúng số seq. Trả về False nếu hết giờ."""
    deadline = time.monotonic() + timeout
    while (left := deadline - time.monotonic()) > 0:
        sock.settimeout(left)
        try:
            data, _ = sock.recvfrom(2048)
        except socket.timeout:
            break
        _, ack_seq, note = data.decode().split("|")
        ack_seq = int(ack_seq)
        lost = channel.drops("ack")
        expected = ack_seq == seq
        log("ack", seq=ack_seq, note=note, lost=lost, expected=expected)
        if expected and not lost:
            return True
        # ACK bị mất, hoặc ACK cũ đến muộn: bỏ qua, chờ tiếp
    return False


def ask_result(sock, address):
    """Hỏi bên nhận đã ghép được gì (bước kiểm tra, không đi qua kênh mất gói)."""
    sock.settimeout(3)
    sock.sendto(b"END", address)
    while True:
        kind, _, text = sock.recvfrom(4096)[0].decode().partition("|")
        if kind == "TEXT":                                # bỏ qua các ACK đến muộn
            return text
