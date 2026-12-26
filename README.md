# Stop-and-wait trên kênh có mất gói

Mini project học phần Mạng máy tính, đề tài T1 (ACK và truyền lại). Chương trình gửi một đoạn chữ bằng giao thức Stop-and-wait trên UDP, giả lập mất gói, và vẽ lại từng bước trên trang web.

![Tình huống mất gói DATA, bên gửi hết giờ chờ rồi gửi lại](docs/mat-data.png)

| Họ và tên | MSSV |
|---|---|
| Phạm Ngọc Ánh | 20233270 |

- Giải thích dễ hiểu: [docs/GIAI_THICH.md](docs/GIAI_THICH.md)
- Câu hỏi mạng kèm bằng chứng: [NETWORK.md](NETWORK.md)
- File bắt gói: [week2.pcapng](network/week2.pcapng) (chạy trên máy), [week3.pcapng](network/week3.pcapng) (bản cloud)
- Bản chạy trên cloud: https://project-mmt-stop-and-wait-20233270.onrender.com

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

## Chạy bằng Docker

Cần Docker có Docker Compose (trên Windows: Docker Desktop). Mở terminal trong thư mục này:

```bash
docker compose up --build
```

Mở http://localhost:8080. Dừng: Ctrl+C rồi `docker compose down`. Xem log bên nhận: `docker compose logs -f receiver`.

Đã chạy thử bằng Docker Desktop trên máy Windows của sinh viên. Lần chạy dưới đây không mất gói: 5 gói, gửi 5 lần, mất 532 ms, gần bằng khi chạy bằng Python (531 ms). Các ảnh ở câu 1 đến 9 trong NETWORK.md lấy từ cách chạy bằng Python.

![Hai container đã khởi động](docs/docker-up.png)

![Trang web chạy bằng Docker ở cổng 8080](docs/docker-web.png)

## Triển khai lên cloud (Render)

- Trang web: https://project-mmt-stop-and-wait-20233270.onrender.com
- Kiểm tra sức khoẻ: https://project-mmt-stop-and-wait-20233270.onrender.com/health

```mermaid
flowchart LR
  B[Trình duyệt] -- "HTTPS, TCP 443" --> P["Proxy của Render"]
  P -- "HTTP, cổng PORT" --> S
  subgraph C["Một container trên Render"]
    S["web + bên gửi"] -- "DATA, UDP 9000 qua 127.0.0.1" --> R["bên nhận"]
    R -- "ACK, UDP" --> S
  end
  G["GitHub: Dockerfile"] -. "Render tải code về để build" .-> C
```

Render chỉ đưa một cổng HTTP ra Internet, và dịch vụ web miễn phí không nhận được kết nối từ mạng nội bộ của Render. Vì vậy trên cloud, bên gửi và bên nhận chạy chung một container. Khi chạy bằng Docker Compose trên máy, chúng vẫn là hai container riêng.

**Cài đặt.** Trên Render chọn **New > Web Service**, rồi dán URL của repo công khai: `https://github.com/PhamNgocAnh609/Project-MMT`.

| Mục | Giá trị |
|---|---|
| Name | `Project-MMT-stop-and-wait-20233270` |
| Branch | `main` |
| Language | Docker |
| Instance type | Free |
| Health Check Path | `/health` |
| Biến môi trường | Không cần thêm. Render tự đặt `PORT` |
| Secret | Không có |

Lần triển khai đầu tiên thành công ngày 26/12/2026. Log cho thấy Render gọi `/health` đều đặn và nhận mã 200:

![Triển khai thành công trên Render](docs/cloud-deploy.png)

Chạy thử trên cloud, mất ACK thứ 2: 5 gói, gửi 6 lần, mất 804 ms, nội dung nhận được vẫn đúng.

![Trang web chạy trên Render](docs/cloud-web.png)

**Giới hạn**

- Dịch vụ ngủ sau 15 phút không có ai truy cập. Lần mở tiếp theo phải chờ container khởi động: đo được 13,8 giây (câu 15 trong NETWORK.md), còn Render cho biết có thể tới khoảng một phút. Vì vậy cần mở trước khi demo.
- Gói miễn phí có 750 giờ chạy mỗi tháng.
- Trên cloud, gói UDP chỉ đi trong một container. Việc mất gói và độ trễ 100 ms vẫn là giả lập, không phải mạng Internet thật.
- `/health` chỉ cho biết trang web còn chạy, không kiểm tra bên nhận.

**Cập nhật.** Sau khi đổi code trên GitHub, nếu Render không tự triển khai lại thì vào dịch vụ, chọn **Manual Deploy > Deploy latest commit**.

**Quay về bản cũ.** Vào trang **Deploys**, tìm lần triển khai tốt gần đây, nhấn **Rollback**. Với gói miễn phí, bản build cũ chỉ giữ 7 ngày. Nếu không còn, chọn **Manual Deploy > Deploy a specific commit** và nhập mã commit cũ.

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

Sinh viên dùng Claude (Anthropic) để viết mã nguồn và tài liệu, gồm cả phần trả lời trong NETWORK.md và bản nháp phần tự đánh giá. Claude cũng hướng dẫn từng bước khi dùng Wireshark, Docker và Render. Các ảnh chụp và file bắt gói là kết quả sinh viên tự chạy trên máy của mình.

## Tự đánh giá cá nhân

Em đã cài Python và chạy chương trình Stop-and-wait trên máy, thử các tình huống không mất gói, mất DATA, mất ACK, timeout ngắn và mất ngẫu nhiên, rồi ghi lại kết quả. Em cũng đã bắt gói bằng Wireshark, chạy chương trình bằng Docker và đưa lên Render. Mã nguồn và tài liệu có sự hỗ trợ của AI (Claude).

Qua bài này, em hiểu bên gửi phải chờ ACK rồi mới gửi gói tiếp theo, và gửi lại khi hết timeout. Số thứ tự 0/1 giúp bên nhận bỏ gói trùng. Em cũng thấy timeout cần lớn hơn RTT, và Stop-and-wait đơn giản nhưng chậm vì phải chờ sau mỗi gói.
