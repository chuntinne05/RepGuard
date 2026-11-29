# Kết quả & quyết định — Đặc trưng rẻ dự báo pass giả (29/11/2026)

**Trạng thái:** đã chạy **một lần** lúc 12:46 ngày 29/11/2026 theo
`repguard_false_pass_feature_protocol_2026-11-29.md` (SHA-256 `2371a2a3…`).
Kết quả: `results/thesis_feedback_features/results.json` (ghi bằng `write_once`, không ghi đè).
Không gọi model, không Docker, không network; chỉ đọc `eval.jsonl` + `exec_cache/` đã có.
**Primary: PASS** — `ΔAP = +0,1869`, CI95 `[+0,0823, +0,2991]`, cận dưới > 0.

## 1. Kết quả

### Primary (HumanEval+, 164 task / 12 model / 748 ô `B=1` / 94 FP, tỉ lệ nền 12,57%)

| | AP | CI95 của Δ so với `F2` | lift@10% |
|---|---|---|---|
| `F0` (prior) | 0,1144 | — | 0,85 |
| `F1` (danh tính model) | 0,1296 | — | 0,53 |
| `F2` (+ `frac`, `n_base`, `len`) | 0,1357 | — | 0,64 |
| **`F3` (+ `d`, `d0`)** | **0,3226** | **+0,1869 [+0,0823, +0,2991] · PASS** | 2,65 |
| `Fd` (bỏ danh tính model) | 0,2954 | +0,1598 [+0,0660, +0,2860] | 2,76 |
| `d` thuần, không học | **0,3261** | `d − AgentRep` = +0,1962 [+0,1020, +0,2986] | **3,18** |
| `AgentRep` (Beta v3) | 0,1299 | — | 0,64 |

AUC: `F3` 0,639 · `Fd` 0,638 · `d` 0,616 · `F2` 0,560 · `F1` 0,544 · `AgentRep` 0,546 · `F0` 0,429.
Brier: `F3` 0,0991 · `Fd` 0,1000 · `F0` 0,1104 · `AgentRep` 0,1106 · `F2` 0,1130. (Brier của `d`
không phải xác suất nên **không** so sánh — cột này chỉ có nghĩa với `F*`.)

### Development (MBPP+, 339 task / 22 model / 4.723 ô / 783 FP, nền 16,58% — chỉ mô tả)

| | AP | lift@10% |
|---|---|---|
| `F2` | 0,3045 | 2,12 |
| `F3` | 0,4601 | 3,46 |
| `Fd` | 0,4369 | 3,42 |
| `d` thuần | 0,3929 | 3,55 |
| `F3 − F2` | +0,1556 [+0,1081, +0,2100] | — |

### Transfer (đặc trưng không phụ thuộc danh tính model)

`Ft` fit trên **MBPP+** (22 model) → chấm trên **HumanEval+** (12 model khác pool):
**AP 0,3393** so với nền 0,1257, lift@10% **3,29**, Brier 0,1409.

## 2. Đọc kết quả

1. **Cổng primary pass với biên rộng**: `d` mang thông tin **ngoài** danh tính model, độ khó task
   và độ dài lời giải (CI dưới 0,082 — không sát 0). Đây là câu hỏi mở thật sự trước khi chạy:
   "`d` có chỉ là proxy của task khó / model giỏi không?" Trả lời: **không**.
2. **Mô hình học không thêm gì so với `d` thuần trên confirmation**: 0,3226 so với 0,3261
   (chênh 0,0035 ≈ 1% tương đối). Trên development thì mô hình **có** thêm (0,4601 so với
   0,3929), nhưng theo đúng protocol, dev không dùng để tuyên bố. → **Chọn `d` làm scorer**
   (xem §4).
3. **Reputation không xếp hạng được ô**: `AgentRep` AP 0,1299 ≈ nền 0,1257; `F1` (danh tính
   model) 0,1296. Nói cách khác: biết model nào giỏi **không** giúp chọn ô nào để audit — đây
   là luận điểm cấu trúc của luận văn, giờ có ablation sạch trên hai dataset độc lập.
4. **Tín hiệu nằm ở đuôi, không nằm ở toàn bộ phân bố**: 94,65% ô có `d = 0`, nhưng chỉ ~40 ô
   `d > 0` đã đủ nâng AP từ 0,136 lên 0,326. Pass giả **tập trung** đúng vào nhóm nhỏ đó —
   nhất quán với Gini 0,87 của v3 trên HumanEval+.
5. **Transfer được mà không cần refit**: fit trên MBPP+ (22 model) áp cho 12 model khác pool
   vẫn được AP 0,339, cao hơn cả `Fd` fit tại chỗ (0,295). Tức là `d` là đại lượng **theo cấu
   trúc task**, không phải theo model — hỗ trợ dùng nó trên pool mới mà không cần lịch sử.

## 3. Dự đoán trước so với thực tế (ghi lại cả chỗ sai)

| Dự đoán (protocol §7/§9) | Thực tế | Đánh giá |
|---|---|---|
| `F3 > F2` nhưng `ΔAP < 0,05`, CI **có thể chạm 0** | `ΔAP = +0,187`, CI `[0,082, 0,299]` | **Sai về độ lớn**, đúng về chiều |
| "94,65% ô `d = 0` → power thấp → nghiêng về null" | Pass rõ ràng | **Sai**: FP tập trung ở đuôi nên 40 ô `d>0` là quá đủ; tỉ lệ `d=0` cao không giới hạn AP |
| "Phần lớn lift đến từ danh tính model (ρ≈0,98)" | Danh tính model ≈ nền (0,1296 vs 0,1257) | **Sai**: ρ(B,F) đo mức **agent**, không đo mức **ô** |
| "`F3 − F2` nhỏ vì `F2` đã bắt gần hết" | `F2` 0,1357 ≈ nền | **Sai** |

Việc ghi lại bốn dự đoán sai này là một phần của kết quả: nó cho thấy AP ở mức ô **không**
suy ra được từ các chẩn đoán mức agent đã có, và đó chính là khoảng trống mà luận văn lấp.

## 4. Quyết định theo §6 (đã khoá trước khi chạy)

Dòng 1 của bảng §6: **P1 pass → mở #2 (đường ngân sách audit); C11 có dạng thứ hai, độc lập
với budget.**

**Làm rõ hậu kiểm (ghi rõ là hậu kiểm, không đổi endpoint):** §6 nói "dùng `F3` làm scorer cho
#2". Dữ liệu cho thấy `F3 ≈ d` trên confirmation (0,3226 vs 0,3261) và `d` **đơn giản hơn,
không cần train, không cần lịch sử model, transfer được**. Vì vậy #2 sẽ dùng **`d`** làm scorer
chính, và báo `F3` như một biến thể "không tệ hơn" (dev). Đây là **đơn giản hoá**, không phải
chọn số đẹp hơn: hai giá trị không phân biệt được về mặt thực dụng, và `d` rẻ hơn.

## 4b. Trần của `d`: chỉ 28–35% pass giả là **bị tranh chấp** (thêm 29/11, hậu kiểm, 0 compute)

Khi chuẩn bị packet cho nghiên cứu nguyên nhân, một con số lộ ra và nó giải thích **toàn bộ** hình
dạng các kết quả trước:

| | FP | `d > 0` (tranh chấp) | `d = 0` (đồng thuận) | bắt được @10% | % tranh chấp bắt được |
|---|---|---|---|---|---|
| MBPP+ | 783 | **275 (35,1%)** | 508 | 278 | **275/275 = 100%** |
| HumanEval+ | 86 | **24 (27,9%)** | 62 | 28 | **24/24 = 100%** |

Đọc bảng này:

1. **`d` không bỏ sót pass giả nào mà nó *có thể* thấy.** Ở ngân sách 10%, nó bắt **toàn bộ** các ô
   tranh chấp (275/275 và 24/24); phần dôi ra (278−275 = 3, 28−24 = 4) chỉ là tie-break ngẫu nhiên
   trong khối `d = 0`.
2. **72% pass giả còn lại là "cả làng cùng sai"** — mọi model cho ra cùng một output sai, nên
   `d = 0` và **không tín hiệu nào dựa trên bất đồng có thể thấy chúng**. Đó không phải hạn chế của
   cách xếp hạng, mà là **trần cấu trúc**.
3. Vì thế ba kết quả trước trở nên nhất quán:
   - AP chỉ ~0,33–0,39 (không thể cao hơn khi 72% dương tính nằm lẫn trong khối `d=0`);
   - đường cong ngân sách **bão hoà ngay sau 10%** (#2): không còn gì để tìm;
   - `k90` cần ~86% nhãn: để bắt 90% FP, bắt buộc phải **quét gần hết** vì phần lớn FP chỉ tìm được
     bằng duyệt vét.
4. Hệ quả thực hành, và đây là câu nên viết: **kiểm định có thể được "triage" cho lỗi tranh chấp,
   nhưng lỗi đồng thuận chỉ tìm được bằng kiểm tra vét**. Hai loại lỗi này cần hai chiến lược khác
   nhau, và `d` chỉ giải quyết loại thứ nhất.

Ghi chú: con số này **hậu kiểm** (phát hiện khi làm packet), không nằm trong protocol #3, và **không**
đổi bất kỳ endpoint nào đã báo. Nó là *diễn giải* cho các con số đã có, không phải kết quả mới.

## 5. Quan hệ với kết quả 28/11 (HumanEval+ audit allocation, `+12, CI [-1, 24]`)

Hai kết quả **không mâu thuẫn**, vì khác endpoint:

| | 28/11 | Hôm nay |
|---|---|---|
| Endpoint | số FP bắt được tại `k = 61` ô (61/609), bootstrap theo task trên **hiệu số đếm** | **AP** trên toàn bộ thứ hạng, out-of-fold theo task |
| Kết quả | `+12`, CI `[−1, 24]` → trượt | AP 0,326 vs nền 0,126, CI `[+0,08, +0,30]` → pass |

Cách đọc thống nhất: **thứ hạng tốt, nhưng ở 12 model và ngân sách 10% thì phép đếm quá nhiễu
để phân biệt.** AP dùng toàn bộ thông tin của thứ hạng nên có power cao hơn nhiều; phép đếm ở
một điểm `k` vứt bỏ phần lớn thông tin đó. #2 chính là thí nghiệm trả lời "vậy điểm nào trên
đường ngân sách mới là điểm vận hành đúng" — và nó cũng là chỗ để nói rõ 10% chỉ là một lựa
chọn tuỳ ý.

## 6. Cập nhật claim (đề xuất; `research_ops/` chưa sửa theo yêu cầu tạm hoãn bookkeeping)

- **C11** (phân bổ audit theo bất đồng) có thêm **dạng thứ hai độc lập**:
  *trên ô `B=1`, `d` xếp hạng pass giả tốt hơn hẳn (a) danh tính model, (b) metadata task,
  (c) reputation mức agent, (d) prior; out-of-fold theo task, CI loại 0, và transfer được sang
  pool model khác.* AP 0,326 (HE+, confirmation) · 0,393 (MBPP+, dev) · 0,339 (transfer).
- **Được nói:** `d` là **prior xếp hạng rẻ, cold-start, transferable** cho việc chọn ô audit;
  reputation mức agent **không** làm được việc này (ablation sạch, hai dataset).
- **Không được nói:** `d` là ý tưởng mới (5 bài 10/2026 đã chiếm chỗ — xem diff
  `paper_claims.md`); `d` là bộ phân bổ triển khai được khi pool nhỏ; ECRT/ECRT-v2 tốt hơn;
  mô hình học (`F3`) là đóng góp (nó không thêm gì trên confirmation).

## 7. Giới hạn (giữ nguyên §7 của protocol, thêm)

- 94 FP / 748 ô / 164 cluster trên confirmation; AUC chỉ 0,62–0,64 — đây là **prior xếp hạng**,
  không phải bộ phân loại. Đừng trình bày như "dự đoán đúng/sai".
- Output greedy 2023; `B/F` do evaluator chính thức, không phải nhãn người; `B=1,F=0` có thể do
  độ phủ mutation hẹp.
- HumanEval+ đã dùng cho hai câu hỏi trước (ECRT-v2, audit 28/11); đây là confirmation cho **câu
  hỏi đặc trưng**, không phải dữ liệu hoàn toàn mới.
- `F1`/`F3` mang danh tính model nên **không** transfer được; chỉ `Fd`/`Ft`/`d` là pool-agnostic.
- Brier của `d` không có nghĩa (không phải xác suất); đừng đưa vào bảng so sánh xác suất.

## 8. Việc tiếp theo

1. **#2 — đường ngân sách audit** (không tốn compute, ~2–3 ngày): `k ∈ {0, 1, 2, 5, 10, 20, 30%}`
   trên cùng hai dataset, scorer `d` vs `AgentRep` vs `Random` vs `ActionValue`; báo số FP bắt
   được + CI theo task, **FP biên/nhãn**, và **số nhãn cần để baseline đạt mức bắt của `d` tại
   10%**. Đây là con số trả lời "tiêu bao nhiêu nhãn vàng là đủ" — câu hỏi vận hành của cả
   luận văn. Sẽ dùng lại đúng `d` và `avg_precision`/`caught` của v3, không viết lại.
2. **#1 — pool size** (sau #2): giả thuyết đã đổi so với dự đoán ban đầu — vấn đề **không** phải
   tỉ lệ `d = 0` (94,7% vs 90,3%, gần nhau) mà là **số FP và độ phân giải của `d` khi pool lớn**.
   Kiểm định bằng cách mở rộng pool HumanEval+ lên toàn bộ model đã công bố.
3. **Không** chạy lại thí nghiệm này. Không thêm đặc trưng nào sau khi đã thấy số.
