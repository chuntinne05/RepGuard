# Kết quả — Trần của chọn-theo-bất-đồng trên corpus biên nhận (30/11/2026)

**Trạng thái:** chạy theo `repguard_receipt_ceiling_protocol_2026-11-30.md` (SHA-256 `95e22f28…`).
Kết quả: `results/thesis_receipt_ceiling/results.json`. **Không** chạy chương trình nào; chỉ đọc
519 biên nhận trong zip đã commit.

**Hai ghi chú về quy trình:** (1) study được **implementer chạy**, không phải người review — vi phạm
nhẹ quy ước "một lần chạy của người review"; (2) vì vậy tôi **tính lại độc lập** bằng một
implementation thứ hai (không import module của study): **khớp chính xác** cả 12 con số (§1).

## 1. Kết quả

| Bộ | Task | Chương trình | Lỗi (slot) | Bản đích có lỗi | **E1** nhìn thấy ≥1 | **E2** consensus | **E3** target | **E5** chỉ quan sát viên "pass" |
|---|---|---|---|---|---|---|---|---|
| mbpp | 327 | 3.235 | 413 | 170 | **83,54%** | 82,32% | 83,53% | **52,06%** |
| contests | 42 | 668 | 160 | 116 | **100,00%** | 100,00% | 100,00% | **91,88%** |
| humaneval | 150 | 2.614 | 12 | 8 | **100,00%** | 100,00% | 100,00% | **100,00%** |

Số lỗi mỗi bản đích: mbpp 1/2/6 (min/median/max), contests 1/1/5, humaneval 1/1,5/2.
Split-average (E4, 16 split): mbpp 83,45 / 71,43 / 83,85; contests 99,84 / 95,92 / 99,78;
humaneval 100 / 81,33 / 100.

**Dự đoán P1 của tôi (E1 ∈ [20%, 60%]) SAI.** Thực tế 83,5–100%. Theo §6 đã khoá trước, cách đọc
bắt buộc là: **trần phụ thuộc miền/dữ liệu**, **không** phải thuộc tính phổ quát của artefact.

## 2. Vì sao — và đây mới là phần đáng viết

### (a) Phần lớn "nhìn thấy được" đến từ **các chương trình cũng sai**

E5 (chỉ cho chương trình `plus == "pass"` làm quan sát viên) tụt từ **83,5% → 52,1%** (mbpp) và
**100% → 91,9%** (contests). Nghĩa là **~1/3 độ "nhìn thấy" trên mbpp có được nhờ một chương trình
sai khác cho output khác** — tức "sai khác kiểu", không phải "khác với cái đúng".

Với mục tiêu *phát hiện lỗi*, điều này vẫn hữu ích (audit ô nào cũng ra lỗi). Nhưng với mục tiêu
*phân biệt ô sai với ô đúng*, nó là tín hiệu nhiễu. Hai cận này phải báo riêng: **E1 = trần phát
hiện**, **E5 = trần phân biệt**.

### (b) Trần được quyết định bởi **mức tương quan giữa các lỗi**, không bởi bộ dữ liệu

| Corpus | Kiểu lỗi | Tương quan lỗi | Trần |
|---|---|---|---|
| EvalPlus (output model 2023) | model độc lập viết code | **cao** — 72% pass giả là "cả làng cùng sai" | **28–35%** |
| Corpus biên nhận | chương trình sai **đa dạng**, sai khác nhau | **thấp** | **84–100%** (E1) / 52–100% (E5) |

Cùng một câu hỏi, hai câu trả lời khác nhau **2,5–3 lần**, và khác biệt được giải thích bằng **cấu
trúc tương quan của lỗi**, không bằng độ khó của bài.

### (c) Hệ quả phương pháp luận (quan trọng cho cả hai mạch)

**Không được chuyển tỉ lệ phát hiện từ corpus lỗi-tổng-hợp sang code do model sinh** (và ngược lại).
Cụ thể:

- Con số **2,2–3,6×** của corpus biên nhận là **cận trên** cho tình huống lỗi đa dạng; với model độc
  lập (lỗi tương quan cao) trần thấp hơn nhiều.
- Con số **28–35%** của ta là **đặc thù cho pool model 2023 có lỗi tương quan**; nếu pool đa dạng
  hơn (nhiều họ model, prompt khác nhau), trần sẽ cao hơn.
- Vì vậy câu đúng không phải "bất đồng chỉ thấy được 30%" mà là: **"bất đồng chỉ thấy được phần lỗi
  không tương quan với số đông; tỉ lệ đó là một tính chất của *quá trình sinh lỗi*, và phải đo lại
  cho từng pool."**

## 3. Quan hệ với các kết quả trước

- **Không đổi** kết quả nào của #2/#3/#4/#6/#7 (chúng đo trên EvalPlus, đúng corpus của chúng).
- **Củng cố** #6: ở đó ta thấy `d` bền với thiểu số thông đồng vì "plurality" mới là thứ quyết định;
  ở đây thấy mặt còn lại — khi lỗi **không** tương quan, bất đồng rất dễ thấy. Hai kết quả là hai
  đầu của cùng một trục: **mức tương quan của lỗi**.
- **Định vị lại** con số 2,2–3,6× của bạn bạn: nó là **trần trên** của lợi ích chọn-theo-bất-đồng,
  đạt được khi lỗi đa dạng; nó không phải con số kỳ vọng cho model sinh code độc lập.

## 4. Giới hạn

- Biên nhận chỉ có **0–6 vị trí** (mbpp: 13 task 0 vị trí, 288 task 6 vị trí; contests 1 task 0;
  humaneval 10 task 0) → trần ở đây **thô hơn** EvalPlus (30 input), nên so sánh chỉ theo bậc.
- Key chương trình là **hash**, không có tên model/nguồn → **không thể** nói chương trình sai là
  model hay mutant. Vì vậy §2(b) là **suy luận từ cấu trúc**, không phải chứng minh nguồn gốc.
- "Nhìn thấy" phụ thuộc **pool trong cùng archive**; pool ít chương trình → trần thấp hơn. E4
  (nửa pool) là cận dưới.
- `humaneval` chỉ có **12 lỗi / 8 bản đích** → mọi tỉ lệ 100% ở đó là **vô nghĩa thống kê**.
- Đây **không** phải replication độc lập (cùng nhóm, cùng repo); là **internal replication trên họ
  dữ liệu thứ hai**, và kết quả của nó là **một biên**, không phải một xác nhận.

## 5. Việc tiếp theo (đã đổi vì kết quả này)

Vì trần **không** phổ quát mà phụ thuộc **tương quan lỗi**, việc "hạ chi phí audit bằng chọn input"
vẫn đáng làm, nhưng câu hỏi phải đổi thành: **trần phụ thuộc gì trong chính pool của ta?** Cụ thể,
đo trần theo **nhóm model** (cùng họ vs khác họ) và theo **số model/task** — nếu trần tăng khi pool
đa dạng, ta có một quy tắc thiết kế pool cho kiểm định.
