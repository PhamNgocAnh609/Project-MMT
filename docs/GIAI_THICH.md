# Hiểu Stop-and-wait trong 15 phút

## 1. Vấn đề

Mạng có thể làm mất gói tin. Làm sao gửi một đoạn chữ mà bên nhận vẫn có đủ và đúng thứ tự? TCP làm được việc này nhờ ACK, timeout và truyền lại. Bài này cài đặt các cơ chế đó ở dạng đơn giản nhất, trên một kết nối TCP, để nhìn thấy từng bước.

Hãy hình dung bạn đọc số điện thoại cho bạn bè qua đường dây chập chờn. Bạn đọc một phần, **dừng**, **chờ** người kia nói "rồi", sau đó mới đọc phần tiếp theo. Nếu chờ mãi không thấy trả lời, bạn đọc lại. Đó là Stop-and-wait, dạng đơn giản nhất của **ARQ** (tự động yêu cầu gửi lại). Hai dạng kia là Go-Back-N và Selective Repeat.

## 2. Bốn ý cần nhớ

| Ý | Giải quyết việc gì |
|---|---|
| **ACK** (phúc đáp) | Bên gửi biết gói đã tới |
| **Timeout** | Bên gửi không chờ mãi khi gói hoặc ACK bị mất |
| **Truyền lại** | Bù cho gói bị mất |
| **Số thứ tự 0/1** | Bên nhận phân biệt gói mới với gói gửi lại |

## 3. Vì sao cần số thứ tự?

Giả sử gói tới nơi nhưng **ACK bị mất**. Bên gửi không biết, nên gửi lại. Bên nhận có hai bản giống nhau. Không có số thứ tự, nó sẽ ghép cả hai: "Ngoc Anh Anh". Có số thứ tự, nó thấy đang chờ gói 0 mà lại nhận gói 1, nên biết là gói trùng và bỏ đi.

Bên nhận **vẫn phải gửi ACK cho gói trùng**. Nếu im lặng, bên gửi sẽ gửi lại mãi.

Chỉ cần hai số 0 và 1, vì mỗi lúc chỉ có một gói đang chờ ACK. Bên nhận chỉ cần phân biệt "gói này" với "gói ngay trước".

## 4. Đọc code

**Bên gửi**, hàm `send_message` trong `sender.py`:

1. Mở kết nối TCP tới bên nhận (lớp `Connection`), cắt nội dung thành các gói 4 ký tự.
2. Gói thứ i có số thứ tự `i % 2`: 0, 1, 0, 1...
3. Gửi gói, rồi gọi `wait_for_ack`.
4. Có ACK đúng số thì sang gói tiếp theo. Hết giờ thì vòng lặp gửi lại chính gói đó.

**Bên nhận**, hàm `handle` trong `receiver.py`:

1. Số thứ tự đúng số đang chờ: ghép nội dung, đổi số đang chờ (0 thành 1, 1 thành 0), trả ACK.
2. Số thứ tự khác: gói trùng, bỏ nội dung, vẫn trả ACK.

**Tách gói.** TCP là luồng byte: một lần `recv` có thể nhận nửa gói hoặc hai gói dính nhau. Vì vậy mỗi gói kết thúc bằng ký tự xuống dòng, và hai bên đọc tới ký tự đó mới tính là một gói.

**Mất gói**, lớp `Channel` trong `sender.py`: "làm mất DATA" nghĩa là không đưa gói đó vào kết nối TCP. "Làm mất ACK" nghĩa là ACK đã về nhưng chương trình vờ như không thấy.

## 5. Chọn timeout thế nào?

RTT là thời gian từ lúc gửi gói tới lúc nhận ACK, ở đây khoảng 100 ms.

- **Timeout ngắn hơn RTT:** ACK đang trên đường về mà đã gửi lại, phí băng thông. Kết quả vẫn đúng nhờ số thứ tự.
- **Timeout quá dài:** khi mất gói thật, phải chờ lâu mới gửi lại.
- Nên chọn lớn hơn RTT một chút. Trong TCP, timeout gọi là **RTO**, luôn lớn hơn RTT và thay đổi theo RTT đo được. Bài giảng có hai cách tính: RTO = 2 × EstimatedRTT, và cách mới RTO = EstimatedRTT + 4 × Difference.

## 6. Nhược điểm

Bên gửi gần như chỉ ngồi chờ. Hiệu suất sử dụng đường truyền:

> U = (L/R) / (RTT + L/R)

L là kích thước gói (bit), R là tốc độ đường truyền (bit/s). Ví dụ gói 1000 byte, đường 1 Gb/s, RTT 30 ms: L/R = 8000 / 10⁹ = 0,008 ms, nên U ≈ 0,008 / 30,008 ≈ 0,027%. Đường truyền rảnh hơn 99,9% thời gian.

Cách khắc phục là gửi nhiều gói liên tiếp rồi mới chờ, tức Go-Back-N và Selective Repeat (đề tài T2).

## 7. Câu hỏi thường gặp khi demo

1. **TCP đã có ACK và truyền lại, sao chương trình còn làm nữa?** ACK của TCP do hệ điều hành xử lý, chương trình không nhìn thấy và không điều khiển được. Bài cài đặt Stop-and-wait ở tầng ứng dụng, trên TCP, để tự chọn gói nào bị mất và quan sát từng bước.
2. **Bên gửi có phân biệt được mất DATA với mất ACK không?** Không. Cả hai trường hợp nó chỉ thấy hết giờ, và làm giống nhau là gửi lại.
3. **ACK cũ đến muộn thì sao?** Số trên ACK khác số đang chờ, nên bên gửi bỏ qua.
4. **Mất gói 50% thì có đúng không?** Vẫn đúng, chỉ chậm hơn. Chương trình bỏ cuộc và báo lỗi nếu một gói đã gửi 30 lần.
5. **Stop-and-wait của bài khác TCP thật ở đâu?** Cả hai đều dùng ACK, timeout và truyền lại. TCP đánh số theo byte, tự tính timeout từ RTT, và gửi nhiều gói liên tiếp theo cửa sổ trượt. Bài đánh số 0/1 và chỉ gửi một gói mỗi lúc.
6. **TCP dùng Stop-and-wait, Go-Back-N hay Selective Repeat?** TCP dùng cửa sổ trượt. Bài giảng xếp cơ chế truyền lại của TCP vào Go-Back-N. Sách Kurose nói TCP giống Go-Back-N nhưng có điểm khác, vì thường chỉ gửi lại đúng segment bị mất. Stop-and-wait là trường hợp cửa sổ bằng 1.
7. **Sao không có NACK?** NACK dùng khi gói tới nơi nhưng bị lỗi bit. Bài chỉ xét mất gói: bên nhận không thấy gì nên không thể gửi NACK, bên gửi phải dựa vào timeout.
8. **Gói bị mất ở đâu?** Trong chương trình, không phải trên mạng. Nếu mạng thật làm mất gói thì TCP đã tự gửi lại.

## 8. Đối chiếu với tài liệu môn học

| Trong bài | Bài giảng | Sách Kurose, bản 6 |
|---|---|---|
| Không mất gói | Chương 5, slide 13, hình a | Hình 3.16a, trang 216 |
| Mất DATA | Chương 5, slide 13, hình c | Hình 3.16b |
| Mất ACK | Không có hình | Hình 3.16c |
| Timeout ngắn hơn RTT | Chương 5, slide 36, 37 | Hình 3.16d |
| Số thứ tự 0/1 | Chương 5, slide 13 (p0, p1) | Trang 214 |
| Hiệu suất U | Chương 5, slide 17 (câu hỏi) | Trang 217 |
| ACK, timeout trong TCP | Chương 5, slide 22, 36 | Mục 3.5 |
| Socket TCP | Chương 6, slide 37 | Mục 2.7 |

Các hàm socket trong bài giảng chương 6 tương ứng với code như sau:

| Bài giảng | Trong code |
|---|---|
| `socket()`, `bind()`, `listen()` | `socket.create_server` trong `receiver.py` |
| `accept()` | `server.accept()` trong `serve` |
| `connect()` | `socket.create_connection` trong `sender.py` |
| `send()`, `recv()` | `sendall`, `recv` trong lớp `Connection` |
| `close()` | `sock.close()`, hoặc ra khỏi khối `with` |
