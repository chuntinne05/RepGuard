# Kết quả & quyết định — Chính sách audit và chất lượng ước lượng uy tín (29/11/2026)

**Trạng thái:** đã chạy **một lần** ngày 29/11/2026 theo
`repguard_audit_reputation_quality_protocol_2026-11-29.md` (SHA-256 `f3d9cfcb…`).
Kết quả: `results/thesis_audit_reputation/results.json`. Không model call, không Docker.
**P1: FAIL** (trượt tiêu chí MAE; tiêu chí ρ thì đạt). **P1b: FAIL** (cả hai tiêu chí).

## 1. Cổng đã khoá

**P1 — HumanEval+, `GoldOnly`, ngân sách 10%.**

| | giá trị | ngưỡng | |
|---|---|---|---|
| ρ(ε=0) → ρ(ε=100) | 0,667 → **0,743** | ≥ 0,9 × 0,667 = 0,601 | ✅ đạt |
| MAE(ε=0) → MAE(ε=100) | 0,099 → **0,351** | ≤ 1,5 × 0,099 = 0,148 | ❌ **trượt (2,4×)** |

Δ MAE = +0,252, CI95 **[+0,110, +0,313]** (loại 0).
Δ ρ = +0,076, CI95 **[−0,434, +0,693]** (không phân biệt được với 0).

**P1b — cùng công thức ở ngân sách 20%:** ρ 0,672 → **0,501** (❌) và MAE 0,055 → **0,186** (❌).
Tức ở 20% nhãn, chính sách `d` **làm xấu cả hai** trên HumanEval+.

Theo §6, kết luận là **phải chia ngân sách**; mức ε nhỏ nhất đạt cả hai điều kiện ở 10% là **ε = 20%**
(ρ 0,622 ≥ 0,601 ✓; MAE 0,139 ≤ 0,148 ✓, Δ MAE CI [−0,004, +0,094] — tức **không khác ngẫu nhiên**).

## 2. Kết quả đầy đủ (GoldOnly; ρ / MAE)

### HumanEval+ (confirmation, 609 ô, 12 agent, `p_correct` = 0,9424)

| ε | 10%: ρ | 10%: MAE | 20%: ρ | 20%: MAE |
|---|---|---|---|---|
| 0 | 0,667 | 0,099 | 0,672 | 0,055 |
| 20 | 0,622 | 0,139 | 0,739 | 0,110 |
| 50 | 0,669 | 0,259 | 0,827 | 0,173 |
| 80 | 0,757 | 0,337 | 0,543 | 0,186 |
| 100 | **0,743** | **0,351** | **0,501** | **0,186** |

### MBPP+ (development, 4.723 ô, 22 agent, `p_correct` = 0,8693)

| ε | 10%: ρ | 10%: MAE |
|---|---|---|
| 0 | 0,614 | 0,077 |
| 20 | 0,792 | 0,129 |
| 50 | 0,660 | 0,235 |
| 80 | 0,793 | 0,355 |
| 100 | 0,757 | 0,423 |

## 3. Năm phát hiện

1. **Sai lệch là ở *mức*, không phải ở *thứ hạng*.** Audit theo `d` làm mọi agent "trông tệ hơn":
   MAE tăng đơn điệu theo ε (0,10 → 0,35 trên HE+; 0,08 → 0,42 trên MBPP+). Nhưng ρ **không giảm**,
   thậm chí tăng điểm (0,667 → 0,743). Ai đọc uy tín như **xác suất tuyệt đối** sẽ sai nặng; ai dùng
   để **xếp hạng** thì không sao.
2. **Vì sao ρ không giảm: thiên lệch *có thông tin*.** Thiên lệch mỗi agent rất không đều —
   HE+: từ **−0,127** (code-llama-13b) tới **+0,848** (starcoder); MBPP+: +0,153 (deepseek-33b) tới
   +0,610 (mistral-7b). Nhưng agent có nhiều lời giải "lạ" thì **thật sự** có nhiều pass giả hơn, nên
   phóng đại đúng chỗ → thứ hạng sắc nét hơn. Đây là lý do dự đoán "sẽ đảo thứ hạng" của tôi **sai**.
3. **Ở ngân sách 10%, audit theo `d` sửa được lựa chọn agent tốt nhất — việc audit ngẫu nhiên làm sai.**

   | | agent được chọn (ê thấp nhất) | đúng? |
   |---|---|---|
   | HE+, ε=0 | `code-llama-7b` | ❌ (đúng: `gpt-4-1106-preview`) |
   | HE+, ε=100 | `gpt-4-1106-preview` | ✅ |
   | MBPP+, ε=0 | `codegen-6b` | ❌ (đúng: `deepseek-coder-33b-instruct`) |
   | MBPP+, ε=100 | `deepseek-coder-33b-instruct` | ✅ |

   Nghĩa là: 61 nhãn chọn ngẫu nhiên **không đủ** để tìm ra agent giỏi nhất; 61 nhãn chọn theo `d` thì đủ.
4. **ECRT thật gần như không học được từ audit ở ngân sách nhỏ** (Q4 đã dự đoán, đúng trên HE+):
   với `ECRT-soft`, MAE gần như phẳng theo ε (0,082 → 0,050) và ρ 0,609 → 0,620. 60–92% khối lượng
   posterior đến từ các ô **chưa audit** với `p_fp` giả định, nên chính sách audit gần như không ảnh
   hưởng. Trên MBPP+ (21 nhãn/agent thay vì 5) thì ngược lại: ρ 0,665 → 0,913, tức gold bắt đầu có
   trọng lượng và prior co về 0,13 lại **giúp** xếp hạng — dự đoán "bất biến" của tôi **sai ở pool này**.
5. **Không có "một ε tốt cho mọi thứ".** Ở 10%: ε=100 tốt cho xếp hạng, tệ cho mức; ε=20 an toàn cả
   hai nhưng mất phần lớn sức phát hiện (từ #2). Ở 20%: ε=100 **xấu cả hai** trên HE+ (ρ 0,50). Kết
   luận đúng là **chọn ε theo mục đích sử dụng**, không có giá trị phổ quát.

## 4. Dự đoán trước so với thực tế

| Dự đoán (§7) | Thực tế | |
|---|---|---|
| `ρ(ε=100) < ρ(ε=0)` | ρ **cao hơn** ở cả hai pool | **Sai** |
| Thiên lệch không đều → **đảo thứ hạng** | Thiên lệch không đều (−0,13…+0,85) nhưng **không** đảo; còn làm rõ thứ hạng | **Sai** (đúng cơ chế, sai hậu quả) |
| `ε=80` khôi phục ρ | ρ chưa bao giờ mất; MAE mới là thứ xấu đi, và xấu **đơn điệu** theo ε | **Sai** |
| `ECRT-soft` gần như bất biến theo ε | Đúng trên HE+ (5 nhãn/agent), **sai** trên MBPP+ (21 nhãn/agent) | **Đúng một nửa** |
| Ở 20% cả hai arm tốt lên | ρ tốt lên trên MBPP+, nhưng HE+/ε=100 **xấu đi** (0,67 → 0,50) | **Đúng một nửa** |

Ghi lại 3,5/5 chỗ sai: nó cho thấy trực giác "chọn mẫu lệch ⇒ thứ hạng hỏng" là **không đúng** khi
thiên lệch tương quan với đại lượng cần đo. Đây là điểm lý thuyết đáng viết, không phải lỗi vận hành.

## 5. Khuyến nghị vận hành (theo đúng dữ liệu, không suy diễn thêm)

| Nếu uy tín được dùng để… | Nên dùng | Vì |
|---|---|---|
| **xếp hạng / chọn agent** | `d` thuần (ε=100), ngân sách ~10% | ρ tốt nhất trong nhóm, và chọn đúng agent tốt nhất; MAE phóng đại không ảnh hưởng thứ hạng |
| **báo cáo rủi ro tuyệt đối** ("agent này 30% khả năng sai") | **ε ≤ 20%** | MAE ≤ 1,5× ngẫu nhiên, tức không bịa ra rủi ro |
| **cả hai** | ε=20% + hiệu chỉnh IPW (chưa làm) | mẫu 20% ngẫu nhiên cho phép ước lượng lại tỉ lệ nền |

Điều **không** được nói: audit theo `d` "không ảnh hưởng" uy tín (nó làm lệch mức rất mạnh);
"ε=20 là tối ưu" (chỉ là điểm nhỏ nhất trên lưới đạt ngưỡng); "uy tín theo `d` tốt hơn ECRT" (không
đo cái đó ở đây).

## 6. Giới hạn

- 12 agent / 61 nhãn ở 10% ⇒ ~5 nhãn/agent: `GoldOnly` rất nhiễu, và ρ nhảy giữa các ε (0,50–0,83 ở
  20%) cho thấy **độ bất định cao**, không phải quy luật mượt. Đừng đọc từng ô lưới như một kết luận.
- HumanEval+ đã dùng cho năm câu hỏi; đây là confirmation cho câu hỏi này, không phải dữ liệu mới.
- P1b cho thấy kết luận **không** bền theo ngân sách ⇒ mọi khuyến nghị phải nêu rõ ngân sách.
- `F` là proxy qua 30 input đột biến; "thiên lệch" đo được ở đây là thiên lệch **so với chính evaluator**,
  không so với sự thật tuyệt đối.

## 7. Việc tiếp theo

1. **IPW cho ước lượng mức**: vì chính sách tất định theo `d` và ta biết phân bố `d`, có thể hiệu
   chỉnh `ê` về không lệch bằng trọng số nghịch xác suất (hoặc chỉ cần 20% ngẫu nhiên). Đây là cách
   duy nhất để có **cả** ρ tốt **và** MAE tốt. Chạy được trên dữ liệu đã có.
2. Không mở thêm phương pháp reputation; không mở workload mới.
3. Viết chương: ba mảnh (#2 phát hiện, #3 xếp hạng, #4 tác dụng phụ) + hai kết quả âm được tái lập
   (22/11, 28/11).
