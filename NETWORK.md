# Câu hỏi mạng

Số liệu trong bài lấy từ các lần chạy trên một máy Windows, bằng Python (xem [README](README.md)). Nội dung gửi là "Xin chao MSSV", chia thành 4 gói, mỗi gói tối đa 4 ký tự.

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

- Mỗi gói chỉ được gửi sau khi có ACK của gói trước. Số thứ tự luân phiên 0, 1, 0, 1.
- Gửi 4 gói, 4 lần, không gửi lại lần nào, tổng cộng 422 ms.
- RTT đo được ở gói đầu là 109 ms, tính từ lúc gửi DATA 0 (0 ms) tới lúc nhận ACK 0 (109 ms). Phần lớn là 100 ms trễ do chương trình giả lập.
- Tổng thời gian gần bằng 4 lần RTT, vì bên gửi phải chờ một RTT cho mỗi gói.

## 3. Khi mất gói DATA

![Mất gói DATA thứ 2](docs/mat-data.png)

- DATA 1 "chao" gửi lúc 109 ms nhưng bị mất. Bên nhận không biết gì nên không trả ACK.
- Lúc 406 ms, sau khoảng 300 ms chờ, bên gửi hết giờ và gửi lại đúng gói đó. ACK 1 về lúc 516 ms.
- Tổng cộng 5 lần gửi cho 4 gói, mất 734 ms. So với khi không mất gói, chậm hơn 312 ms, gần bằng một lần timeout.
- Nội dung nhận được vẫn đúng.

## 4. Khi mất ACK

![Mất ACK thứ 2](docs/mat-ack.png)

- Bên nhận đã nhận DATA 1 "chao", nhưng ACK 1 bị mất lúc 219 ms. Lúc 406 ms bên gửi hết giờ và gửi lại. ACK 1 về lúc 516 ms.
- Tổng cộng 5 lần gửi cho 4 gói, mất 719 ms, gần giống khi mất DATA (734 ms).
- Bên gửi không phân biệt được mất DATA với mất ACK, vì cả hai đều chỉ là hết giờ. Nó gửi lại.
- Bên nhận đang chờ số 0 mà lại nhận số 1, nên biết đây là gói trùng và bỏ nội dung đi. Nếu không có số thứ tự, nó sẽ ghép thành "Xin chaochao".
- Bên nhận vẫn gửi ACK cho gói trùng. Nếu không, bên gửi sẽ gửi lại mãi.

## 5. Khi timeout ngắn hơn RTT

Chọn "Không mất gói", đặt timeout 60 ms.

![Không mất gói, timeout 60 ms](docs/timeout-60.png)

| Timeout | Số lần gửi lại | Tổng thời gian |
|---|---|---|
| 300 ms | 0 | 422 ms |
| 60 ms | 4 | 422 ms |

- RTT khoảng 109 ms, lớn hơn 60 ms. Bên gửi hết giờ khi ACK còn đang trên đường về, nên gửi lại dù không có gói nào mất.
- Nội dung vẫn đúng nhờ số thứ tự, nhưng phải gửi 8 lần cho 4 gói, gấp đôi mức cần thiết.
- Tổng thời gian vẫn là 422 ms, vì ACK của lần gửi đầu vẫn về sau khoảng một RTT. Gửi lại sớm không làm nhanh hơn, chỉ phí đường truyền.
- ACK 0 về lúc 172 ms là ACK cũ của gói trùng. Bên gửi đang chờ ACK 1 nên bỏ qua.
- Vì vậy timeout nên lớn hơn RTT một chút.

## 6. Khi mất gói ngẫu nhiên

![Mất ngẫu nhiên 30%](docs/mat-ngau-nhien.png)

Kết quả đo: tỉ lệ mất 30%, 4 gói, gửi tổng cộng 6 lần (2 lần gửi lại), mất 1032 ms. Trung bình 6/4 = 1,5 lần gửi mỗi gói.

- Một lần gửi chỉ thành công khi cả DATA và ACK đều không mất, xác suất là (1 − p)².
- Vì vậy trung bình mỗi gói cần 1/(1 − p)² lần gửi. Với p = 30%, giá trị này là 1/0,49 ≈ 2,04.
- Số đo 1,5 thấp hơn 2,04 vì chỉ có 4 gói trong một lần chạy, nên kết quả phụ thuộc nhiều vào may rủi.

## 7. Hiệu suất của Stop-and-wait

Công thức: U = (L/R) / (RTT + L/R). Ví dụ gói L = 1000 byte, đường truyền R = 100 Mb/s, RTT = 109 ms như đo ở câu 2:

- L/R = 8000 / 100 000 000 giây = 0,08 ms
- U = 0,08 / (109 + 0,08) ≈ 0,073%

Bên gửi gần như chỉ ngồi chờ. Go-Back-N và Selective Repeat khắc phục bằng cách gửi N gói liên tiếp trước khi chờ, nên hiệu suất tăng khoảng N lần cho tới khi đầy đường truyền.
