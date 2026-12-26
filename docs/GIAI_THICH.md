# Hiểu Stop-and-wait trong 15 phút

## 1. Vấn đề

Mạng có thể làm mất gói tin, và UDP không báo cho bạn biết. Làm sao gửi một đoạn chữ mà bên nhận vẫn có đủ và đúng thứ tự?

Hãy hình dung bạn đọc số điện thoại cho bạn bè qua đường dây chập chờn. Bạn đọc một phần, **dừng**, **chờ** người kia nói "rồi", sau đó mới đọc phần tiếp theo. Nếu chờ mãi không thấy trả lời, bạn đọc lại. Đó là Stop-and-wait.

## 2. Bốn ý cần nhớ

| Ý | Giải quyết việc gì |
|---|---|
| **ACK** | Bên gửi biết gói đã tới |
| **Timeout** | Bên gửi không chờ mãi khi gói hoặc ACK bị mất |
| **Truyền lại** | Bù cho gói bị mất |
| **Số thứ tự 0/1** | Bên nhận phân biệt gói mới với gói gửi lại |

## 3. Vì sao cần số thứ tự?

Giả sử gói tới nơi nhưng **ACK bị mất**. Bên gửi không biết, nên gửi lại. Bên nhận có hai bản giống nhau. Không có số thứ tự, nó sẽ ghép cả hai: "Xin chaochao". Có số thứ tự, nó thấy đang chờ gói 0 mà lại nhận gói 1, nên biết là gói trùng và bỏ đi.

Bên nhận **vẫn phải gửi ACK cho gói trùng**. Nếu im lặng, bên gửi sẽ gửi lại mãi.

Chỉ cần hai số 0 và 1, vì mỗi lúc chỉ có một gói đang chờ ACK. Bên nhận chỉ cần phân biệt "gói này" với "gói ngay trước".

## 4. Đọc code

**Bên gửi**, hàm `send_message` trong `sender.py`:

1. Cắt nội dung thành các gói 4 ký tự.
2. Gói thứ i có số thứ tự `i % 2`: 0, 1, 0, 1...
3. Gửi gói, rồi gọi `wait_for_ack`.
4. Có ACK đúng số thì sang gói tiếp theo. Hết giờ thì vòng lặp gửi lại chính gói đó.

**Bên nhận**, hàm `handle` trong `receiver.py`:

1. Số thứ tự đúng số đang chờ: ghép nội dung, đổi số đang chờ (0 thành 1, 1 thành 0), trả ACK.
2. Số thứ tự khác: gói trùng, bỏ nội dung, vẫn trả ACK.

**Mất gói**, lớp `Channel` trong `sender.py`: "làm mất DATA" nghĩa là không gửi gói thật ra mạng. "Làm mất ACK" nghĩa là ACK đã về nhưng chương trình vờ như không thấy.

## 5. Chọn timeout thế nào?

RTT là thời gian từ lúc gửi gói tới lúc nhận ACK, ở đây khoảng 100 ms.

- **Timeout ngắn hơn RTT:** ACK đang trên đường về mà đã gửi lại, phí băng thông. Kết quả vẫn đúng nhờ số thứ tự.
- **Timeout quá dài:** khi mất gói thật, phải chờ lâu mới gửi lại.
- Nên chọn lớn hơn RTT một chút.

## 6. Nhược điểm

Bên gửi gần như chỉ ngồi chờ. Hiệu suất sử dụng đường truyền:

> U = (L/R) / (RTT + L/R)

L là kích thước gói (bit), R là tốc độ đường truyền (bit/s). Ví dụ gói 1000 byte, đường 1 Gb/s, RTT 30 ms: L/R = 8000 / 10⁹ = 0,008 ms, nên U ≈ 0,008 / 30,008 ≈ 0,027%. Đường truyền rảnh hơn 99,9% thời gian.

Cách khắc phục là gửi nhiều gói liên tiếp rồi mới chờ, tức Go-Back-N và Selective Repeat (đề tài T2).

## 7. Câu hỏi thường gặp khi demo

1. **Vì sao dùng UDP, không dùng TCP?** TCP đã tự có ACK và truyền lại, nên sẽ che mất phần cần minh hoạ. UDP không có, nên chương trình tự làm.
2. **Bên gửi có phân biệt được mất DATA với mất ACK không?** Không. Cả hai trường hợp nó chỉ thấy hết giờ, và làm giống nhau là gửi lại.
3. **ACK cũ đến muộn thì sao?** Số trên ACK khác số đang chờ, nên bên gửi bỏ qua.
4. **Mất gói 50% thì có đúng không?** Vẫn đúng, chỉ chậm hơn. Chương trình bỏ cuộc và báo lỗi nếu một gói đã gửi 30 lần.
5. **TCP khác gì?** TCP cũng dùng ACK, timeout và truyền lại, nhưng đánh số theo byte và gửi nhiều gói cùng lúc.
