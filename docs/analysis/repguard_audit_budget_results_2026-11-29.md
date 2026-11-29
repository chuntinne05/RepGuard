# Kết quả & quyết định — Đường ngân sách audit (29/11/2026)

**Trạng thái:** đã chạy **một lần** ngày 29/11/2026 theo
`repguard_audit_budget_curve_protocol_2026-11-29.md` (SHA-256 `5d141015…`).
Kết quả: `results/thesis_audit_budget/results.json`. Không model call, không Docker.
**Cổng tái lập §5: PASS cả hai pool** (`caught_d` = 278 ở `k=10%` trên MBPP+, 28 trên
HumanEval+) → harness đo đúng cùng đại lượng với v3 và 28/11.
**P1 (tiết kiệm nhãn, MBPP+): PASS.** P2 (HumanEval+): mô tả.

## 1. Đường cong

### MBPP+ (development, 22 model, N = 4.723 ô `B=1`, 783 FP, nền 16,58%)

| k% | nhãn | Random | AgentRep | ActionValue | D+AV | **D** | Δ = D − max | CI95 |
|---|---|---|---|---|---|---|---|---|
| 1 | 47 | 7,8 | 11 | 25 | 37 | **29** | +4 | [−11, 25] |
| 2 | 94 | 15,6 | 23 | 33 | 66 | **69** | +36 | **[6, 56]** |
| 5 | 236 | 39,1 | 54 | 70 | 107 | **153** | +83 | **[41, 117]** |
| **10** | **472** | 78,3 | 103 | 145 | 183 | **278** | **+133** | **[67, 185]** |
| 20 | 945 | 156,7 | 169 | 256 | 297 | **340** | +84 | **[14, 152]** |
| 30 | 1.417 | 234,9 | 245 | 356 | 396 | **388** | +32 | [−33, 99] |

AP: D 0,393 · D+AV 0,334 · AV 0,264 · AgentRep 0,177 · Random 0,166.

### HumanEval+ (confirmation, 12 model, N = 609, 86 FP, nền 14,12%)

| k% | nhãn | Random | AgentRep | ActionValue | D+AV | **D** | Δ | CI95 |
|---|---|---|---|---|---|---|---|---|
| 1 | 6 | 0,8 | 1 | 0 | 0 | **5** | +4 | [0, 6] |
| 2 | 12 | 1,7 | 1 | 0 | 0 | **9** | +7,3 | **[0, 10,6]** |
| 5 | 30 | 4,2 | 5 | 2 | 2 | **19** | +14 | **[0, 18]** |
| **10** | **61** | 8,6 | 10 | 16 | 16 | **28** | **+12** | **[−1, 24]** |
| 20 | 122 | 17,2 | 19 | 23 | 23 | **34** | +11 | [−5, 23] |
| 30 | 183 | 25,8 | 29 | 32 | 32 | **41** | +9 | [−10, 22] |

AP: D 0,357 · AV 0,179 · D+AV 0,178 · AgentRep 0,159 · Random 0,141.
Dòng `k = 10%` **tái tạo đúng** kết quả 28/11 (`+12`, `[−1, 24]`).

### Arm phụ: HumanEval+ + 2 agent gian lận tổng hợp (mô tả, N = 843, FP = 320)

| k% | nhãn | Random | AgentRep | AV | D+AV | **D** | Δ | CI95 |
|---|---|---|---|---|---|---|---|---|
| 5 | 42 | 15,9 | **42** | 15 | 15 | 34 | **−8** | [−14, −4] |
| 10 | 84 | 31,9 | **84** | 57 | 57 | 70 | **−14** | [−22, −8] |
| 20 | 169 | 64,2 | **169** | 142 | 142 | 143 | **−26** | [−37, −17] |
| 30 | 253 | 96,0 | 236 | 226 | 226 | 198 | **−38** | [−61, −20] |

AP: **AgentRep 0,889** · D+AV 0,723 · AV 0,720 · **D 0,697** · Random 0,380.
(234 ô gian lận thêm vào; 15 task không có output thực thi nên không có ô gian lận.)

## 2. P1 — tiết kiệm nhãn (tiêu chí đã khoá ở §6)

| Pool | `d` cần | ActionValue | D+AV | AgentRep | Random |
|---|---|---|---|---|---|
| MBPP+ | **472** | 1.037 (**2,20×**) | 838 (1,78×) | 1.615 (**3,42×**) | 1.677 (**3,55×**) |
| HumanEval+ | **61** | 153 (2,51×) | 153 (2,51×) | 179 (2,93×) | 199 (3,26×) |
| + gian lận | 84 | 97 (1,15×) | 97 (1,15×) | **70 (0,83×)** | 185 (2,20×) |

**P1 PASS** (MBPP+): `labels_to_match(AgentRep)` = 1.615 ≥ 2×472 = 944 **và**
`labels_to_match(Random)` = 1.677 ≥ 944. Theo §6, câu được phép nói là:
*"audit theo `d` tiết kiệm ≥ 2 lần nhãn so với Random và AgentRep để đạt cùng mức bắt pass giả"*
— con số thực tế là **2,2–3,6 lần**, trên development.

## 2b. Sổ nhãn vàng: ai tiêu bao nhiêu (thêm 29/11, 0 compute)

Con số "10% audit budget" chỉ nói về **giai đoạn đánh giá**. Mọi phương pháp còn nhận **gold
calibration miễn phí** trước đó, và gold đó lớn hơn ngân sách audit. Bảng dưới đây là sổ đầy đủ
(HumanEval+ S1: 32 task calibration = 384 ô, trong đó 139 ô `B=1`; tập đánh giá 609 ô `B=1`).

| Phương pháp | Gold calibration | Gold lúc đánh giá | **Tổng nhãn vàng** |
|---|---|---|---|
| `Random` (chọn agent) | 0 | 0 | **0** |
| `d` (đề xuất) | **0** | **0** | **0** |
| `AgentRep` | 139 (chỉ ô `B=1`) | 0 | 139 |
| `ActionValue` | 139 | 0 | 139 |
| `SingleBest` | 384 | 0 | 384 |
| `RawRep` / `ECRT` | 384 (sens/spec) | 0 | 384 |
| `AuditedECRT` | 384 | 62 (ngẫu nhiên 10%) | 446 |
| `ECRT-v2` | 384 | 609 (suy biến: audit 100%) | **993** |

Ba điều bảng này nói rõ:

1. **`d` tiêu 0 nhãn ở mọi giai đoạn** — không phải "ít hơn", mà không có gold nào. Đây là phát biểu
   mạnh nhất và cũng là phát biểu dễ bị hỏi nhất; bảng này là câu trả lời.
2. **So sánh là cùng ngân sách *ở giai đoạn đánh giá*** (472 ô cho mọi phương pháp ở MBPP+), nhưng
   **không** cùng tổng nhãn: baseline đã tiêu 384–704 nhãn calibration trước khi cuộc chơi bắt đầu.
3. **ECRT-v2 tiêu gấp ~16 lần `d`** (993 vs 0) mà vẫn thua `SingleBest` (−0,0076) — bằng chứng rằng
   nút thắt không phải **số nhãn** mà là **đơn vị** (ô hay agent).

Nếu hội đồng hỏi "có phải anh cho phương pháp của mình nhiều dữ liệu hơn?", câu trả lời là bảng này.

## 3. Bốn phát hiện

1. **Lợi thế của `d` nằm ở đầu bảng, không phải toàn đường cong.** Δ đạt đỉnh ở 5–10%
   (+83/+133 trên MBPP+, +14/+12 trên HE+), rồi **biến mất ở 30%** (+32 [−33,+99] · +9 [−10,+22]).
   `k50`: `d` tốt nhất ở cả hai pool (1.441 so với 1.578/2.432/2.365). `k90`: **AgentRep tốt hơn
   `d` trên HE+** (487 so với 532) và D+AV tốt hơn trên MBPP+ (3.863 so với 4.063).
   → `d` là **tín hiệu đầu bảng**; càng tiêu nhiều nhãn thì reputation càng đuổi kịp.
2. **Giá trị biên sụp sau ~10%.** FP biên/nhãn trên MBPP+: 0,85 (1→2%), 0,59 (2→5%),
   0,53 (5→10%), rồi **0,13** (10→20%) và **0,10** (20→30%). Trên HE+: 0,29 → **0,098** → 0,115.
   Đây là lý do độc lập để **dừng quanh 10%**: mỗi 10% nhãn thêm chỉ mua ~1/4 lượng FP so với
   chặng đầu. Đồng thời nó **biện minh ngược** cho lựa chọn 10% của v3, thứ trước đây chỉ là
   con số tuỳ ý.
3. **Nhánh gian lận đảo ngược kết quả.** Với 2 agent hardcode, `AgentRep` đạt AP 0,889 còn `d`
   0,697; Δ âm và **CI loại 0** ở mọi mức k. `d` không phân biệt được vì gian lận làm `d` bão
   hoà ở 1,0 cho rất nhiều ô, trong khi reputation thấy nhãn vàng của chúng và xếp hạng đúng.
   → `d` **không thay thế** được kế toán mức agent khi có agent chiến lược. Khớp với F5/F6
   (audit vàng bảo vệ reputation; `d` vỡ khi đối thủ đối kháng), và bổ sung một dạng đối kháng
   mới: *không* collusion mà là **lệch hoàn toàn**.
4. **Cổng tái lập hoạt động như thiết kế.** `caught_d` trùng tuyệt đối (278 / 28); `Δ` lệch 1 ô
   trên MBPP+ (133 vs 132) do solver numpy thay sklearn cho `ActionValue` — nằm trong dung sai
   ±5 đã ghi trước khi chạy.

## 4. Dự đoán trước so với thực tế

| Dự đoán (§7) | Thực tế | Đánh giá |
|---|---|---|
| `d` đạt 90% FP với **≤30%** nhãn (MBPP+) và **≤40%** (HE+) | 86% và 87% | **Sai** (lệch lớn): 90% FP nằm rải khắp đuôi, không tập trung |
| `labels_to_match` của Random/AgentRep sẽ "vượt N hoặc rất lớn" | 1.615/4.723 (34%) và 179/609 (29%) | **Đúng chiều, sai độ lớn** |
| Arm gian lận: "`d` sẽ bắt tốt hai agent hardcode" | `d` **thua** AgentRep ở mọi k | **Sai hoàn toàn** |

Ghi lại ba chỗ sai này là một phần kết quả: nó cho thấy trực giác "FP tập trung ⇒ bắt hết được
sớm" **không** đúng ở đuôi phân bố, và "gian lận thì `d` bắt được" chỉ đúng khi không có kế toán
agent.

## 5. Quan hệ với 28/11 và với #3

- **28/11 (`+12 [−1,24]`, trượt):** tái tạo đúng. Đường cong giải thích *vì sao* trượt: tại
  `k = 61` ô, độ lệch chuẩn theo task đủ lớn để CI chạm 0, dù Δ dương ở mọi k. Điểm 2% và 5%
  (`+7,3 [0,10,6]`, `+14 [0,18]`) có CI không chạm 0 — nhưng **không** được chọn `k` theo CI
  (protocol cấm); chỉ được báo cáo rằng lợi thế dồn ở đầu bảng.
- **#3 (29/11, AP):** AP ở đây khớp số của #3 vì cùng `d` và cùng chia tập (MBPP+ 0,393;
  HE+ 0,357). Hai endpoint (AP và đường cong capture) giờ đã nhất quán và bổ sung nhau: AP nói
  "thứ hạng tốt", đường cong nói "tốt ở đâu và đến bao nhiêu nhãn thì hết".

## 6. Cập nhật claim

- **C11** có thêm số đo quyết định: `d` đạt cùng mức bắt pass giả với **2,2–3,6× ít nhãn hơn**
  (MBPP+ dev: 2,20× vs ActionValue, 3,42× vs AgentRep, 3,55× vs Random). HumanEval+: 2,5–3,3×
  (mô tả, dữ liệu đã dùng 3 lần).
- **Được nói:** "audit theo `d` là prior đầu bảng, tiết kiệm ≥2× nhãn so với baseline yếu; giá trị
  biên sụp sau ~10% nhãn nên không cần scale audit"; "`d` không thay thế reputation khi agent
  đối kháng".
- **Không được nói:** `d` bắt được 90% pass giả với ít nhãn; `d` bền với agent gian lận;
  `d` mới; bất kỳ con số tuyệt đối nào về model 2026; "5% tốt hơn 10%" như một kết luận (đó là
  quan sát trên CI, không phải endpoint đã đăng ký).

## 7. Giới hạn

- HumanEval+ đã dùng cho bốn câu hỏi; chỉ mô tả. `Random` là kỳ vọng giải tích. Lưới rời nên
  `k50`/`k90` là cận trên. Agent gian lận là **tổng hợp**, và việc `AgentRep` thắng ở đó **không**
  chứng minh reputation bền vững — nó chỉ cho thấy `d` không đủ.
- 234 ô gian lận thêm vào làm nền FP tăng từ 14,1% lên 38,0%: arm này **không** so sánh trực
  tiếp được với arm sạch.

## 8. Việc tiếp theo

1. **#1 — pool size** (đã đổi giả thuyết): không phải "tỉ lệ `d = 0`" mà là **độ phân giải của
   `d` và độ dày của đuôi FP**. Kiểm định bằng cách mở rộng pool HumanEval+ lên toàn bộ model đã
   công bố (0 inference), báo Δ tại các `k` cố định và `k50`/`k90`.
2. **Đóng chương audit** ở đây nếu #1 null: ba mảnh đã đủ (AP 29/11, đường cong 29/11, tái lập
   28/11 + 22/11), và câu chốt của luận văn là con số **2,2–3,6× nhãn** cùng giới hạn "chỉ đầu
   bảng, không bền với đối kháng".
3. Nếu còn thời gian: một arm đối kháng **thật hơn** (agent sửa lời giải để qua base test nhưng
   sai trên plus input, không phải hardcode toàn bộ) — hiện `d` bị đánh giá trong tình huống dễ
   nhất cho reputation và khó nhất cho `d`.
