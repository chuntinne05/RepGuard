# Protocol khoá — Bảng quyết định audit theo chi phí (29/11/2026)

**Trạng thái:** viết và hash **TRƯỚC** khi tính bất kỳ chi phí kỳ vọng nào.
Không sinh dữ liệu, không gọi model, không Docker. Chạy **một lần**.

## 1. Câu hỏi

Ba kết quả trước cho ta hai trục rời nhau: số pass giả bắt được (theo `k`, `ε`) và chất lượng ước
lượng uy tín (theo `k`, `ε`). Nhưng người làm thật không tối ưu hai trục đó — họ tối ưu **chi phí**.
Câu hỏi:

- **Q1:** với tỉ lệ chi phí `λ` = (một pass giả bị bỏ sót) / (một lần audit), cặp `(k, ε)` nào tối
  thiểu chi phí kỳ vọng?
- **Q2:** một quy tắc kinh nghiệm ("audit 10% theo `d`") lỗ bao nhiêu so với tối ưu?
- **Q3:** điểm tối ưu theo chi phí có **an toàn về calibration** không (MAE so với ngẫu nhiên)?
- **Q4 (cơ chế):** điểm tối ưu có nằm đúng chỗ **FP biên của nhánh `d` cân bằng với tỉ lệ nền** không?

## 2. Dữ liệu

Hai pool như #2–#4 (dùng lại `evalplus_disagreement.build_pool`, `audit_budget.load_outs`,
`audit_budget.he_evals`, `audit_reputation.reliability`):

| Pool | Model | Ô `B=1` | FP | Vai trò |
|---|---|---|---|---|
| MBPP+ | 22 | 4.723 | 783 | development |
| HumanEval+ | 12 | 609 | 86 | confirmation |

## 3. Hàm chi phí (viết trước, không đổi)

Với một chính sách audit chọn tập `A` (|A| = k) trong số `N` ô `B=1`:

```
FP_total   = số pass giả của pool
caught(A)  = số ô trong A có F = 0        (audit phát hiện và chặn được)
C(A; λ)    = λ · (FP_total − caught(A)) + |A|
```

- `λ = 0` → chỉ quan tâm tiền audit (tối ưu: `k = 0`).
- `λ` lớn → audit càng nhiều càng tốt, tới `k = N`.
- Đơn vị: 1 audit = 1. `λ` là **số lần audit** mà một pass giả bị bỏ sót đáng để đổi.

Lưới: `k ∈ {0, 1, 2, 5, 10, 20, 30, 50, 100}%` (thêm 50/100 để `λ` lớn có điểm tối ưu xác định),
`ε ∈ {0, 20, 50, 80, 100}%`, `λ ∈ {0, 1, 2, 5, 10, 20, 50, 100, 1000}`.

Chọn tập `A` bằng đúng `audit_reputation.select_audits(cells, eps, budget)` (đã khoá ở #4): `ε⋅k` ô
có `d` cao nhất, phần còn lại theo `u` tất định.

## 4. Endpoint

1. **`argmin`**: với mỗi `λ`, mỗi pool → `(k, ε)` tối thiểu `C`, và `C_opt`.
2. **Regret** của bốn quy tắc kinh nghiệm, tính theo `%` so với `C_opt`:
   - `R1`: `k=10%, ε=0` (audit ngẫu nhiên 10%)
   - `R2`: `k=10%, ε=100` (audit theo `d` 10%)
   - `R3`: `k=10%, ε=20` (chia ngân sách như #4 đề xuất)
   - `R4`: `k=100%` (audit tất cả)
3. **MAE** tại `argmin` (dùng `audit_reputation.evaluate(..., budget=k)` với `GoldOnly`) và so với
   MAE của `ε=0` cùng `k` — trả lời Q3.
4. **Q4:** ở `argmin`, tính (a) tỉ lệ FP biên của các ô `d`-chọn (FP / số ô `d`-chọn) và (b) tỉ lệ
   FP của phần `u`-chọn; báo cả hai và khoảng cách. Kỳ vọng: `argmin` nằm nơi hai tỉ lệ này gần nhau.

## 5. Tiêu chí

- **P1 (kiểm được):** `k_opt(λ)` **đơn điệu không giảm** theo `λ` trên **cả hai** pool. Nếu vi phạm,
  báo cáo nguyên nhân (lưới rời hoặc nhiễu ở `k` nhỏ) — không sửa lưới.
- Không có cổng "thành công": đây là nghiên cứu chuẩn tắc/mô tả. Mọi con số đều phải báo.

## 6. Dự đoán trước

- `λ ≤ 2` → `k_opt ≤ 2%`, `ε` vô nghĩa (chênh lệch trong sai số).
- `λ ≥ 20` → `k_opt ∈ [10%, 30%]`, `ε_opt ∈ {80, 100}`.
- `ε = 20` **hiếm khi** tối ưu theo chi phí; nó là điểm thoả hiệp do **ràng buộc calibration** (#4),
  không phải do chi phí. Nếu đúng, kết luận là: hai mục tiêu này **không** hoà giải được bằng một
  điểm duy nhất, mà bằng **ràng buộc**.
- `R2` (audit 10% theo `d`) có regret **nhỏ** (< 10%) với `λ ∈ [5, 50]`, tức "quy tắc kinh nghiệm
  cũng được" — một kết luận thực dụng, không hào nhoáng nhưng đúng.

## 7. Giới hạn

- `λ` là tham số **giả định**, không đo được từ dữ liệu: giá trị thật phụ thuộc miền (một pass giả
  trong báo cáo tài chính đắt hơn nhiều so với một lần chạy thêm test). Vì vậy báo cáo **cả bảng**,
  không chọn một `λ` "đúng".
- "Audit phát hiện được FP" giả định rằng audit luôn cho kết luận đúng và dùng ngay được; chi phí
  sửa chữa/hậu quả xã hội không nằm trong mô hình.
- Lưới rời: `k_opt` chỉ là điểm trên lưới, không phải cực trị thật.
- HumanEval+ đã dùng cho sáu câu hỏi; đây là confirmation cho câu hỏi này.
- Không claim tính mới của `d`; không claim về model 2026.

## 8. Cổng vận hành

- `python -m thesis_pilot.audit_cost` kiểm SHA-256; ghi **một lần** vào
  `results/thesis_audit_cost/results.json` bằng `write_once`.
- `python -m thesis_pilot.audit_cost --check` chỉ in lưới và hình dạng pool (không in chi phí/argmin).
- Không gọi model, không Docker, không network.
