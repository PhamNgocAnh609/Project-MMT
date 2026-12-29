# Câu hỏi mạng

Số liệu trong bài lấy từ các lần chạy trên một máy Windows (xem [README](README.md)): câu 1 đến 9 chạy bằng Python, câu 10 đến 12 chạy bằng Docker, câu 13 đến 15 dùng bản trên cloud. Ảnh ở câu 10 đến 15 chụp ngày 26/12, trước khi đổi kết nối giữa bên gửi và bên nhận sang TCP. Mạng Docker, tên miền và HTTPS không bị ảnh hưởng bởi thay đổi này. Nội dung gửi là "Ngoc Anh 20233270", chia thành 5 gói, mỗi gói tối đa 4 ký tự: "Ngoc", " Anh", " 202", "3327", "0".

## 1. Ứng dụng dùng TCP ở đâu?

```powershell
netstat -ano | findstr ":8000 :9000"
```

![Kết quả netstat](docs/netstat.png)

| Kết nối | Giao thức | Cổng |
|---|---|---|
| Trình duyệt tới trang web | HTTP trên TCP | 8000 |
| Bên gửi tới bên nhận | Stop-and-wait trên TCP | 9000 |

- Cả hai cổng đều ở trạng thái LISTENING, tức là đang chờ kết nối. TCP phải bắt tay ba bước rồi mới gửi dữ liệu.
- Mỗi lần nhấn Gửi là một kết nối TCP mới tới cổng 9000, gửi xong thì đóng.
- Dòng `127.0.0.1:60788` tới `127.0.0.1:9000` ở trạng thái TIME_WAIT là kết nối của lần Gửi vừa xong. Bên gửi chủ động đóng trước, nên phía nó chờ thêm một lúc rồi mới xoá hẳn kết nối.
- Cặp cổng 60787 và 8000 là kết nối giữa trình duyệt và trang web. Trang web đã đóng phía của mình (FIN_WAIT_2), còn trình duyệt chưa đóng (CLOSE_WAIT).

Có hai lớp ACK, cần phân biệt:

| | ACK của TCP | ACK của Stop-and-wait trong bài |
|---|---|---|
| Nơi xử lý | Hệ điều hành | Chương trình (`sender.py`, `receiver.py`) |
| Đánh số | Theo byte | Theo gói, 0 hoặc 1 |
| Gửi trước khi phải chờ | Nhiều gói, theo cửa sổ trượt | Một gói |
| Timeout | RTO, tự tính từ RTT đo được | Người dùng nhập |
| Đơn vị truyền | Segment | Gói DATA, mỗi gói nằm trong một segment |

## 2. Khi không mất gói

![Không mất gói](docs/khong-mat.png)

- Mỗi gói chỉ được gửi sau khi có ACK của gói trước. Số thứ tự luân phiên 0, 1, 0, 1, 0.
- Gửi 5 gói, 5 lần, không gửi lại lần nào, tổng cộng 555 ms.
- RTT đo được ở gói đầu là 105 ms, tính từ lúc gửi DATA 0 (0 ms) tới lúc nhận ACK 0. Các gói sau khoảng 112 ms. Phần lớn là 100 ms trễ do chương trình giả lập.
- Tổng thời gian gần bằng 5 lần RTT, vì bên gửi phải chờ một RTT cho mỗi gói.

## 3. Khi mất gói DATA

![Mất gói DATA thứ 2](docs/mat-data.png)

- DATA 1 " Anh" gửi lúc 111 ms nhưng bị mất. Bên nhận không biết gì nên không trả ACK.
- Lúc 416 ms, sau khoảng 300 ms chờ, bên gửi hết giờ và gửi lại đúng gói đó. ACK 1 về lúc 529 ms.
- Tổng cộng 6 lần gửi cho 5 gói, mất 866 ms. So với khi không mất gói, chậm hơn 311 ms, gần bằng một lần timeout.
- Nội dung nhận được vẫn đúng.

## 4. Khi mất ACK

![Mất ACK thứ 2](docs/mat-ack.png)

- Bên nhận đã nhận DATA 1 " Anh", nhưng ACK 1 bị mất lúc 226 ms. Lúc 419 ms bên gửi hết giờ và gửi lại. ACK 1 về lúc 531 ms.
- Tổng cộng 6 lần gửi cho 5 gói, mất 869 ms, gần giống khi mất DATA (866 ms).
- Bên gửi không phân biệt được mất DATA với mất ACK, vì cả hai đều chỉ là hết giờ. Nó gửi lại.
- Bên nhận đang chờ số 0 mà lại nhận số 1, nên biết đây là gói trùng và bỏ nội dung đi. Nếu không có số thứ tự, nó sẽ ghép thành "Ngoc Anh Anh".
- Bên nhận vẫn gửi ACK cho gói trùng. Nếu không, bên gửi sẽ gửi lại mãi.

## 5. Khi timeout ngắn hơn RTT

Chọn "Không mất gói", đặt timeout 60 ms.

![Không mất gói, timeout 60 ms](docs/timeout-60.png)

| Timeout | Số lần gửi lại | Tổng thời gian |
|---|---|---|
| 300 ms | 0 | 555 ms |
| 60 ms | 5 | 545 ms |

- RTT khoảng 105 ms, lớn hơn 60 ms. Bên gửi hết giờ khi ACK còn đang trên đường về, nên gửi lại dù không có gói nào mất.
- Nội dung vẫn đúng nhờ số thứ tự, nhưng phải gửi 10 lần cho 5 gói, gấp đôi mức cần thiết.
- Tổng thời gian gần như không đổi, vì ACK của lần gửi đầu vẫn về sau khoảng một RTT. Gửi lại sớm không làm nhanh hơn, chỉ phí đường truyền.
- Các dòng "ACK cũ đến muộn" là ACK của gói trùng. Bên gửi đang chờ số khác nên bỏ qua.
- Vì vậy timeout nên lớn hơn RTT một chút.

## 6. Khi mất gói ngẫu nhiên

![Mất ngẫu nhiên 30%](docs/mat-ngau-nhien.png)

Kết quả đo: tỉ lệ mất đặt là 30%, 5 gói, gửi tổng cộng 10 lần (5 lần gửi lại), mất 2093 ms. Có 4 gói DATA và 1 ACK bị mất. Trung bình 10/5 = 2,0 lần gửi mỗi gói.

- Một lần gửi chỉ thành công khi cả DATA và ACK đều không mất, xác suất là (1 − p)².
- Số lần gửi lại tuân theo phân bố hình học, nên trung bình mỗi gói cần 1/(1 − p)² lần gửi. Với p = 30%, giá trị này là 1/0,49 ≈ 2,04.
- Số đo 2,0 rất gần 2,04. Tuy vậy một lần chạy chỉ có 5 gói, nên chạy lại có thể ra số khác nhiều.

## 7. Hiệu suất của Stop-and-wait

Công thức: U = (L/R) / (RTT + L/R). Ví dụ gói L = 1000 byte, đường truyền R = 100 Mb/s, RTT = 110 ms, gần với số đo ở câu 2:

- L/R = 8000 / 100 000 000 giây = 0,08 ms
- U = 0,08 / (110 + 0,08) ≈ 0,073%
- Ở công thức này RTT chưa gồm thời gian đẩy gói L/R. Nếu tính RTT từ lúc bắt đầu gửi tới lúc nhận xong ACK thì U = (L/R) / RTT. Hai cách cho kết quả gần như nhau vì L/R rất nhỏ.

Bên gửi gần như chỉ ngồi chờ. Vì vậy TCP thật dùng cửa sổ trượt: gửi nhiều gói rồi mới chờ ACK. Go-Back-N và Selective Repeat cũng gửi N gói liên tiếp trước khi chờ, nên hiệu suất tăng khoảng N lần cho tới khi đầy đường truyền.

## 8. Trong Wireshark, một lần gửi trông thế nào?

**Cách bắt gói**

1. Bật `receiver.py` và trang web bằng Python như README.
2. Mở Wireshark, gõ `tcp port 9000` vào ô lọc bắt gói (capture filter).
3. Nhấp đúp vào **Adapter for loopback traffic capture**.
4. Trên http://localhost:8000 chọn **Mất ACK thứ 2**, timeout 300, nhấn **Gửi** đúng một lần.
5. Nhấn nút vuông đỏ để dừng.
6. **File > Save As**, lưu tên `week2.pcapng`.

![Danh sách gói khi mất ACK thứ 2](docs/wireshark-mat-ack.png)

File bắt gói: [network/week2.pcapng](network/week2.pcapng), tổng cộng 35 gói.

| Giai đoạn | Thấy trong Wireshark |
|---|---|
| Thiết lập kết nối | SYN, SYN-ACK, ACK: bắt tay ba bước |
| Trao đổi dữ liệu | 14 gói có `Len` lớn hơn 0: 6 DATA, 6 ACK của bài, 1 END, 1 TEXT |
| ACK của TCP | Các gói `[ACK]` có `Len=0`, do hệ điều hành tự gửi |
| Đóng kết nối | FIN ở cả hai chiều |

- Lọc `tcp.len > 0` để chỉ xem 14 gói chở dữ liệu của bài.
- Bên nhận luôn dùng cổng 9000. Cổng của bên gửi (57678) do hệ điều hành chọn tạm, nên mỗi lần chạy một khác.
- `Seq` và `Ack` của TCP đếm theo byte. Ví dụ gói `DATA|0|"Ngoc"` dài 14 byte, tính cả ký tự xuống dòng, nên `Ack` của TCP tăng từ 1 lên 15. Số 0 và 1 trong `DATA|0`, `ACK|0` là của chương trình, nằm trong nội dung.
- Gói 28 là gói END. Wireshark đoán nhầm nội dung của nó là giao thức TPKT nên ghi "Continuation". Đây vẫn là gói TCP của bài, xem ở câu 9 sẽ thấy chữ `END`.
- Đây là loopback: gói không ra khỏi máy, nên không có địa chỉ MAC như trên Wi-Fi.

## 9. Mất ACK trông thế nào trong Wireshark?

Nhấp phải một gói, chọn **Follow > TCP Stream** để xem toàn bộ nội dung đã trao đổi:

![Nội dung kết nối TCP khi mất ACK thứ 2](docs/wireshark-goi.png)

| Số gói | Nội dung | Thời điểm |
|---|---|---|
| 8 | `DATA\|1\|" Anh"` lần 1 | 109 ms |
| 10 | `ACK\|1\|NEW` | 221 ms |
| 12 | `DATA\|1\|" Anh"` lần 2 | 414 ms |
| 14 | `ACK\|1\|DUP` | 526 ms |

- Hai lần gửi `DATA|1` cách nhau khoảng 305 ms, gần bằng timeout 300 ms.
- Wireshark không ghi "TCP Retransmission" ở lần gửi thứ hai, vì đây là lần gửi lại của Stop-and-wait trong chương trình. Với TCP, nó là dữ liệu mới, có `Seq` mới.
- Wireshark vẫn thấy `ACK|1|NEW`, dù tình huống đang chọn là mất ACK này. Lý do: việc mất gói là giả lập. ACK đã về tới máy, nhưng bên gửi cố ý bỏ qua.
- Khi chọn "Mất gói DATA", gói bị mất không hề xuất hiện trong Wireshark, vì chương trình không gửi nó ra.
- MSSV 20233270 nằm trong nội dung gói TEXT ở cuối.

## 10. Hai container nằm trên mạng nào?

Mở Docker Desktop, chờ nó báo đang chạy, rồi chạy trong thư mục code:

```bat
docker compose up --build -d
```

Mở http://localhost:8080 và nhấn **Gửi** một lần.

```bat
docker network inspect stop-and-wait_default
```

Phần đầu, có subnet và gateway:

![Subnet và gateway của mạng Docker](docs/docker-mang.png)

Phần sau, có IP của từng container:

![IP của hai container](docs/docker-ip.png)

| Mục | Giá trị |
|---|---|
| Subnet | 172.18.0.0/16 |
| Gateway | 172.18.0.1 |
| IP của sender | 172.18.0.3 |
| IP của receiver | 172.18.0.2 |

- Docker tạo một switch ảo (bridge) và cắm cả hai container vào đó.
- Subnet này thuộc dải địa chỉ private 172.16.0.0/12 (từ 172.16.0.0 đến 172.31.255.255).
- Địa chỉ private chỉ có ý nghĩa bên trong một mạng. Vì vậy hai máy khác nhau có thể có container trùng IP mà không xung đột.

## 11. Bên gửi tìm bên nhận bằng cách nào?

Chạy từng lệnh một, chờ lệnh đầu xong rồi mới dán lệnh sau:

```bat
docker compose exec -T sender getent hosts receiver
```

```bat
docker compose exec -T sender cat /etc/resolv.conf
```

![Tên receiver được đổi thành 172.18.0.2](docs/docker-dns-ten.png)

(Dòng thứ hai trong ảnh trên là lệnh sau bị dán sớm, chưa chạy. Kết quả của lệnh đó ở ảnh dưới.)

![DNS server trong container là 127.0.0.11](docs/docker-dns.png)

- Trong `compose.yaml`, bên gửi chỉ biết tên `receiver`, không biết IP.
- DNS server trong container là 127.0.0.11, tức DNS có sẵn của Docker. Nó đổi tên `receiver` thành 172.18.0.2, trùng với IP ở câu 10.
- Tên nào Docker không biết thì nó hỏi tiếp DNS server bên ngoài, ở đây là 192.168.65.7 (dòng `ExtServers`).
- Không dùng `127.0.0.1` được, vì trong container địa chỉ này chỉ chính container đó. Bên nhận nằm ở container khác.

## 12. Vì sao mở được trang ở cổng 8080, còn cổng 9000 thì không?

```bat
docker compose ps
```

![Kết quả docker compose ps](docs/docker-ps.png)

- Phần `0.0.0.0:8080->8000/tcp` của sender là port forwarding: Docker chuyển kết nối tới cổng 8080 của máy vào cổng 8000 của container. Ý tưởng giống NPAT trên router: dựa vào số cổng để biết chuyển gói vào máy nào bên trong.
- Receiver không có dòng nào như vậy, nên cổng TCP 9000 chỉ dùng được bên trong mạng Docker. Chỉ mở cổng thật sự cần.
- Chữ `healthy` của sender nghĩa là Docker gọi `/health` trong container và nhận được trả lời.
- Trong container, web phải nghe ở `0.0.0.0`. Nếu nghe ở `127.0.0.1` thì nó chỉ nhận kết nối từ chính container, và port forwarding sẽ không vào được.


## 13. Tên miền trỏ tới đâu?

Trang trên cloud: https://project-mmt-stop-and-wait-20233270.onrender.com

```bat
C:\Windows\System32\nslookup.exe project-mmt-stop-and-wait-20233270.onrender.com
```

![Kết quả nslookup](docs/cloud-dns.png)

- DNS server đã trả lời là 192.168.0.1, một địa chỉ private trong mạng nhà, thường là router. Nó hỏi hộ các DNS server khác, nên kết quả ghi "Non-authoritative answer".
- Tên miền của bài là bí danh (CNAME), đi qua hai bước: tới `gcp-us-west1-1.origin.onrender.com`, rồi tới `gcp-us-west1-1.origin.onrender.com.cdn.cloudflare.net`. Tên cuối có hai địa chỉ IPv4 (bản ghi A): 216.24.57.16 và 216.24.57.18.
- Đây là địa chỉ của máy chủ trung gian (proxy) đứng trước Render, không phải của container. Tên cuối thuộc `cdn.cloudflare.net`, tức mạng của Cloudflare. Trình duyệt kết nối tới cổng 443, còn chương trình trong container nghe ở cổng khác, do Render đặt trong biến `PORT`. Proxy đứng giữa và chuyển yêu cầu vào.
- Ở câu 11, tên `receiver` chỉ DNS của Docker biết. Tên miền này thì DNS công khai trên Internet trả lời được.

## 14. HTTPS bảo vệ những gì?

**Cách bắt gói**

1. Mở trang trên cloud một lần để dịch vụ thức dậy.
2. Trong Wireshark, bắt gói trên **Wi-Fi** (hoặc Ethernet nếu cắm dây).
3. Chạy hai lệnh:

```bat
C:\Windows\System32\ipconfig.exe /flushdns
C:\Windows\System32\curl.exe -4 https://project-mmt-stop-and-wait-20233270.onrender.com/health
```

4. Dừng bắt.
5. Lọc `dns.qry.name contains "20233270" or ip.addr == 216.24.57.0/24` (dải chứa hai địa chỉ ở câu 13).
6. **File > Export Specified Packets**, chọn **Displayed**, lưu tên `week3.pcapng`.

![Danh sách gói khi gọi /health trên cloud](docs/cloud-wireshark.png)

File bắt gói: [network/week3.pcapng](network/week3.pcapng).

| Bước | Số gói | Thấy trong Wireshark |
|---|---|---|
| 1. DNS | 3, 4 | Hỏi 192.168.0.1 và nhận trả lời có CNAME, sau 58 ms |
| 2. Bắt tay TCP | 5, 6, 7 | SYN, SYN-ACK, ACK tới 216.24.57.16 cổng 443. RTT khoảng 47 ms |
| 3. Bắt tay TLS | 8, 10 | Client Hello có tên miền trong SNI, rồi Server Hello |
| 4. HTTP | 17, 19 trở đi | Chỉ thấy "Application Data", đã mã hoá |

- Số gói lấy theo ảnh. File `week3.pcapng` chỉ giữ 26 gói liên quan, nên từ gói 16 trở đi số trong file nhỏ hơn 3.
- Gói 1 và 2 thuộc kết nối mà trình duyệt Edge đã mở từ trước (cổng 63708), không phải của lệnh curl (cổng 55544).
- Phiên bản là TLS 1.3 (cột Protocol ghi `TLSv1.3`).
- Cần 2 RTT trước khi gửi byte HTTP đầu tiên, chưa tính DNS: 1 RTT cho TCP và 1 RTT cho TLS 1.3. TLS 1.2 cần thêm 1 RTT nữa.
- Chứng chỉ, xem bằng cách nhấn biểu tượng cạnh địa chỉ web trong trình duyệt: cấp cho `onrender.com`, cấp bởi Google Trust Services (WE1), có hạn từ 20/11/2026 đến 18/02/2027. Chứng chỉ mang tên của Render vì proxy là nơi kết thúc TLS, không phải container.

![Chứng chỉ của trang trên cloud](docs/cloud-chung-chi.png)

- Người nghe lén vẫn thấy IP, tên miền, thời điểm và dung lượng, nhưng không đọc được đường dẫn `/health` và nội dung trả lời.
- So với `week2.pcapng`: kết nối TCP giữa bên gửi và bên nhận không mã hoá, nên đọc được nguyên chữ "Ngoc Anh 20233270".

## 15. Khởi động nguội (cold start) làm chậm ở đâu?

Để yên trang hơn 15 phút, không mở tab nào của nó. Sau đó chạy lệnh này **hai lần liên tiếp**:

```bat
C:\Windows\System32\curl.exe -4 -o NUL -s -w "dns=%{time_namelookup} tcp=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer} total=%{time_total}\n" https://project-mmt-stop-and-wait-20233270.onrender.com/health
```

![Kết quả đo hai lần](docs/cloud-cold-start.png)

Các số là giây, tính dồn từ lúc bắt đầu. Muốn biết riêng một bước thì lấy hiệu.

| Bước | Cách tính | Sau khi nghỉ | Ngay sau đó |
|---|---|---|---|
| DNS | dns | 56 ms | 120 ms |
| TCP | tcp − dns | 87 ms | 85 ms |
| TLS | tls − tcp | 141 ms | 118 ms |
| Chờ server | ttfb − tls | 13.502 ms | 310 ms |
| Tổng | total | 13.786 ms | 633 ms |

- Bước chậm hơn hẳn là "Chờ server": khoảng 13,5 giây so với 0,3 giây. DNS, TCP và TLS hai lần gần như nhau, chỉ chênh vài chục ms.
- Lý do: TCP và TLS do proxy trả lời, mà proxy luôn chạy. Container đã ngủ nên phải khởi động lại, và proxy giữ yêu cầu cho tới khi container trả lời được.
- Vì vậy nên mở trang trước vài phút khi demo.
