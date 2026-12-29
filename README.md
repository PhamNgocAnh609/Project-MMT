# Giao thức Stop-and-wait trên TCP, kênh có mất gói

Mini project học phần Mạng máy tính, đề tài T1 (ACK và truyền lại). Chương trình gửi một đoạn chữ bằng giao thức Stop-and-wait qua một kết nối TCP, giả lập mất gói, và vẽ lại từng bước trên trang web.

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
  S -- "DATA, TCP 9000" --> R["receiver: bên nhận"]
  R -- "ACK, TCP" --> S
```

Mỗi lần nhấn **Gửi**, bên gửi mở một kết nối TCP tới bên nhận, gửi hết các gói rồi đóng kết nối. TCP là luồng byte, không giữ ranh giới giữa các gói, nên mỗi gói của bài kết thúc bằng ký tự xuống dòng.

ACK, timeout, truyền lại và số thứ tự 0/1 trong hình vẽ là của Stop-and-wait, do chương trình cài đặt ở tầng ứng dụng. TCP bên dưới cũng có ACK và truyền lại riêng, do hệ điều hành xử lý.

| File | Việc |
|---|---|
| `sender.py` | Bên gửi: gửi gói, chờ ACK, hết giờ thì gửi lại; giả lập mất gói |
| `receiver.py` | Bên nhận: kiểm tra số thứ tự, bỏ gói trùng, trả ACK |
| `web.py` | Máy chủ web, nhận yêu cầu từ trang và gọi bên gửi |
| `index.html` | Giao diện và hình vẽ |

## Danh sách API

| Phương thức, đường dẫn | Việc | Trả về |
|---|---|---|
| `GET /` | Mở trang web | `index.html` |
| `GET /health` | Kiểm tra trang web còn chạy | `{"status": "ok"}` |
| `POST /api/run` | Gửi nội dung bằng Stop-and-wait | Nhật ký từng bước, nội dung nhận được, số lần gửi, thời gian |

`POST /api/run` nhận JSON gồm `message` (1 đến 60 ký tự), `scenario` (`none`, `data`, `ack`, `random`), `timeout_ms` (50 đến 1000) và `loss_percent` (0 đến 50). Mã lỗi: 422 khi dữ liệu nhập sai, 503 khi không kết nối được với bên nhận, 504 khi bên nhận không trả lời. Tài liệu API tự sinh của FastAPI nằm ở `/docs`.

## Chạy bằng Python

Cần Python 3.10 trở lên. Mọi lệnh đều chạy trong thư mục này.

**Windows PowerShell.** Cách mở: trong File Explorer, vào thư mục này, gõ `powershell` vào thanh địa chỉ rồi nhấn Enter. Lệnh `py` có sẵn khi cài Python trên Windows.

Cài thư viện (chỉ cần một lần):

```powershell
py -m pip install -r requirements-dev.txt
```

Cửa sổ 1, chạy bên nhận và để nguyên cửa sổ:

```powershell
py receiver.py
```

Cửa sổ 2, chạy trang web:

```powershell
py -m uvicorn web:app --port 8000
```

Mở http://localhost:8000. Dừng: nhấn Ctrl+C ở từng cửa sổ. Chạy test:

```powershell
py -m pytest
```

**macOS, Linux.** Các bước như trên, thay `py` bằng `python3`.

## Chạy bằng Docker

Cần Docker có Docker Compose (trên Windows: Docker Desktop). Mở terminal trong thư mục này:

```bash
docker compose up --build
```

Mở http://localhost:8080. Dừng: Ctrl+C rồi `docker compose down`. Xem log bên nhận: `docker compose logs -f receiver`.

Ảnh dưới là lúc khởi động hai container bằng Docker Desktop trên máy Windows của sinh viên, chụp ngày 26/12 trước khi đổi kết nối sang TCP. Cách chạy và tên container không đổi.

![Hai container đã khởi động](docs/docker-up.png)

Số đo ở câu 1 đến 9 trong NETWORK.md lấy từ cách chạy bằng Python.

## Triển khai lên cloud (Render)

- Trang web: https://project-mmt-stop-and-wait-20233270.onrender.com
- Kiểm tra sức khoẻ: https://project-mmt-stop-and-wait-20233270.onrender.com/health

```mermaid
flowchart LR
  B[Trình duyệt] -- "HTTPS, TCP 443" --> P["Proxy của Render"]
  P -- "HTTP, cổng PORT" --> S
  subgraph C["Một container trên Render"]
    S["web + bên gửi"] -- "DATA, TCP 9000 qua 127.0.0.1" --> R["bên nhận"]
    R -- "ACK, TCP" --> S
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

Chạy thử trên cloud, mất ACK thứ 2: 5 gói, gửi 6 lần, mất 809 ms, nội dung nhận được vẫn đúng.

![Trang web chạy trên Render](docs/cloud-web.png)

**Giới hạn**

- Dịch vụ ngủ sau 15 phút không có ai truy cập. Lần mở tiếp theo phải chờ container khởi động: đo được 13,8 giây (câu 15 trong NETWORK.md), còn Render cho biết có thể tới khoảng một phút. Vì vậy cần mở trước khi demo.
- Gói miễn phí có 750 giờ chạy mỗi tháng.
- Trên cloud, kết nối TCP giữa bên gửi và bên nhận chỉ đi trong một container. Việc mất gói và độ trễ 100 ms vẫn là giả lập, không phải mạng Internet thật.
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

- Việc mất gói do chương trình giả lập ở phía bên gửi, không phải mạng thật làm mất. Nếu mạng thật làm mất gói thì TCP bên dưới tự gửi lại trước khi chương trình thấy.
- TCP thật gửi nhiều gói theo cửa sổ trượt. Stop-and-wait tương ứng với trường hợp cửa sổ chỉ có một gói.
- Không dùng NACK. Bên gửi chỉ dựa vào ACK và timeout.
- Độ trễ khoảng 100 ms cũng là giả lập (biến `ACK_DELAY_MS`).
- Không giả lập gói bị lỗi bit hoặc đến sai thứ tự.
- Nội dung tối đa 60 ký tự, mỗi gói chở 4 ký tự.

## Hướng cải tiến

- Tự tính timeout từ RTT đo được, giống cách TCP làm.
- Cài đặt Go-Back-N và Selective Repeat để so sánh hiệu suất với Stop-and-wait.
- Thêm mã kiểm tra (checksum) và giả lập gói bị lỗi bit.

## Tự đánh giá cá nhân

Em đã cài Python và chạy chương trình Stop-and-wait trên máy, thử các tình huống không mất gói, mất DATA, mất ACK, timeout ngắn và mất ngẫu nhiên, rồi ghi lại kết quả. Em cũng đã bắt gói bằng Wireshark, chạy chương trình bằng Docker và đưa lên Render. 

Qua bài này, em hiểu bên gửi phải chờ ACK rồi mới gửi gói tiếp theo, và gửi lại khi hết timeout. Số thứ tự 0/1 giúp bên nhận bỏ gói trùng. Em cũng thấy timeout cần lớn hơn RTT, và Stop-and-wait đơn giản nhưng chậm vì phải chờ sau mỗi gói.
