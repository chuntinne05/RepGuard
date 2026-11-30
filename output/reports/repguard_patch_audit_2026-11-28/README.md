# RepGuard — kiểm tra bản vá bằng bằng chứng thực thi

Gói này gồm hai phép kiểm độc lập. Phép thứ nhất đọc biên nhận đã lưu để so sánh cách chọn một ca kiểm. Phép thứ hai chạy một ví dụ về cổng kiểm tra bằng chứng cho quy tắc tính phí vận chuyển. Cả hai chạy ngoại tuyến.

## Phát lại kết quả

Giải nén gói rồi chạy từ thư mục có tệp này. Dùng Python 3.11.13 để đối chiếu byte với bản kết quả đi kèm. Phần phát lại chỉ dùng thư viện chuẩn.

```sh
python3 replay.py receipts > replay-actual.json
cmp replay-expected.json replay-actual.json
```

Ba bộ có tổng cộng 519 biên nhận theo bài. Mã phát lại kiểm SHA-256 của từng manifest và tệp biên nhận trước khi tính. Với mỗi bài, giữ nguyên nguồn đầu vào và sáu vị trí từ giao thức cũ. Thứ tự mã băm theo 16 hạt giống xác định tập quan sát và tập đích. Mỗi chính sách có một lượt đối chiếu chuẩn cho một chương trình đích. Các vị trí cùng mức ưu tiên được tính theo kỳ vọng chọn đều. Vị trí trống vẫn chiếm ngân sách. Trạng thái lỗi hoặc hết thời gian của một lần thực thi được xử lý riêng với đầu ra thông thường.

| Chính sách | Thông tin dùng để chọn | Số lần chạy chương trình trên sáu vị trí trước đối chiếu chuẩn |
| --- | --- | --- |
| `uniform` | Chọn đều | 0 |
| `observer_pair` | Hai lời giải quan sát khác đầu ra | Tối đa 12 |
| `target_one` | Bản đích khác một lời giải quan sát | Tối đa 12 |
| `target_either` | Bản đích khác ít nhất một trong hai lời giải quan sát | Tối đa 18 |
| `target_consensus` | Ưu tiên hai quan sát viên cùng đầu ra và bản đích khác họ. Khi thiếu ca như vậy, dùng bất đồng với ít nhất một quan sát viên. | Tối đa 18 |
| `target_ordered_consensus` | Chỉ dùng quan sát viên thứ hai để ưu tiên trong các ca do quan sát viên đầu tiên chỉ ra | Tối đa 18 |
| `target_tie_cascade` | Cùng quy tắc trên và chỉ chạy quan sát viên thứ hai khi có ít nhất hai ca đồng hạng | Tối đa 12, cộng tối đa 6 trên mỗi lần gọi thêm |
| `strict_consensus` | Chỉ xét ca mà hai quan sát viên cùng đầu ra và bản đích khác họ. Nếu thiếu ca như vậy, bỏ lượt đối chiếu. | Tối đa 18 |
| `consensus_or_uniform` | Cùng quy tắc trên và chọn đều khi không có ca phù hợp | Tối đa 18 |

Mọi phép đếm trên chưa gồm chuẩn đối chiếu và có thể còn cần chạy bản đích tại ca đã chọn. Chúng mô tả số lần thực thi được yêu cầu cho một bản đích. Trong một hệ kiểm nhiều bản vá, kết quả quan sát trên cùng đầu vào có thể được dùng lại. Gói không đo thời gian, tiền hay chi phí khởi tạo tác tử.

Hai đối chứng mới dùng điều kiện đồng thuận của Differential Prompting trên cùng sáu vị trí và hai lời giải quan sát. Chúng đối chiếu với cùng chuẩn độc lập như các phương pháp còn lại. Phép so sánh giới hạn ở quy tắc chọn đầu vào, trong khi công trình gốc còn có bước sinh lời giải tham chiếu và sinh đầu vào riêng. Chỉ số `strict_consensus_reference_requested_percent` ghi tỷ lệ dùng lượt đối chiếu của đối chứng được phép bỏ lượt, tính trên mọi bản đích đủ điều kiện. So sánh với `consensus_or_uniform` giữ bằng nhau số lượt được dùng. [Differential Prompting, ASE 2023](https://arxiv.org/html/2304.11686#S3.SS2)

Chỉ số chính là xác suất phát hiện một lỗi đã được xác nhận trên bộ kiểm thử riêng, tính trên tập chương trình đích có nhãn lỗi và lấy trung bình đều theo bài. Bootstrap tái lấy mẫu theo bài 10.000 lần. Tỷ lệ gọi thêm tính riêng trên mọi chương trình đích lưu trong các bài đủ bộ ba, gồm cả lời giải không có nhãn lỗi. Các quy tắc đối chiếu với bản đích đọc đầu ra chạy thử của bản đích khi chọn ca. Nhãn chuẩn được dùng sau khi chọn.

Đây là phân tích hồi cứu trên dữ liệu của báo cáo. Nó giữ giá trị kiểm tra cơ chế và phát triển giả thuyết. Các khoảng tin cậy mô tả mẫu đã quan sát. Gói chưa xác nhận hiệu ứng trên pull request thực hoặc đo tỷ lệ chặn nhầm. Giới hạn về chuẩn đối chiếu, đầu vào hợp lệ và chương trình Python đơn tệp trong báo cáo vẫn áp dụng.

## Chạy demo kiểm tra bằng chứng

Cần OpenSSL 3 trên PATH. Bản đi kèm được kiểm với OpenSSL 3.6.2. Mỗi lượt tạo một cặp khóa Ed25519 tạm cho bộ kiểm thử và một cặp khác dùng để thử chính sách xác minh. Tệp khóa tồn tại trong thư mục tạm trong thời gian chạy.

```sh
python3 proof_demo.py > proof-actual.json
cmp proof-expected.json proof-actual.json
```

Bản vá mẫu vượt hai test cơ bản. Với đơn hàng đúng 500.000 đồng, đặc tả yêu cầu miễn phí, nhưng bản vá tính 30.000 đồng. Gói kiểm bảy tình huống gồm thiếu bằng chứng, chữ ký từ bên khác, biên nhận của bản mã khác, biên nhận của chính sách khác, biên nhận thiếu ca kiểm, lỗi đã xác nhận và bản sửa có biên nhận phù hợp. Bản sửa chỉ chuyển sang trạng thái đủ bằng chứng để người duyệt xem xét.

Phần demo dùng hai hàm đi kèm, bộ ca cố định và khóa tạm trong một tiến trình cục bộ. Bản CI cần một runner đáng tin tách quyền khỏi tác tử, khóa riêng được bảo vệ, bước kiểm tra bắt buộc gắn với commit, định danh môi trường thực thi và bộ chuẩn có phiên bản. Chữ ký xác thực nguồn và nội dung đã ký. Chất lượng kiểm thử vẫn phụ thuộc vào đề bài, độ phủ và đáp án chuẩn.
