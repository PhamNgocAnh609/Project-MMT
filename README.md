# Stop-and-wait trên kênh có mất gói

Mini project học phần Mạng máy tính, đề tài T1 (ACK và truyền lại). Chương trình gửi một đoạn chữ bằng giao thức Stop-and-wait trên UDP, giả lập mất gói, và vẽ lại từng bước trên trang web.

![Tình huống mất gói DATA, bên gửi hết giờ chờ rồi gửi lại](docs/mat-data.png)

| Họ và tên | MSSV |
|---|---|
| Phạm Ngọc Ánh | 20233270 |

- Giải thích dễ hiểu: [docs/GIAI_THICH.md](docs/GIAI_THICH.md)
- Câu hỏi mạng kèm bằng chứng: [NETWORK.md](NETWORK.md)

## Kiến trúc

```mermaid
flowchart LR
  B[Trình duyệt] -- "HTTP, TCP 8000" --> S["sender: trang web + bên gửi"]
  S -- "DATA, UDP 9000" --> R["receiver: bên nhận"]
  R -- "ACK, UDP" --> S
```

| File | Việc |
|---|---|
| `sender.py` | Bên gửi: gửi gói, chờ ACK, hết giờ thì gửi lại; giả lập mất gói |
| `receiver.py` | Bên nhận: kiểm tra số thứ tự, bỏ gói trùng, trả ACK |
| `web.py` | Máy chủ web, nhận yêu cầu từ trang và gọi bên gửi |
| `index.html` | Giao diện và hình vẽ |

## Chạy bằng Python

Cần Python 3.10 trở lên. Mọi lệnh đều chạy trong thư mục này.

**Windows (Command Prompt).** Cách mở: trong File Explorer, vào thư mục này, gõ `cmd` vào thanh địa chỉ rồi nhấn Enter. Các lệnh dưới đây dùng Python 3.12 cài ở vị trí mặc định; nếu là bản khác thì đổi `Python312` (ví dụ `Python313`).

Cài thư viện (chỉ cần một lần):

```bat
"%LOCALAPPDATA%\Programs\Python\Python312\python.exe" -m pip install -r requirements-dev.txt
```

Cửa sổ 1, chạy bên nhận và để nguyên cửa sổ:

```bat
"%LOCALAPPDATA%\Programs\Python\Python312\python.exe" receiver.py
```

Cửa sổ 2, chạy trang web:

```bat
"%LOCALAPPDATA%\Programs\Python\Python312\python.exe" -m uvicorn web:app --port 8000
```

Mở http://localhost:8000. Dừng: nhấn Ctrl+C ở từng cửa sổ. Chạy test:

```bat
"%LOCALAPPDATA%\Programs\Python\Python312\python.exe" -m pytest
```

**macOS, Linux.** Các bước như trên, thay phần đường dẫn trong ngoặc kép bằng `python3`.

## Chạy bằng Docker (tuỳ chọn)

Ảnh chụp trong bài lấy từ cách chạy bằng Python ở trên. Cách chạy bằng Docker chưa được thử trên máy của sinh viên.

Cần Docker có Docker Compose (trên Windows: Docker Desktop). Mở terminal trong thư mục này:

```bash
docker compose up --build
```

Mở http://localhost:8080. Dừng: Ctrl+C rồi `docker compose down`. Xem log bên nhận: `docker compose logs -f receiver`.

## Các tình huống để demo

| Chọn trên trang | Điều sẽ thấy |
|---|---|
| Không mất gói | Gửi, ACK, gửi, ACK. Số thứ tự luân phiên 0, 1 |
| Mất gói DATA thứ 2 | Hết giờ, gửi lại. Bên nhận chỉ thấy gói một lần |
| Mất ACK thứ 2 | Hết giờ, gửi lại. Bên nhận thấy gói trùng nên bỏ đi, nhưng vẫn gửi ACK |
| Không mất gói, timeout 60 ms | Timeout ngắn hơn RTT (khoảng 100 ms): gửi thừa, nhưng nội dung vẫn đúng |
| Mất ngẫu nhiên | Tỉ lệ mất càng cao thì càng nhiều lần gửi lại |

## Giới hạn

- Việc mất gói do chương trình giả lập ở phía bên gửi, không phải mạng thật làm mất.
- Độ trễ khoảng 100 ms cũng là giả lập (biến `ACK_DELAY_MS`).
- Không giả lập gói bị lỗi bit hoặc đến sai thứ tự.
- Nội dung tối đa 60 ký tự, mỗi gói chở 4 ký tự.

## Sử dụng AI

Sinh viên dùng Claude (Anthropic) để viết mã nguồn và tài liệu, gồm cả phần trả lời trong NETWORK.md và bản nháp phần tự đánh giá. Các ảnh chụp là kết quả sinh viên tự chạy trên máy của mình.

## Tự đánh giá cá nhân

Em đã cài Python và chạy chương trình Stop-and-wait trên máy, thử các tình huống không mất gói, mất DATA, mất ACK, timeout ngắn và mất ngẫu nhiên, rồi ghi lại kết quả. Mã nguồn và tài liệu có sự hỗ trợ của AI (Claude).

Qua bài này, em hiểu bên gửi phải chờ ACK rồi mới gửi gói tiếp theo, và gửi lại khi hết timeout. Số thứ tự 0/1 giúp bên nhận bỏ gói trùng. Em cũng thấy timeout cần lớn hơn RTT, và Stop-and-wait đơn giản nhưng chậm vì phải chờ sau mỗi gói.
