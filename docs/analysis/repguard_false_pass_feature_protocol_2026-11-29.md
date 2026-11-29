# Protocol khoá — Đặc trưng rẻ dự báo pass giả trên ô `B=1` (29/11/2026)

**Trạng thái:** viết và hash **TRƯỚC** khi tính bất kỳ AP/AUC/Brier nào.
Không sinh dữ liệu, không gọi model, không chạy Docker, không dùng network: chỉ đọc
`results/thesis_ecrt_v2/confirm_humaneval/` và `results/thesis_evalplus_disagreement_v3/`.
Chạy **một lần**; không đổi tiêu chí, đặc trưng hay fold sau khi thấy kết quả.

## 1. Câu hỏi

Trên các ô feedback `B=1` (pass bộ base test), xếp hạng ô theo **xác suất pass giả dự đoán**
`P(F=0)` có cho **average precision** cao hơn khi bỏ tín hiệu bất đồng `d` không?

- **Q1 (primary):** `AP(F3) − AP(F2) > 0`? Tức là: `d` có thêm thông tin **ngoài** việc biết
  model nào giỏi (`F1`) và task khó/cỡ pool nào (`frac`, `n_base`, `len`) hay không,
  trên **task chưa thấy**.
- **Q2 (phụ):** `d` **một mình** (không cần history của model — cold-start, bộ `Fd`) xếp hạng
  được đến đâu so với bộ có danh tính model (`F2`)?
- **Q3 (mô tả):** chuyển `Fd` fit trên MBPP+ sang HumanEval+ (đặc trưng không phụ thuộc danh
  tính model) còn giữ được bao nhiêu AP?

Đây là câu hỏi "kiểm tra feedback" theo nghĩa hẹp nhất: **không có nhãn vàng, dự đoán được
bao nhiêu**, và **`d` có phải chỉ là proxy của độ khó task hay không**.

## 2. Dữ liệu (đã có sẵn, không sinh mới)

| Dataset | File | Task | Model | Ô `B=1` | Pass giả (FP) | Tỉ lệ nền | Vai trò |
|---|---|---|---|---|---|---|---|
| HumanEval+ v0.1.10 | `results/thesis_ecrt_v2/confirm_humaneval/eval.jsonl` + `exec_cache/` | 164 | 12 | 748 | 94 | 12,57% | **Confirmation** |
| MBPP+ v0.2.0 | `results/thesis_evalplus_disagreement_v3/eval_confirmation.jsonl` + `exec_cache/` | 339 | 22 | 4.723 | 783 | 16,58% | **Development** (chỉ mô tả) |

- Chỉ dùng ô `B=1`. Ô `B=0` có `F=0` theo định nghĩa nên không mang thông tin phân biệt.
- Không dùng `results/thesis_evalplus_published_v2/eval_development.jsonl` (MBPP 200).
- Không dùng 7 task MBPP+ đã loại vì harness crash (`Mbpp/255, 267, 752, 274, 300, 388, 392`);
  chúng không có trong `eval_confirmation.jsonl`.
- **Ghi rõ giới hạn tái sử dụng:** HumanEval+ đã được dùng cho ECRT-v2 (22/11) và cho câu hỏi
  audit v3 (28/11). Nó là confirmation cho **câu hỏi đặc trưng này**, không phải dữ liệu hoàn
  toàn mới. MBPP+ là development theo đúng tuyên bố của protocol ECRT-v2.
- `F` chỉ được đọc trong fold huấn luyện (xem §5). Không dùng `F` của fold đang dự đoán.

## 3. Đại lượng (dùng lại code v3, không viết lại công thức)

- `d(m,t)` — `thesis_pilot.evalplus_disagreement.disagreement()` trên các lời giải `B=1` của
  task `t`: plurality theo từng input, `repr` sau làm tròn float 6 chữ số, tie-break từ điển;
  `d` = tỉ lệ input khác plurality. Task chỉ có 1 ô `B=1` → `d=0`.
  **Không rò rỉ nhãn:** `d` chỉ dùng output đã có của các lời giải *đã pass base test*, tức là
  thông tin có sẵn trước khi audit; nó không dùng `F`.
- `len(m,t)` — trường `len` trong `exec_cache` (độ dài lời giải sau sanitize, ký tự).
- `n_base(t)` — trường `n_base` trong `eval.jsonl` (số base input của task).
- `frac(t)` — số model có `B=1` trên `t` chia cho số model của pool.
- `d0(m,t)` — `1` nếu `d=0` (chỉ báo cho điểm dồn ở 0).

## 4. Bộ đặc trưng (cố định; không thêm/bớt sau khi xem kết quả)

| Bộ | Đặc trưng | Số chiều (không kể intercept) |
|---|---|---|
| `F0` | chỉ intercept (prior) | 0 |
| `F1` | one-hot danh tính model | 12 hoặc 22 |
| `F2` | `F1` + `frac` + `log(n_base)` + `log(len)` | M+3 |
| `F3` | `F2` + `d` + `d0` | M+5 |
| `Fd` | `frac` + `log(n_base)` + `log(len)` + `d` + `d0` (không có danh tính model) | 5 |
| `Ft` | như `Fd` nhưng **fit trên MBPP+**, dự đoán HumanEval+ | 5 |

Lý do có `frac`, `n_base`, `len`: đây là các **confounder đã biết**. Task khó thì ít ô `B=1`
(`frac` thấp) và dễ pass giả; lời giải dài hay ngắn cũng tương quan với đúng/sai. Nếu bỏ chúng,
`d` có thể chỉ là proxy của "task này khó" chứ không phải tín hiệu riêng. Primary so `F3` với
`F2` chính là để loại ba confounder này.

Chuẩn hoá: mỗi cột (trừ intercept) z-score bằng mean/std **của fold huấn luyện**; `std=0` → 1.
Mô hình: **logistic regression L2, λ = 1,0** (không phạt intercept), Newton/IRLS 50 vòng,
jitter `1e-6`. **Không dùng sklearn** (môi trường `.venv` là numpy 2.4.6 và không có sklearn);
toàn bộ bằng numpy nên cùng một kết quả trên mọi interpreter. Không tune λ, không chọn đặc
trưng, không early stopping, không hiệu chỉnh xác suất thêm.

## 5. Cross-fitting và endpoint

- Chia fold theo **task** (không theo ô): sắp task theo `sha256(task_id)`, gán `fold = thứ tự mod 5`.
  Deterministic, không random, không phụ thuộc thứ tự file.
- Mỗi fold: fit trên 4/5 task, dự đoán 1/5 task còn lại; ghép thành **score out-of-fold** cho mọi
  ô `B=1`. Không ô nào được dự đoán bởi model đã thấy nhãn của task đó.
- **AP** = average precision của nhãn `F=0` theo score giảm dần, dùng `avg_precision`/
  `rank` của v3; tie-break bằng `sha256(model|task)` (giống v3).
- Endpoint phụ: AUC (xử lý tie bằng hạng trung bình), Brier trên xác suất out-of-fold (không
  hiệu chỉnh thêm), `lift@10%` = (tỉ lệ FP trong 10% ô có score cao nhất) / (tỉ lệ nền).
- CI: bootstrap theo **task**, 2.000 lần, seed `20261129`: resample task có hoàn lại, ghép lại
  các ô (giữ multiplicity), tính lại ΔAP. CI95 = phân vị 2,5 / 97,5.
- **Primary (chỉ HumanEval+):** `ΔAP = AP(F3) − AP(F2)`; **thành công khi cận dưới CI95 > 0**.
- Phụ (cả hai dataset, MBPP+ gắn nhãn development): `F3−F1`, `F3−F0`, `Fd−F2`, `Fd−F0`;
  AP của `d` thuần; AP của `AgentRep` (Beta(1,1) của `P(F=0|B=1,model)` trên fold huấn luyện)
  làm mốc so sánh với v3.
- Transfer: `Ft` fit trên toàn bộ MBPP+ (§4), dự đoán toàn bộ HumanEval+; báo AP và ΔAP so với
  prior. Mô tả, **không phải cổng**.

## 6. Quy tắc quyết định (viết trước, không đổi sau khi thấy số)

| Kết quả | Diễn giải | Việc tiếp theo |
|---|---|---|
| P1 pass | `d` thêm thông tin thật, ngoài model + metadata, trên task chưa thấy | Dùng `F3` làm scorer cho #2 (đường ngân sách audit) và #1 (pool size); C11 có dạng thứ hai, độc lập với budget |
| P1 fail, `AP(Fd) ≥ 2 × prior` | Không học được mô hình, nhưng `d` thuần vẫn xếp hạng được trong cold-start | Giữ `d` làm prior, **bỏ mô hình**; báo cáo trung thực, không thêm đặc trưng |
| P1 fail, `AP(Fd) < 2 × prior` | Tín hiệu `d` không chuyển được sang dự đoán `F` | C11 chỉ còn là kết quả theo-ngân-sách trên một dataset; luận văn chuyển sang khung đo lường FP concentration, **không mở #2** |
| P1 pass nhưng `ΔAP < 0,03` | Có thông tin nhưng không đủ để đổi cách tiêu nhãn | Báo cả cả hai; cân nhắc #2 chỉ như phân tích mô tả |

## 7. Dự đoán trước và giới hạn

- **Dự đoán:** `F3 > F2` nhưng ΔAP **nhỏ** (< 0,05) và CI **có thể chạm 0**, vì phần lớn khả
  năng phân biệt đã nằm ở danh tính model (trên MBPP+, tương quan hạng `B` với `F` ≈ 0,98).
  Nếu vậy kết luận đúng phải là "reputation đã đủ tốt cho việc chọn agent; `d` chỉ hữu ích khi
  cần chọn **ô** để audit".
- Chỉ có **94 FP / 748 ô / 164 cluster** trên confirmation: power thấp, **một null là kết quả
  hợp lý** và vẫn phải báo cáo.
- Giới hạn: output greedy 2023; `B/F` do evaluator chính thức chứ không phải nhãn người;
  `B=1,F=0` có thể phản ánh độ phủ mutation hẹp chứ không phải "model hiểu sai"; MBPP+ và
  HumanEval+ khác độ khó nên số tuyệt đối không so sánh trực tiếp; danh tính model không
  chuyển được giữa hai pool nên `Ft` chỉ có 5 đặc trưng; `F3` có M+5 tham số fit trên ~600 ô/fold
  nên vẫn có thể quá khớp dù có L2 — báo cáo cả Brier để thấy.
- **Không** dùng kết quả này để nói ECRT/ECRT-v2 tốt hơn, để claim tính mới của `d`, hay để
  nói gì về model 2026.

## 8. Cổng vận hành (không phải khoa học)

- `python -m thesis_pilot.feedback_features` kiểm tra SHA-256 của chính file này (hằng số
  `PROTOCOL_SHA` trong script) trước khi chạy; nếu file đổi sau khi khoá → dừng.
- Kết quả ghi một lần vào `results/thesis_feedback_features/results.json` bằng `write_once`
  (không ghi đè). Không ghi file nào khác.
- Không gọi model, không Docker, không network; chỉ đọc `results/`.
- Chạy được cả trong `.venv` (numpy 2.4.6) và python hệ thống — vì không import sklearn.

## 9. Ghi nhận preflight (29/11/2026, trước khi tính bất kỳ AP/AUC/Brier nào)

Đã chạy `python -m thesis_pilot.feedback_features --check`: chỉ đọc hình dạng dữ liệu, **không**
tính và **không** in bất kỳ endpoint nào, **không** ghi file kết quả.

| | HumanEval+ | MBPP+ |
|---|---|---|
| Ô `B=1` | 748 | 4.723 |
| FP | 94 | 783 |
| `d` nằm trong [0,1] | có | có |
| **Tỉ lệ ô có `d = 0`** | **94,65%** | **90,30%** |
| Số task mỗi fold | 33 / 28 / 31 / 32 / 25 | 66 / 68 / 55 / 71 / 67 |
| Ma trận `F3` | 748 × 17 | 4.723 × 27 |
| Fit một fold bằng `F3` | xác suất hữu hạn, trong (0,1) | như vậy |
| Ước tính 2.000 lần bootstrap | ~2–4 s | ~12–24 s (tuỳ máy) |

Hệ quả đã biết **trước** khi chấm điểm, và **không đổi thiết kế**:

- `d` rất thưa: trên HumanEval+ chỉ khoảng **5,35% số ô (~40 ô)** có `d > 0`. Vì vậy `F3`/`Fd`
  thực chất là phép thử trên ~40 ô chứ không phải trên 748, và power **còn thấp hơn** con số
  94 FP gợi ý. Đây là lý do dự đoán ở §7 nghiêng về một null.
- Đây cũng là lời giải thích cơ học cho việc phân vị 90 của `d` trên calibration bằng 0 (khi đó
  điều kiện "audit khi `d ≥` phân vị 90" chọn mọi ô): khi ≥90% ô có `d = 0`, phân vị 90 bằng 0
  với pool 12 model. Nói cách khác, protocol ECRT-v2 có **hai điều kiện xung đột** khi `d` thưa
  ("ngân sách 10% số ô" và "audit theo ngưỡng phân vị 90"); code đã theo điều kiện ngưỡng, nên
  ngân sách 10% không được giữ. Đây là thuộc tính của dữ liệu, đáng ghi lại thay vì suy đoán.
- Không đặc trưng, fold, endpoint, CI hay bảng quyết định nào bị thay đổi sau khi ghi nhận mục này.
