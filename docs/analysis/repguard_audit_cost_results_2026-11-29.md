# Kết quả & quyết định — Bảng quyết định audit theo chi phí (29/11/2026)

**Trạng thái:** đã chạy **một lần** theo `repguard_audit_cost_protocol_2026-11-29.md`
(SHA-256 `b466f77c…`). Kết quả: `results/thesis_audit_cost/results.json`.
Không model call, không Docker. **P1 PASS** (k tối ưu đơn điệu không giảm theo λ trên cả hai pool).

## 1. Kết quả chính: chính sách tối ưu là một **hàm bậc thang**, không phải một điểm cân bằng

| λ (một pass giả bỏ sót = bao nhiêu lần audit) | MBPP+ (dev) | HumanEval+ (conf) |
|---|---|---|
| 0 | k = 0 | k = 0 |
| 1 | k = 0 | k = 0 |
| **2** | **k = 10%, ε = 100** | **k = 5%, ε = 100** |
| **5** | **k = 10%, ε = 100** | **k = 10%, ε = 100** |
| 10 | k = 100% | k = 100% |
| 20 · 50 · 100 · 1000 | k = 100% | k = 100% |

Ba mức, hai ngưỡng: **bỏ qua → chỉ audit đầu bảng → audit tất cả**. Không có vùng nào mà
`k = 20–30%` là tối ưu.

## 2. Vì sao — mật độ FP biên quyết định tất cả

Mật độ pass giả biên theo từng đoạn (chế độ `ε = 100`, MBPP+):

| đoạn | nhãn thêm | FP bắt thêm | **FP/nhãn** |
|---|---|---|---|
| 0 → 1% | 47 | 29 | 0,617 |
| 1 → 2% | 47 | 40 | **0,851** |
| 2 → 5% | 142 | 84 | 0,592 |
| 5 → 10% | 236 | 125 | 0,530 |
| 10 → 20% | 473 | 62 | **0,131** |
| 20 → 30% | 472 | 48 | **0,102** |
| 30 → 50% | 945 | 121 | 0,128 |
| 50 → 100% | 2.361 | 274 | 0,116 |

Quy tắc: một nhãn đáng mua khi `FP/nhãn > 1/λ`.

- Đầu bảng (≤10%) có mật độ **0,53–0,85** → đáng mua ngay từ `λ ≈ 2`.
- Đoạn 10–30% có mật độ **0,10–0,13** → chỉ đáng khi `λ ≥ 8–10`.
- Nhưng đoạn **30–100% lại đậm hơn đoạn 20–30%** (0,116–0,128 so với 0,102) — vì pass giả tập
  trung theo task, nên sau khi bỏ qua dải giữa, phần đuôi vẫn còn các task "bẩn". Kết quả: khi
  `λ` vượt ngưỡng của dải giữa, nhảy thẳng lên **audit tất cả** thay vì dừng ở 20–30%.
- Ngưỡng: `λ* ≈ 1/0,11 ≈ 9` (MBPP+), `≈ 1/0,098 ≈ 10` (HumanEval+).

## 3. Regret của bốn quy tắc kinh nghiệm (so với tối ưu)

| λ | `R1` random 10% | `R2` `d` 10% | `R3` chia 80/20 | `R4` audit tất cả |
|---|---|---|---|---|
| 1 | +48,8% | +24,8% | +43,7% | **+503%** |
| 2 | +25,4% | **0%** | +20,0% | +219% |
| 5 | +31,4% | **0%** | +24,7% | +57,6% |
| 10 | +56,7% | +16,9% | +48,3% | **0%** |
| 20 | +203,5% | +123,8% | +186,5% | **0%** |
| 100 | +1.377% | +979% | +1.293% | **0%** |

(Trên HumanEval+ cùng hình dạng, regret nhỏ hơn ở λ nhỏ và lớn hơn ở λ lớn.)

Ba điều đọc được:

1. **`R2` (audit 10% theo `d`) là tối ưu trong toàn dải `λ ∈ [2, ~9]`** — không phải "gần tối ưu",
   mà **đúng** là tối ưu trên lưới. Quy tắc kinh nghiệm cũ hoá ra là quy tắc đúng.
2. **`R3` (chia 80/20) luôn kém `R2` 20–25%** trong dải đó — tức mất một phần tư hiệu quả để mua
   sự an toàn về calibration. Đó là **giá của ràng buộc**, không phải tối ưu chi phí.
3. **`R4` (audit tất cả) thảm hoạ khi `λ < 9`**: ở `λ = 1` nó đắt gấp **6 lần** tối ưu. Trực giác
   "kiểm hết cho chắc" sai rất đắt khi một lần audit đắt hơn một lỗi bỏ sót.

## 4. Q3 — điểm tối ưu theo chi phí **không** an toàn về calibration

MAE (`GoldOnly`) tại điểm tối ưu, chế độ `k = 10%, ε = 100`: **0,423** (MBPP+) và **0,351** (HE+),
so với MAE của `ε = 0` cùng `k` là 0,077 / 0,099. Tức điểm tối ưu chi phí **chính là** điểm tệ nhất
về ước lượng — đúng như #4 đã đo.

Hệ quả: hai mục tiêu **không** hoà giải được bằng việc chọn một `(k, ε)`. Muốn cả hai thì phải
**hiệu chỉnh** (IPW) hoặc chấp nhận ràng buộc calibration như #4 đề xuất. Đây là kết luận nối #4
với tài liệu chuẩn tắc: **giá của việc nhắm mục tiêu là mất tính đại diện, và không có `λ` nào
khiến nó miễn phí.**

## 5. Dự đoán trước so với thực tế

| Dự đoán (§6) | Thực tế | |
|---|---|---|
| `λ ≤ 2` → `k_opt ≤ 2%` | `k_opt` = 5–10% ở `λ = 2` | **Sai** — đầu bảng đậm hơn tôi nghĩ (0,53–0,85 FP/nhãn) nên đáng mua sớm |
| `λ ≥ 20` → `k_opt ∈ [10, 30]%` | `k_opt` = 100% | **Sai** — đuôi đậm hơn dải giữa nên nhảy thẳng lên 100% |
| `ε = 20` hiếm khi tối ưu chi phí | **không bao giờ** tối ưu trên lưới | **Đúng** |
| `R2` regret < 10% với `λ ∈ [5, 50]` | 0% ở λ ≤ 5–9, nhưng 17% ở λ=10 và 124% ở λ=20 | **Đúng một nửa** — chỉ đúng tới ngưỡng ~9 |

## 6. Đọc gì cho luận văn

Ba phát biểu bảo vệ được, có số:

1. **"Audit theo `d` ở mức 10% không chỉ tốt hơn — nó là tối ưu chi phí trong dải `λ ≈ 2–9`."**
   Đây là dạng câu mà hội đồng thích: có quy tắc, có ngưỡng, có điều kiện áp dụng.
2. **"Chia ngân sách 80/20 (khuyến nghị của #4) tốn 20–25% hiệu quả."** Nên phải nói rõ nó là
   *ràng buộc calibration*, không phải lựa chọn miễn phí. Nếu nói "chia ngân sách là tốt" mà không
   nêu giá, đó là bán hàng, không phải khoa học.
3. **"Quy tắc tối ưu có dạng bậc thang với hai ngưỡng `λ ≈ 2` và `λ ≈ 9`, và bỏ qua hẳn dải 20–30%."**
   Đây là phát hiện cấu trúc của #7, và nó giải thích được bằng mật độ FP — không phải quan sát rời.

## 7. Giới hạn

- `λ` là **giả định**, không đo được: một pass giả trong báo cáo tài chính đắt hơn nhiều một lần
  chạy test. Vì vậy bảng là **công cụ tra cứu**, không phải một con số đúng.
- Mô hình chi phí bỏ qua: chi phí sửa lỗi sau khi phát hiện, thời gian chờ, hậu quả xã hội, và việc
  audit có thể sai.
- Lưới rời: ngưỡng thật nằm giữa các mốc; `λ = 7` và `9` chưa được chấm.
- Q4 trong protocol dùng `λ = 20`, nhưng ở đó tối ưu là `k = N` nên chẩn đoán "hai mật độ gặp nhau"
  **suy biến** (nhánh `d` rỗng). Vì vậy §2 ở đây trình bày mật độ biên theo từng đoạn thay thế —
  ghi rõ là **chẩn đoán hậu kiểm**, không đổi endpoint nào.
- HumanEval+ đã dùng cho sáu câu hỏi; đây là confirmation cho câu hỏi này.
