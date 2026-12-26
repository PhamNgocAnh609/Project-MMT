# Câu hỏi mạng

Số liệu trong bài lấy từ các lần chạy trên một máy Windows (xem [README](README.md)): câu 1 đến 9 chạy bằng Python, câu 10 đến 12 chạy bằng Docker, câu 13 đến 15 dùng bản trên cloud. Nội dung gửi là "Ngoc Anh 20233270", chia thành 5 gói, mỗi gói tối đa 4 ký tự: "Ngoc", " Anh", " 202", "3327", "0".

## 1. Ứng dụng dùng TCP và UDP ở đâu?

```bat
C:\Windows\System32\netstat.exe -ano | C:\Windows\System32\findstr.exe ":8000 :9000"
```

![Kết quả netstat](docs/netstat.png)

| Kết nối | Giao thức | Cổng |
|---|---|---|
| Trình duyệt tới trang web | HTTP trên TCP | 8000 |
| Bên gửi tới bên nhận | UDP | 9000 |

- Trang web cần đến nơi đầy đủ và đúng thứ tự. TCP đã lo việc đó.
- Phần Stop-and-wait dùng UDP vì UDP không có ACK và không truyền lại. Chương trình phải tự làm hai việc này, và đó là nội dung của đề tài.
- Cổng TCP có trạng thái LISTENING vì TCP phải thiết lập kết nối. Cổng UDP không có trạng thái vì UDP không có kết nối.

## 2. Khi không mất gói

![Không mất gói](docs/khong-mat.png)

- Mỗi gói chỉ được gửi sau khi có ACK của gói trước. Số thứ tự luân phiên 0, 1, 0, 1, 0.
- Gửi 5 gói, 5 lần, không gửi lại lần nào, tổng cộng 531 ms.
- RTT đo được ở gói đầu là 110 ms, tính từ lúc gửi DATA 0 (0 ms) tới lúc nhận ACK 0 (110 ms). Phần lớn là 100 ms trễ do chương trình giả lập.
- Tổng thời gian gần bằng 5 lần RTT, vì bên gửi phải chờ một RTT cho mỗi gói.

## 3. Khi mất gói DATA

![Mất gói DATA thứ 2](docs/mat-data.png)

- DATA 1 " Anh" gửi lúc 94 ms nhưng bị mất. Bên nhận không biết gì nên không trả ACK.
- Lúc 407 ms, sau khoảng 300 ms chờ, bên gửi hết giờ và gửi lại đúng gói đó. ACK 1 về lúc 500 ms.
- Tổng cộng 6 lần gửi cho 5 gói, mất 844 ms. So với khi không mất gói, chậm hơn 313 ms, gần bằng một lần timeout.
- Nội dung nhận được vẫn đúng.

## 4. Khi mất ACK

![Mất ACK thứ 2](docs/mat-ack.png)

- Bên nhận đã nhận DATA 1 " Anh", nhưng ACK 1 bị mất lúc 219 ms. Lúc 407 ms bên gửi hết giờ và gửi lại. ACK 1 về lúc 516 ms.
- Tổng cộng 6 lần gửi cho 5 gói, mất 829 ms, gần giống khi mất DATA (844 ms).
- Bên gửi không phân biệt được mất DATA với mất ACK, vì cả hai đều chỉ là hết giờ. Nó gửi lại.
- Bên nhận đang chờ số 0 mà lại nhận số 1, nên biết đây là gói trùng và bỏ nội dung đi. Nếu không có số thứ tự, nó sẽ ghép thành "Ngoc Anh Anh".
- Bên nhận vẫn gửi ACK cho gói trùng. Nếu không, bên gửi sẽ gửi lại mãi.

## 5. Khi timeout ngắn hơn RTT

Chọn "Không mất gói", đặt timeout 60 ms.

![Không mất gói, timeout 60 ms](docs/timeout-60.png)

| Timeout | Số lần gửi lại | Tổng thời gian |
|---|---|---|
| 300 ms | 0 | 531 ms |
| 60 ms | 5 | 531 ms |

- RTT khoảng 110 ms, lớn hơn 60 ms. Bên gửi hết giờ khi ACK còn đang trên đường về, nên gửi lại dù không có gói nào mất.
- Nội dung vẫn đúng nhờ số thứ tự, nhưng phải gửi 10 lần cho 5 gói, gấp đôi mức cần thiết.
- Tổng thời gian vẫn là 531 ms, vì ACK của lần gửi đầu vẫn về sau khoảng một RTT. Gửi lại sớm không làm nhanh hơn, chỉ phí đường truyền.
- ACK 0 về lúc 172 ms là ACK cũ của gói trùng. Bên gửi đang chờ ACK 1 nên bỏ qua.
- Vì vậy timeout nên lớn hơn RTT một chút.

## 6. Khi mất gói ngẫu nhiên

![Mất ngẫu nhiên 30%](docs/mat-ngau-nhien.png)

Kết quả đo: tỉ lệ mất 30%, 5 gói, gửi tổng cộng 9 lần (4 lần gửi lại), mất 1765 ms. Có 2 gói DATA và 2 ACK bị mất. Trung bình 9/5 = 1,8 lần gửi mỗi gói.

- Một lần gửi chỉ thành công khi cả DATA và ACK đều không mất, xác suất là (1 − p)².
- Vì vậy trung bình mỗi gói cần 1/(1 − p)² lần gửi. Với p = 30%, giá trị này là 1/0,49 ≈ 2,04.
- Số đo 1,8 khá gần 2,04 nhưng không bằng, vì một lần chạy chỉ có 5 gói nên kết quả phụ thuộc nhiều vào may rủi.

## 7. Hiệu suất của Stop-and-wait

Công thức: U = (L/R) / (RTT + L/R). Ví dụ gói L = 1000 byte, đường truyền R = 100 Mb/s, RTT = 110 ms như đo ở câu 2:

- L/R = 8000 / 100 000 000 giây = 0,08 ms
- U = 0,08 / (110 + 0,08) ≈ 0,073%

Bên gửi gần như chỉ ngồi chờ. Go-Back-N và Selective Repeat khắc phục bằng cách gửi N gói liên tiếp trước khi chờ, nên hiệu suất tăng khoảng N lần cho tới khi đầy đường truyền.

## 8. Trong Wireshark, một gói của bài gồm những phần nào?

**Cách bắt gói**

1. Bật `receiver.py` và trang web bằng Python như README.
2. Mở Wireshark, gõ `udp port 9000` vào ô lọc bắt gói (capture filter).
3. Nhấp đúp vào **Adapter for loopback traffic capture**.
4. Trên http://localhost:8000 chọn **Mất ACK thứ 2**, timeout 300, nhấn **Gửi** đúng một lần.
5. Nhấn nút vuông đỏ để dừng. Danh sách nên có 14 gói: 6 DATA, 6 ACK, 1 END, 1 TEXT.
6. **File > Save As**, lưu tên `week2.pcapng`.

![Chi tiết gói 14, gói TEXT](docs/wireshark-goi.png)

File bắt gói: [network/week2.pcapng](network/week2.pcapng). MSSV 20233270 nằm trong nội dung gói TEXT.

| Lớp | Phần đầu gói | Giá trị |
|---|---|---|
| Mạng | IPv4 | 127.0.0.1 tới 127.0.0.1 |
| Giao vận | UDP, 8 byte | cổng nguồn 9000, cổng đích 52591, Length 30 |
| Ứng dụng | nội dung | `TEXT\|Ngoc Anh 20233270`, 22 byte |

- Trường Length của UDP tính cả 8 byte phần đầu, nên bằng 8 + 22 = 30. Trong ảnh, đó là hai byte `00 1e` ở dòng `0010`.
- Bên nhận luôn dùng cổng 9000. Cổng của bên gửi do hệ điều hành chọn tạm, nên mỗi lần chạy một khác.
- Đây là loopback: gói không ra khỏi máy, nên không có địa chỉ MAC như trên Wi-Fi.
- UDP không có số thứ tự và không có ACK. Chữ `DATA|1` và `ACK|1` là do chương trình tự ghi vào nội dung.

## 9. Mất ACK trông thế nào trong Wireshark?

![Danh sách 14 gói trong Wireshark khi mất ACK thứ 2](docs/wireshark-mat-ack.png)

| Số gói | Nội dung | Thời điểm |
|---|---|---|
| 3 | `DATA\|1\| Anh` lần 1 | 106 ms |
| 4 | `ACK\|1\|NEW` | 207 ms |
| 5 | `DATA\|1\| Anh` lần 2 | 403 ms |
| 6 | `ACK\|1\|DUP` | 516 ms |

- Hai lần gửi `DATA|1` cách nhau khoảng 296 ms, gần bằng timeout 300 ms.
- Wireshark vẫn thấy `ACK|1|NEW` (gói 4), dù tình huống đang chọn là mất ACK này. Lý do: việc mất gói là giả lập. ACK đã về tới máy, nhưng bên gửi cố ý bỏ qua.
- Khi chọn "Mất gói DATA", gói bị mất không hề xuất hiện trong Wireshark, vì chương trình không gửi nó ra.
- Cột Delta của gói 5 chỉ là 196 ms vì tính từ gói 4 (ACK), không phải từ lần gửi trước.
- Bắt tay TCP không xuất hiện ở đây, vì UDP gửi ngay mà không thiết lập kết nối.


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

- Phần `0.0.0.0:8080->8000/tcp` của sender là port forwarding: Docker chuyển kết nối tới cổng 8080 của máy vào cổng 8000 của container. Ý tưởng giống bảng NAT/PAT trên router.
- Receiver không có dòng nào như vậy, nên UDP 9000 chỉ dùng được bên trong mạng Docker. Chỉ mở cổng thật sự cần.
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
- So với `week2.pcapng`: gói UDP của chương trình không mã hoá, nên đọc được nguyên chữ "Ngoc Anh 20233270".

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
