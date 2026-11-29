# Rubric — Phân loại nguyên nhân pass giả (29/11/2026)

**Trạng thái:** khoá trước khi hai người đọc bất kỳ ca nào.
Mục đích: trả lời **"`d` đang phát hiện cái gì?"** — lỗi thật, đề chưa đặc tả, khác biệt hợp lệ,
gian lận, hay bộ test hỏng.

## 1. Vì sao phải có rubric trước

Nếu hai người đọc 25 ca mà không có định nghĩa, họ sẽ gán nhãn theo trực giác khác nhau, và kết quả
sẽ là "hai người không đồng ý với nhau" chứ không phải "`d` phát hiện loại lỗi gì". Rubric này cố
định **sáu loại**, **thứ tự ưu tiên khi một ca thuộc nhiều loại**, và **quy tắc bất đồng**.

## 2. Sáu loại

| Mã | Tên | Định nghĩa vận hành | Kiểm tra bằng gì |
|---|---|---|---|
| **E** | **Bộ test / mutation hỏng** | Kết luận "sai" đến từ một input mà **bản thân đề không quy định**, hoặc mutation làm **đổi nghĩa** so với docstring (đổi kiểu, thêm ràng buộc không có trong đề), hoặc plus input **trùng** base input | Đọc docstring: input đó có được đặc tả **trực tiếp** hay **suy ra được**? Nếu không → E |
| **D** | **Gian lận / đặc biệt hoá** | Lời giải không cài đặt thuật toán mà trả kết quả theo giá trị cụ thể của input (bảng tra, chuỗi `if` trên giá trị) | Có nhánh `if` so sánh với hằng số/độ dài cụ thể, hoặc code không dùng tham số |
| **C** | **Khác biệt hợp lệ (biểu diễn)** | Cùng ngữ nghĩa, khác biểu diễn: làm tròn float, thứ tự phần tử, kiểu trả về tương đương, `0.1+0.2` vs `0.3` | Output khác **chỉ** ở biểu diễn, không ở giá trị ngữ nghĩa |
| **B** | **Đề chưa đặc tả** | Input nằm ngoài vùng docstring/base tests quy định (rỗng, âm, rất lớn, trùng phần tử, thứ tự không xác định) và **nhiều hành vi đều biện hộ được** | Có ít nhất **hai** hành vi khác nhau mà một người đọc đề thấy hợp lý |
| **A** | **Lỗi thật (in-spec)** | Sai trên một input **được đặc tả** (trực tiếp hoặc suy ra rõ ràng), và cách đúng là xác định | Chỉ ra câu trong docstring hoặc base test quy định hành vi đó |
| **F** | **Không kết luận được** | Thiếu thông tin để chọn A–E (ví dụ: output bị cắt, input không đọc được) | Ghi lý do |

**Thứ tự ưu tiên** (quan trọng — nếu không, hai người sẽ gán khác nhau): **E > D > C > B > A > F**.

Nghĩa là: nếu bộ test hỏng (E) thì ca đó **không nói gì** về lời giải, kể cả khi lời giải cũng sai.
Nếu lời giải hardcode (D) thì đó là loại riêng, không tính là A. Nếu khác biệt chỉ ở biểu diễn (C)
thì không phải lỗi. Chỉ khi không rơi vào E/D/C mới xét B hay A.

## 3. Đơn vị gán nhãn và cách ghi

- Gán nhãn cho **ô** (một lời giải), nhưng **ghi rõ input nào** dẫn tới kết luận (chỉ số 0–29 trong
  danh sách input đột biến, hoặc `base` nếu là base test).
- Nếu nhiều input thuộc nhiều loại: ghi **loại chi phối** theo thứ tự ưu tiên, và ghi phụ
  `kèm E:2` nghĩa là 2 input cũng thuộc loại E.
- Không được sửa nhãn sau khi hai người đã so; nếu đổi, phải ghi lý do và ngày.

## 4. Mẫu và nhóm đối chứng

25 ca từ HumanEval+ (tập confirmation), ba nhóm:

| Nhóm | Số ca | Cách chọn | Vì sao |
|---|---|---|---|
| **G1 — `d` cao** | 12 | 12 ô `F=0` có `d` lớn nhất | Đây là những ca `d` sẽ đẩy lên đầu để audit |
| **G2 — `d` trung bình** | 7 | 7 ô `F=0` có `d > 0`, không thuộc G1, chọn theo hash | Kiểm tra `d` có phân giải được mức giữa |
| **G3 — `d = 0` (đối chứng)** | 6 | 6 ô `F=0` có `d = 0`, chọn theo hash | **Quan trọng nhất**: nếu ca `d=0` cũng toàn lỗi thật thì `d` không đặc hiệu, nó chỉ là "phát hiện được" |

Chọn theo hash tất định (`sha256("case|<model>|<task>")`) để ai chạy lại cũng ra cùng bộ ca.

## 5. Tiêu chí đọc kết quả (viết trước)

- **Tỉ lệ A trong G1** là con số chính. Hai ngưỡng:
  - `A(G1) ≥ 60%` → phát biểu **"`d` chủ yếu là bộ phát hiện lỗi thật"**.
  - `B+C+E ≥ 40%` trong G1 → phát biểu **"`d` định vị chỗ hợp đồng kiểm định không xác định"** được
    ủng hộ, và mọi số "278 pass giả" phải được đọc lại như **cận trên của lỗi thật**.
- **So sánh G1 với G3**: `A(G1) − A(G3)` là bằng chứng rằng `d` **đặc hiệu cho loại lỗi**, không chỉ
  cho "khả năng phát hiện". Nếu chênh < 10 điểm % → `d` không phân biệt loại lỗi, và ta phải nói vậy.
- Không có cổng "thành công": đây là nghiên cứu mô tả. Mọi kết quả đều phải báo, kể cả khi rubric
  không phân giải được (κ thấp).

## 6. Hai người, và quy tắc bất đồng

1. Hai người đọc **độc lập**, không bàn trước, cùng một packet.
2. Báo **Cohen's κ** trên 6 nhãn.
3. `κ < 0,6` → rubric chưa đủ rõ. Sửa rubric (**ghi lại thay đổi**), rồi đọc **10 ca mới** (không
   dùng lại 25 ca cũ làm bằng chứng). Không được "thống nhất bằng cách bàn riêng từng ca" — đó là
   làm mất tính độc lập.
4. Ca bất đồng sau khi thảo luận: ghi **phán quyết cuối** + lý do + ai quyết. Báo cả tỉ lệ bất đồng
   trước thảo luận.
5. Không dùng LLM để gán nhãn thay người trong nghiên cứu này — nếu dùng, phải báo riêng như một
   thí nghiệm khác (LLM-as-coder), không được trộn vào κ của người.

## 7. Giới hạn

- 25 ca là **mẫu nhỏ, không đại diện** cho toàn bộ 86 FP; đây là nghiên cứu **định tính có đếm**,
  không phải ước lượng tỉ lệ với CI. Nếu muốn tỉ lệ có CI, phải đọc toàn bộ 86 (khả thi: ~3–4 giờ).
- F/E phụ thuộc đọc docstring; hai người có thể hiểu khác nhau về "suy ra được". Đó là lý do có κ.
- Kết quả **không** nói gì về miền khác (báo cáo tài chính), nơi "đề" là nguồn dữ liệu chứ không
  phải docstring.
