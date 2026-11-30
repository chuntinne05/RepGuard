# Protocol khoá — Trần cấu trúc của chọn-theo-bất-đồng trên corpus biên nhận (30/11/2026)

**Trạng thái:** viết và hash **TRƯỚC** khi tính bất kỳ tỉ lệ visible nào.
Không chạy chương trình, không Docker, không network: chỉ đọc 519 biên nhận đã lưu trong
`output/reports/repguard_patch_audit_2026-11-28/RepGuard-tai-lap-2026-11-28.zip`.

## 1. Câu hỏi

Trên EvalPlus ta đã đo được một **trần cấu trúc**: chỉ **27,9%** (HumanEval+) và **35,1%** (MBPP+)
pass giả là *tranh chấp* (`d > 0`); phần còn lại là "cả làng cùng sai" nên **không tín hiệu bất đồng
nào thấy được**, và ở ngân sách 10% `d` bắt **100%** số tranh chấp.

Câu hỏi: **trần đó có tái xuất trên corpus biên nhận không?** Cụ thể:

- **Q1:** bao nhiêu phần trăm **lỗi ở mức vị trí** (slot) là *nhìn thấy được* bởi ít nhất một
  chương trình khác? Đây là trần của **mọi** chính sách dựa trên bất đồng.
- **Q2:** bao nhiêu phần trăm nhìn thấy được bởi **hai** chương trình **đồng ý với nhau**? Đây là
  trần riêng của `target_consensus` và `strict_consensus` (chúng cần hai quan sát viên khớp nhau).
- **Q3:** bao nhiêu phần trăm **bản đích có lỗi** có ít nhất một lỗi nhìn thấy được? (trần mức target)
- **Q4:** các con số trên thay đổi thế nào khi chỉ được dùng **nửa quan sát viên** của mỗi split
  (đúng điều kiện của `replay.py`)?

## 2. Dữ liệu

Ba bộ trong zip, đọc đúng theo `replay.py` của tác giả (SHA-256 của manifest được kiểm trước khi dùng):

| Bộ | Task | Arm | Manifest SHA-256 (đầu) |
|---|---|---|---|
| `mbpp` | 327 | `typed` | `8c4fab85…` |
| `contests` | 42 | `scaffold` | `71c5379d…` |
| `humaneval` | 150 | `typed` | `d223a44e…` |

Mỗi biên nhận: `receipt["arms"][arm]["input_indices"]` = 6 vị trí; `receipt["programs"]` = các
chương trình với `outputs` (danh sách theo chỉ số đầu vào), `mismatches` (bool theo vị trí) và
`plus` (`"pass"`/`"fail"`).

## 3. Định nghĩa (cố định)

- **Output bình thường**: khác `null`, khác `"TIMEOUT"`, không bắt đầu bằng `"EXC:"`.
- **Lỗi tại vị trí `j`** của chương trình `p`: `p["plus"] == "fail"` **và** `p["mismatches"][j] is True`.
  (Chỉ xét 6 vị trí trong `input_indices`.)
- **Nhìn thấy được (Q1)** tại `(p, j)`: tồn tại chương trình `o ≠ p` sao cho output của `o` tại `j`
  là bình thường, output của `p` tại `j` là bình thường, và **hai giá trị khác nhau**.
- **Nhìn thấy được bởi consensus (Q2)** tại `(p, j)`: tồn tại **cặp** `o1 ≠ o2` (cả hai `≠ p`) sao cho
  output của `o1` và `o2` tại `j` **bằng nhau**, cả hai bình thường, và cả hai **khác** output của `p`
  (cũng bình thường).
- **Bản đích có lỗi**: chương trình có `plus == "fail"` và ít nhất một vị trí `mismatches` là `True`.

Các tỉ lệ được tính **trên toàn bộ chương trình** của mỗi task (Q1–Q3), và lặp lại trên
**16 split** như `replay.py` (Q4: chỉ quan sát viên = nửa đầu theo hash, bản đích = nửa sau;
tỉ lệ lấy trung bình trên 16 split, chỉ tính trên các bản đích có lỗi).

Trọng số: mỗi **vị trí lỗi** có trọng số bằng nhau (không phải mỗi chương trình), vì câu hỏi là
"bao nhiêu phần trăm lỗi nhìn thấy được". Báo thêm tỉ lệ theo **chương trình** như số phụ.

## 4. Endpoint

| | Nội dung |
|---|---|
| E1 | % lỗi vị trí nhìn thấy được bởi ≥1 chương trình (Q1) |
| E2 | % lỗi vị trí nhìn thấy được bởi ≥2 chương trình đồng ý (Q2) |
| E3 | % bản đích có lỗi có ≥1 lỗi nhìn thấy được (Q3) |
| E4 | E1–E3 tính lại trên 16 split, quan sát viên = nửa đầu (Q4) |
| E5 | % lỗi nhìn thấy được khi **chỉ** xét các chương trình có `plus == "pass"` làm quan sát viên (kiểm tra: quan sát viên cũng sai thì có làm mất tín hiệu không) |
| E6 | phân bố số lỗi mỗi bản đích (min/median/max) — để biết mẫu số |

## 5. Dự đoán trước

- **E1 nằm trong [20%, 60%]** trên cả ba bộ, tức trần tương đương EvalPlus (28–35%). Nếu E1 > 80%
  thì hai corpus khác nhau về bản chất và ta phải nói "trần phụ thuộc miền", không phải "trần phổ quát".
- **E2 ≤ E1**, chênh 5–20 điểm % (điều kiện consensus chặt hơn).
- **E3 ≫ E1**: phần lớn bản đích có ít nhất một lỗi nhìn thấy được, dù nhiều lỗi không nhìn thấy.
- **E4 ≤ E1** (ít quan sát viên hơn ⇒ ít cơ hội khác biệt).
- **E5 ≥ E1**: lọc quan sát viên "sạch" làm tăng độ nhìn thấy (vì quan sát viên sai có thể trùng
  output với bản đích, che mất bất đồng) — nếu ngược lại, phải báo.

## 6. Cách đọc (viết trước)

- Nếu **E1 ≈ 25–40%** trên các bộ: kết luận **"trần của kiểm định theo bất đồng là thuộc tính của
  artefact, không của bộ dữ liệu"** — trùng với phát hiện 29/11 trên EvalPlus, trên một corpus độc
  lập về nguồn gốc dữ liệu (dù cùng nhóm). Đây là kết quả mạnh nhất của đợt này.
- Nếu **E1 khác xa** (ví dụ > 70% hoặc < 10%): kết luận đổi thành **"trần phụ thuộc miền"**, và đó
  cũng là kết quả — nhưng phải nói rõ, không được giữ câu "phổ quát".
- Bất kể kết quả: **E2 và E4 chỉ là chẩn đoán**, không dùng để đánh giá chính sách nào của tác giả
  (họ đã đo detection thật; ta chỉ đo **trần**).

## 7. Giới hạn

- Biên nhận chỉ có **6 vị trí**, không phải 30 như EvalPlus: trần ở đây **thô hơn**, nên so sánh với
  28–35% chỉ là so về bậc, không so chính xác.
- "Lỗi" = mismatch so với chuẩn trên đúng vị trí đó, do tác giả ghi; ta không kiểm lại bằng thực thi.
- "Nhìn thấy" phụ thuộc **pool chương trình trong cùng archive**; một pool ít chương trình hơn sẽ có
  trần thấp hơn. Vì vậy E4 (nửa pool) là cận dưới.
- Đây **không** phải replication độc lập: cùng nhóm, cùng repo. Là **internal replication trên họ dữ
  liệu thứ hai**.
- Không kết luận gì về `humaneval` (150 task nhưng chỉ 26 có nhãn lỗi) ngoài việc báo con số.

## 8. Cổng vận hành

- `python -m thesis_pilot.receipt_ceiling` kiểm SHA-256 của file này, giải nén zip vào thư mục tạm,
  đọc và kiểm SHA của từng manifest/biên nhận (giống `replay.py`), rồi ghi **một lần**
  `results/thesis_receipt_ceiling/results.json` bằng `write_once`.
- `python -m thesis_pilot.receipt_ceiling --check` chỉ in số task/chương trình và tổng số lỗi (không in tỉ lệ).
- Không chạy chương trình nào; không Docker; không network.
