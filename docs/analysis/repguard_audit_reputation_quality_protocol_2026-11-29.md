# Protocol khoá — Chính sách audit có làm hỏng ước lượng uy tín không (29/11/2026)

**Trạng thái:** viết, sửa (xem §10), và hash **TRƯỚC** khi tính bất kỳ ρ/MAE nào.
Không sinh dữ liệu, không gọi model, không Docker: chỉ đọc `results/` đã có.
Chạy **một lần**; không đổi lưới ε, thước đo hay tiêu chí sau khi thấy kết quả.

## 1. Câu hỏi

Ba kết quả trước đã chốt: (i) pass giả tập trung và `B=1` là feedback bị che; (ii) `d` xếp hạng ô
tốt hơn hẳn reputation/danh tính model; (iii) audit theo `d` tiết kiệm 2,2–3,6× nhãn để **bắt lỗi**.
Nhưng audit sinh ra **hai** sản phẩm: một phán quyết (dùng ngay) và **một nhãn** (dùng để xây uy
tín). Câu hỏi của protocol này chỉ về sản phẩm thứ hai:

- **Q1 (primary):** với **cùng ngân sách nhãn**, xây uy tín từ mẫu chọn theo `d` có cho **ước lượng
  năng lực agent** tệ hơn mẫu **ngẫu nhiên** không? (Mẫu theo `d` bỏ hẳn tầng `d = 0`, tức 94,7%
  số ô, nên có lý do để nghi ngờ.)
- **Q2:** trộn hai cách (ε-mixed) có khôi phục được chất lượng ước lượng mà vẫn giữ phần lớn sức
  phát hiện không? Điểm nào trên đường Pareto là hợp lý?
- **Q3 (mô tả):** ước lượng xấu đi như thế nào khi số task đã xử lý tăng (20 / 50 / 100 task)?
- **Q4 (phụ, cơ chế):** ở ngân sách nhỏ, phần "chưa audit" chiếm bao nhiêu phần của ước lượng?
  (Đây là câu hỏi về **độ pha loãng**, xem §4 và §10.)

Đây **không** phải phép thử "ECRT có tốt hơn baseline không" — câu đó đã trả lời (không) và không
mở lại ở đây.

## 2. Dữ liệu và vai trò

| Pool | File | Model | Ô `B=1` (tập đánh giá) | Vai trò |
|---|---|---|---|---|
| MBPP+ v0.2.0 | `thesis_evalplus_disagreement_v3/eval_{development,confirmation}.jsonl` | 22 | 4.723 (327 task) | **Development** |
| HumanEval+ v0.1.10 | `thesis_ecrt_v2/confirm_humaneval/eval.jsonl` | 12 | 609 (117 task trong 132) | **Confirmation** |

Dùng lại **đúng** hàm và chia tập của #2/#3: `evalplus_disagreement.build_pool`,
`audit_budget.he_evals`, `audit_budget.load_outs`. `d` tính bằng `disagreement()` của v3, không
viết lại. (Task không có ô `B=1` nào không đóng góp gì — do đó 327/117 thay vì 339/132.)

**Sổ nhãn (fairness):** mọi arm trong mọi pool nhận **cùng một** tập gold calibration (MBPP+ 704 ô;
HumanEval+ 384 ô, trong đó 139 ô `B=1`). Biến duy nhất giữa các arm là **ô nào trong tập đánh giá
được audit**. Không arm nào nhận thêm gold nào khác.

## 3. Arm (chính sách audit) và ngân sách

Ngân sách `k = round(b · N)` với `N` = số ô `B=1` của tập đánh giá, `b ∈ {0,10; 0,20}` —
`b = 0,10` là **primary**, `b = 0,20` là **phụ** (kiểm tra độ nhạy với độ khan nhãn; #2 đã cho thấy
từ 20% trở đi giá trị biên sụp, nên đây là mốc so sánh hợp lý).

Với `ε ∈ {0, 20, 50, 80, 100}%`:

- `ε`% của `k`: lấy ô có **`d` cao nhất** trong toàn bộ ứng viên.
- phần còn lại: lấy ô có **giá trị giả ngẫu nhiên cao nhất**, với
  `u(m,t) = sha256("q4|<m>|<t>")/2^64` — **tất định theo ô**, để phép chọn là hàm của tập task
  (cần cho bootstrap) và tái lập được.

`ε = 0` là ngẫu nhiên thuần; `ε = 100` là `d` thuần.

## 4. Ước lượng uy tín: hai estimand, vai trò khác nhau

Mục tiêu chung: `e_i = P(F=0 | B=1, agent i)`, Beta(1,1), `ê_i = α/(α+β)`.

**(A) `GoldOnly` — PRIMARY.** Chỉ dùng ô **đã audit**:
`α += fp`, `β += 1−fp`; ô chưa audit **không đóng góp gì**.

Đây là ước lượng đúng câu hỏi: *"dòng nhãn vàng thu được nói gì về agent"*, không bị pha loãng bởi
giả định nào về phần chưa audit. Chính sách audit là biến duy nhất.

**(B) `ECRT-soft` — PHỤ (cơ chế).** Như ECRT thật: ô chưa audit đóng góp
`p_fp = 1−p_correct` với `p_correct = sens·π / (sens·π + (1−spec)(1−π))` tính trên gold calibration
(đúng công thức `FeedbackReliabilityEstimator`); ô đã audit đóng góp gold.

Ước lượng này **bị pha loãng có chủ đích** bởi giả định `p_fp` cho mọi ô chưa audit. Nó không
dùng để xếp hạng chất lượng chính sách, mà để trả lời Q4: ở ngân sách nhỏ, uy tín "thật" (theo
ECRT) gần như **không phụ thuộc** vào audit — một phát hiện phụ có giá trị riêng.

**(C) Chân lý `e_i*`:** dùng `fp` của **100%** ô, cùng khung Beta (chỉ dùng để chấm điểm).

## 5. Endpoint

Với mỗi pool, mỗi `b`, mỗi `ε`:

1. **ρ = Spearman** giữa `ê` và `e*` trên các agent — endpoint chính, vì quyết định là **xếp hạng
   agent**. Tính cho `GoldOnly` (primary) và `ECRT-soft` (phụ).
2. **MAE** = trung bình `|ê_i − e*_i|`.
3. **Chẩn đoán cơ chế** (chỉ `GoldOnly`, `b = 0,10`): tỉ lệ `fp` trong mẫu audit so với tỉ lệ nền;
   số ô audit mỗi agent; `d` trung bình mỗi agent; tương quan giữa `d` trung bình và số lần bị audit;
   **thiên lệch mỗi agent** = (tỉ lệ FP trong mẫu audit của agent) − (tỉ lệ FP thật của agent).
4. **Mô tả:** agent được chọn (ê thấp nhất, `GoldOnly`) có phải agent tốt nhất thật không.
5. **Q3:** lặp (1)+(2) trên tiền tố 20 / 50 / 100 task.
6. **Q4:** đóng góp của phần "chưa audit" vào α và β của `ECRT-soft` (tỉ lệ khối lượng).

CI95: bootstrap theo **task**, 2.000 lần, seed `20261129`: resample task có hoàn lại, **chọn lại
audit** trên tập đã resample (nhờ `u` tất định), refit, tính lại. Báo CI cho ρ, MAE, và cho
`Δ = (arm) − (ε=0)`.

## 6. Tiêu chí (viết trước, không đổi)

- **P1 (primary): HumanEval+, `GoldOnly`, `b = 0,10`.** `d` **không** làm hỏng ước lượng nếu
  **đồng thời** `ρ(ε=100) ≥ 0,9 × ρ(ε=0)` **và** `MAE(ε=100) ≤ 1,5 × MAE(ε=0)`.
  - Đạt → một chính sách phục vụ cả phát hiện và ước lượng.
  - Không đạt → phải chia ngân sách; ghi mức ε nhỏ nhất đạt cả hai điều kiện làm khuyến nghị.
- **P1b (độ nhạy): cùng công thức ở `b = 0,20`.** Bắt buộc báo, để phân biệt "`d` làm hỏng ước
  lượng" với "10% nhãn quá ít cho cả hai chính sách" (nếu cả hai arm đều ρ thấp ở 10% nhưng cùng
  tốt lên ở 20%, kết luận là khan nhãn, không phải chính sách).
- **P2 (MBPP+, development):** báo toàn bộ, không dùng để tuyên bố.
- **P3 (mô tả):** đường Pareto `MAE` vs `số pass giả bắt được` (số bắt được lấy từ #2) theo ε.
- Không chọn ε sau khi thấy số; nếu ε tốt nhất không nằm trên lưới, ghi lại là giới hạn của lưới.

## 7. Dự đoán trước

- `ρ(ε=100) < ρ(ε=0)` trên `GoldOnly`, cả hai pool, vì mẫu bỏ toàn bộ tầng `d = 0`.
- Thiên lệch **không đều giữa các agent**: agent có lời giải "lạ" bị audit nhiều → tỉ lệ FP quan
  sát cao hơn thực tế → **đảo thứ hạng**, không chỉ dịch mức.
- `ε = 80` khôi phục phần lớn ρ của `ε = 0` trong khi vẫn giữ phần lớn sức phát hiện.
- `ECRT-soft` gần như **bất biến** theo ε (bị pha loãng), tức ρ của nó thấp và ít phụ thuộc chính
  sách → kết luận phụ: ở ngân sách nhỏ, "uy tín của ECRT" không học được từ audit.
- Ở `b = 0,20`, cả hai arm tốt lên rõ rệt so với `b = 0,10` (nhiều nhãn hơn/agent).

## 8. Giới hạn

- HumanEval+ đã dùng cho bốn câu hỏi; đây là confirmation cho **câu hỏi này**, không phải dữ liệu mới.
- `B/F` do evaluator chính thức; `F` là proxy (qua 30 input đột biến), không phải sự thật tuyệt đối.
- Ở `b = 0,10` HumanEval+ chỉ ~61 ô cho 12 agent ≈ 5 nhãn/agent: `GoldOnly` vì thế **rất nhiễu**;
  P1b (20%) là lưới an toàn để không diễn giải nhiễu thành hiệu ứng chính sách.
- Arm ngẫu nhiên dùng `u` tất định theo ô (không phải Bernoulli thật) để bootstrap hợp lệ; `u` đều
  trên ô nên kỳ vọng không đổi.
- Không claim tính mới của `d`; không claim ECRT/ECRT-v2 tốt hơn; không nói gì về model 2026.

## 9. Cổng vận hành

- `python -m thesis_pilot.audit_reputation` kiểm SHA-256 của file này; kết quả ghi **một lần** vào
  `results/thesis_audit_reputation/results.json` bằng `write_once`.
- `python -m thesis_pilot.audit_reputation --check` chỉ in hình dạng, sổ nhãn, kích thước mẫu audit
  và `p_correct` (không in ρ/MAE).
- Không gọi model, không Docker, không network; chỉ đọc `results/`.

## 10. Nhật ký sửa đổi (trước khi tính bất kỳ ρ/MAE nào)

**Sửa 1 — 29/11/2026, sau `--check`, trước endpoint.** Bản đầu chỉ có **một** estimator: Beta trộn
gold cho ô đã audit với `p_fp` giả định cho ô chưa audit (đúng ECRT). Phân tích cơ học cho thấy với
ngân sách 10% nó **bị pha loãng**: mỗi agent có ~45–200 ô chưa audit đóng góp `α += 0,06–0,13` và
`β += 0,87–0,94` mỗi ô, nên tổng khối lượng giả định lớn hơn gold hàng chục lần → `ê_i ≈ p_fp` cho
**mọi** agent, bất kể chính sách. Khi đó ρ sẽ gần 0 cho **mọi** arm và thí nghiệm không phân biệt
được gì (một null không diễn giải được, đúng loại null mà §6 P1b sinh ra để tránh).

Vì vậy: thêm `GoldOnly` làm **primary** (chỉ gold, không giả định gì về ô chưa audit), giữ bản
ECRT-soft làm **phụ** để đo chính hiện tượng pha loãng (Q4), và thêm `b = 0,20` làm lưới độ nhạy.

Lý do sửa là **phân tích**, không phải dữ liệu: chưa có ρ/MAE nào được tính trước khi sửa (chỉ có
`--check`: hình dạng, `k`, `p_correct` = 0,8693 / 0,9424). Các tiêu chí P1/P1b, lưới ε, seed và
cách bootstrap **không** đổi.
