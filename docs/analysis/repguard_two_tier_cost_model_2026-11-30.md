# Mô hình chi phí hai tầng cho kiểm định (30/11/2026)

**Trạng thái:** tài liệu lập luận, **không** phải kết quả thực nghiệm. Không có số mới; mọi con số
trích từ các study đã khoá. Mục đích: ghép mạch "kiểm ô nào" của ta với mạch "chạy input nào" của
corpus biên nhận thành **một** bài toán chi phí.

## 1. Hai tầng, hai chi phí khác nhau

| Tầng | Hành động | Đơn vị | Chi phí | Đo được chưa |
|---|---|---|---|---|
| **Ô** (cell) | chạy kiểm tra đầy đủ cho một lời giải | 1 lần audit | `c_audit` | Có, quy ước = 1 |
| **Lần chạy** (run) | chạy thêm một chương trình/input để có thêm quan sát | 1 lần thực thi | `c_run` | **Chưa** — mới có tỉ lệ, chưa có thời gian/tiền |
| **Lỗi bỏ sót** | pass giả không bị phát hiện | 1 lỗi | `λ` | Là **giả định** |

Mô hình:

```
C = c_run · R + c_audit · A + λ · M
```

với `R` = số lần thực thi (quan sát viên + bản đích), `A` = số ô được kiểm, `M` = số lỗi bỏ sót.

Trong mạch của ta, `R` bị ẩn vào `A` (một audit = 30 lần chạy, hằng số). Trong corpus biên nhận,
`A = 1` và `R` là biến quyết định (1, 2, 3 quan sát viên). **Đó chính là chỗ hai mạch khác nhau**:
ta tối ưu *số ô*, họ tối ưu *số lần chạy trên một ô*.

## 2. Hai con số đã đo được, đặt cạnh nhau

| Đại lượng | Giá trị | Nguồn |
|---|---|---|
| FP biên mỗi audit ở đầu bảng | **0,53–0,85** | #2/#7 |
| FP biên mỗi audit ở dải giữa (10–30%) | **0,10–0,13** | #7 |
| Tỉ lệ phải gọi quan sát viên thứ hai | **5,3% / 21,3% / 0,4%** | corpus biên nhận |
| Trần phát hiện khi lỗi tương quan cao | **28–35%** | #4b, EvalPlus |
| Trần phát hiện khi lỗi đa dạng | **84–100%** | biên nhận, E1 |

Đọc cùng nhau:

- **Chi phí chạy thêm rất nhỏ so với lợi ích**, ở corpus có lỗi đa dạng: chỉ ~5% ca cần quan sát viên
  thứ hai trên mbpp, và nhờ đó detection tăng từ 10,9% → 23,7%. Tức `c_run` nhỏ hơn `λ` rất nhiều.
- **Nhưng lợi ích đó bị chặn bởi trần**: khi lỗi tương quan cao (EvalPlus), gọi thêm quan sát viên
  **không** làm lỗi "cả làng cùng sai" trở nên nhìn thấy được. Với 72% FP đồng thuận, dù có 100
  quan sát viên, trần vẫn là 28–35%.

## 3. Quy tắc rút ra (kiểm được, chưa kiểm)

**Giá trị của quan sát viên thêm = (phần lỗi *có thể* trở nên nhìn thấy) × λ − c_run × (số lần chạy thêm).**

Ba hệ quả:

1. **Đừng mua quan sát viên khi lỗi tương quan cao.** Trong pool toàn model cùng họ, thêm quan sát
   viên chỉ làm tăng chi phí; trần không đổi. Đây là dự đoán **kiểm được** trên chính dữ liệu ta:
   tăng số model/task từ 12 → 22 → xem tỉ lệ tranh chấp có tăng theo không.
2. **Nên mua khi pool đa dạng** (khác họ model, khác prompt, khác nhiệt độ) — vì mỗi model mới có
   xác suất cao tạo ra một *kiểu sai mới*, tức làm tăng trần.
3. **Thứ tự tối ưu là: làm đa dạng pool trước, rồi mới chọn ô, rồi mới chọn input.** Vì đa dạng hoá
   làm tăng **trần** (thứ không thể mua bằng thuật toán), còn hai việc sau chỉ khai thác trần đó.

Hệ quả 3 là câu mạnh nhất của tài liệu này: nó nói rằng **thiết kế pool là đòn bẩy chi phí lớn hơn
thuật toán chọn** — và cả hai corpus đều nhất quán với nó. Nhưng nó **chưa được kiểm trực tiếp**;
muốn kiểm cần một thí nghiệm đổi thành phần pool (xem §5).

## 4. Vì sao mô hình này cần thiết cho luận văn

Ba mạch hiện tại trả lời ba câu rời: kiểm ô nào (#2–#4), bền không (#6), chạy input nào (biên nhận).
Không có mô hình chi phí thì chúng là **ba chương**, và hội đồng sẽ hỏi "vậy dùng cái nào?". Có mô
hình thì chúng là **ba biến của một quyết định**, và câu trả lời là một quy tắc:

> **Đa dạng hoá pool (tăng trần) → chọn ô theo `d` ở ~10% (khai thác đầu bảng) → thêm quan sát viên
> chỉ khi lỗi đa dạng (chi phí chạy nhỏ, lợi ích lớn) → giữ một nhánh ngẫu nhiên nếu cần báo cáo mức
> tuyệt đối.**

## 5. Cách kiểm (nếu muốn nâng từ "mô hình" lên "kết quả")

Một thí nghiệm rẻ, 0 inference: **tính tỉ lệ tranh chấp (trần) theo nhóm con của pool** trên EvalPlus:
cùng họ vs khác họ, và theo số model/task (chỉ dùng các task có ≥ k model). Nếu trần tăng đơn điệu
theo đa dạng và theo k, hệ quả 1–3 được ủng hộ. Nếu không, mô hình sai và phải bỏ.

Đây là việc **nên làm trước** việc hạ chi phí bằng chọn input: nó rẻ hơn và nó nói trước liệu việc
kia có đáng làm.

## 6. Giới hạn

- `c_run` **chưa được đo** ở bất kỳ đâu (không có thời gian/tiền trong cả hai mạch). Vì vậy mọi so
  sánh `c_run` với `λ` chỉ là **thứ tự**, không phải tỉ lệ.
- `λ` là giả định, phụ thuộc miền.
- Mô hình giả định chi phí tuyến tính và không có lợi ích của việc **tái dùng** output đã chạy — thực
  tế trong hệ nhiều bản vá, output của một input có thể dùng lại, làm `c_run` hiệu dụng thấp hơn.
- Không có ràng buộc calibration trong mô hình; #4 cho thấy nó là ràng buộc **riêng**, không phải
  một số hạng chi phí.
