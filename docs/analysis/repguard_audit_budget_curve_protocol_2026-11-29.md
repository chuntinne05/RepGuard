# Protocol khoá — Đường ngân sách audit: bao nhiêu nhãn vàng là đủ (29/11/2026)

**Trạng thái:** viết và hash **TRƯỚC** khi tính bất kỳ đường cong capture nào.
Không sinh dữ liệu, không gọi model, không Docker, không network: chỉ đọc `results/` đã có.
Chạy **một lần**; không đổi lưới `k`, scorer hay tiêu chí sau khi thấy kết quả.

## 1. Câu hỏi

Feedback `B` miễn phí nhưng bị censored; nhãn vàng `F` thì tốn tiền. Vậy:

- **Q1:** Ở mỗi mức ngân sách `k`, xếp hạng theo bất đồng `d` bắt được bao nhiêu pass giả, so với
  `Random`, `AgentRep` (reputation mức agent) và `ActionValue` (học từ đặc trưng)?
- **Q2 (quyết định):** để **đạt cùng mức bắt** của `d` tại ngân sách 10%, mỗi baseline cần bao
  nhiêu nhãn? Đây là con số trả lời "`d` tiết kiệm bao nhiêu nhãn vàng".
- **Q3:** Mỗi phương pháp cần bao nhiêu nhãn để bắt 50% và 90% tổng số pass giả hiện có?
- **Q4 (phụ, mô tả):** khi có 2 agent gian lận tổng hợp, đường cong của `d` thay đổi thế nào?

## 2. Dữ liệu và chia tập (dùng lại **đúng** chia tập đã khoá trước đó)

| Pool | File | Model | Task | Cấu trúc cal/conf | Vai trò |
|---|---|---|---|---|---|
| MBPP+ v0.2.0 | `thesis_evalplus_disagreement_v3/eval_{development,confirmation}.jsonl` + `exec_cache/` | 22 | 200 dev + 339 conf | đúng như v3 | **Development** (mô tả) |
| HumanEval+ v0.1.10 | `thesis_ecrt_v2/confirm_humaneval/eval.jsonl` + `exec_cache/` | 12 | 164 | 32 cal / 132 conf, seed `20261123`, đúng như 28/11 | **Confirmation** |

- Chia tập **không** được chọn lại: MBPP+ dùng `evalplus_disagreement.load_evals()`; HumanEval+
  dùng hoán vị `default_rng(20261123)` rồi lấy 20% đầu làm calibration (tái tạo 28/11).
- Chỉ dùng ô `B=1`. `d` tính bằng `evalplus_disagreement.disagreement()` (không viết lại).

## 3. Scorer (giữ nguyên tên và định nghĩa của v3)

| Tên | Định nghĩa |
|---|---|
| `Random` | kỳ vọng giải tích `k · FP / N` (không phải một lần rút) |
| `AgentRep` | `Beta(1,1)` của `P(F=0 \| B=1, model)` ước lượng **trên calibration** của pool |
| `ActionValue` | logistic L2 trên `[one-hot model, frac, n_base, loglen]`, fit trên calibration |
| `Disagreement` | **`d`**, không học gì |
| `Disagreement+AV` | logistic L2 trên bộ đặc trưng của `ActionValue` + `d` (phụ) |

`ActionValue` và `Disagreement+AV` dùng **cùng** bộ đặc trưng như v3 nhưng solver numpy
(Newton/IRLS, `λ = 1,0`, **không** chuẩn hoá cột) thay cho sklearn (môi trường `.venv` không có
sklearn). Đây là cùng một bài toán tối ưu, khác solver → được kiểm chứng bằng §5.

## 4. Lưới ngân sách và endpoint

`k ∈ {0, 1, 2, 5, 10, 20, 30}%` của `N` = số ô `B=1` trong tập đánh giá (làm tròn bằng
`budget_k` của v3). `k = 0` là mốc.

1. `caught(k)` cho mỗi scorer ở mỗi `k`, cả hai pool (mọi giá trị, không chọn `k` đẹp).
2. `Δ(k) = caught_Disagreement(k) − max(Random, AgentRep, ActionValue)`, CI95 bootstrap theo
   **task** (2.000 lần, seed `20261122` như v3, dùng `clustered_bootstrap` của v3).
3. **`labels_to_match`** (Q2): số nhãn tối thiểu để mỗi baseline đạt `caught_Disagreement(10%)`;
   nếu không đạt trong `N` nhãn → báo `> N`.
4. **`k50`, `k90`** (Q3): số nhãn tối thiểu để mỗi scorer bắt 50% / 90% tổng FP.
5. `FP biên/nhãn` giữa hai mốc liền kề của lưới.
6. AP của từng scorer (để nối với kết quả #3 ngày 29/11, không dùng để tuyên bố mới).

## 5. Kiểm tra tái lập (điều kiện tiên quyết, không phải kết quả)

Code **phải** tái tạo hai kết quả đã khoá ở `k = 10%`:

| Pool | `caught_Disagreement` | `Δ` | CI95 |
|---|---|---|---|
| MBPP+ pool 22 | phải đúng **278** | **132** (±5) | ~[67, 185] |
| HumanEval+ | phải đúng **28** | **12** (±2) | ~[−1, 24] |

Lệch quá dung sai → **dừng**, báo lỗi tái lập, không diễn giải bất kỳ đường cong nào.
Đây là cách duy nhất để biết harness mới (không sklearn) đo đúng cùng đại lượng.

## 6. Tiêu chí và cách đọc (viết trước)

- **P1 (kiểm được, trên MBPP+ — development):**
  `labels_to_match(AgentRep) ≥ 2 × k(10%)` **và** `labels_to_match(Random) ≥ 2 × k(10%)`.
  Đạt → "audit theo `d` tiết kiệm ≥ 2 lần nhãn so với hai baseline yếu"; không đạt → chỉ được
  nói "`d` xếp hạng tốt hơn", không nói "tiết kiệm nhãn".
- **P2 (mô tả, HumanEval+ — confirmation):** báo toàn bộ đường cong, `k50`, `k90`,
  `labels_to_match`. Không có cổng nhị phân, vì câu hỏi capture tại `k = 10%` trên chính tập này
  **đã** được hỏi và trả lời ngày 28/11; hỏi lại ở cùng `k` là re-test, không được phép.
- **Không** chọn `k` sau khi thấy đường cong. Nếu 10% hoá ra không phải điểm tốt, đó là **phát
  hiện**, không phải lý do đổi lưới.

## 7. Dự đoán trước

- `caught(k)` tăng đơn điệu nhưng **bão hoà sớm** vì FP tập trung (Gini 0,79–0,87): dự đoán `d`
  đạt 90% FP với **≤ 30%** nhãn trên MBPP+ và **≤ 40%** trên HumanEval+.
- `Random` và `AgentRep` gần như tuyến tính → `labels_to_match` của chúng sẽ vượt `N` hoặc rất
  lớn. Nếu ngược lại (baseline đạt mức của `d` với ít nhãn hơn 2×), P1 fail.
- Arm gian lận: `d` sẽ **bắt tốt** hai agent hardcode (chúng khác plurality 100% nên `d = 1`),
  nhưng đường cong sẽ cho thấy chi phí: thêm ô vào mẫu số làm giảm tỉ lệ tiết kiệm. Kết quả này
  **không** nói gì về collusion tinh vi (đã có F6: `d` vỡ khi các agent gian lận cho ra output
  giống nhau).

## 8. Giới hạn

- Output greedy 2023; `B/F` do evaluator chính thức, không phải nhãn người.
- HumanEval+ đã dùng cho ba câu hỏi (ECRT-v2, audit 28/11, đặc trưng 29/11) → **không** phải dữ
  liệu mới; chỉ dùng để mô tả, không phải xác nhận độc lập.
- `k50`/`k90` là **cận trên** vì lưới rời: giá trị thật nằm giữa hai mốc lưới.
- `Random` là kỳ vọng giải tích, không phải một lần rút ngẫu nhiên; CI của `Δ` vẫn bao gồm biến
  thiên do chọn task.
- Agent gian lận là **tổng hợp** (hardcode output base), không phải hành vi model thật; các task
  không có output thực thi sẽ không có ô gian lận và được đếm riêng.
- Không claim tính mới của `d`; không claim ECRT/ECRT-v2 tốt hơn; không dùng kết quả này để nói
  về model 2026.

## 9. Cổng vận hành

- `python -m thesis_pilot.audit_budget` kiểm SHA-256 của file này trước khi chạy; kết quả ghi một
  lần vào `results/thesis_audit_budget/results.json` bằng `write_once`.
- `python -m thesis_pilot.audit_budget --check` chỉ kiểm hình dạng, chia tập và tái lập §5 ở mức
  tối thiểu, không in đường cong đầy đủ.
- Không gọi model, không Docker, không network; chỉ đọc `results/`.
