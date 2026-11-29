# Kết quả & quyết định — Biên đối kháng của tín hiệu bất đồng (29/11/2026)

**Trạng thái:** đã chạy **một lần** theo `repguard_collusion_boundary_protocol_2026-11-29.md`
(SHA-256 `47623ec0…`). Kết quả: `results/thesis_collusion_boundary/results.json`.
Không model call, không Docker. 200 lần rút coalition mỗi `k`, hai chế độ đối thủ.

## 1. Kết quả chính: `d` **không sụp**, nó **thoái hoá dần** — và chỉ về mức ngẫu nhiên khi *toàn bộ* pool thông đồng

AP của `d` theo số agent thông đồng `k` (trung bình 200 lần rút; nền = tỉ lệ FP):

### MBPP+ (22 model, 4.723 ô, 783 FP, nền 0,166; AP ban đầu 0,393)

| k (k/n) | 1 (5%) | 4 (18%) | 6 (27%) | 10 (45%) | 15 (68%) | 20 (91%) | 22 (100%) |
|---|---|---|---|---|---|---|---|
| AP (`random_fp`) | 0,372 | 0,292 | 0,245 | **0,190** | 0,174 | 0,168 | 0,166 |
| AP (`min_d_fp`) | 0,372 | 0,302 | 0,257 | **0,196** | 0,175 | 0,168 | 0,166 |

### HumanEval+ (12 model, 609 ô, 86 FP, nền 0,141; AP ban đầu 0,357)

| k (k/n) | 1 (8%) | 3 (25%) | 6 (50%) | 8 (67%) | 10 (83%) | 11 (92%) | 12 (100%) |
|---|---|---|---|---|---|---|---|
| AP (`random_fp`) | 0,337 | 0,297 | 0,210 | 0,187 | **0,166** | 0,153 | 0,138 |
| AP (`min_d_fp`) | 0,328 | 0,280 | 0,211 | 0,187 | 0,167 | 0,155 | 0,138 |

**`k*` (ngưỡng "AP ≤ nền") = n trong cả bốn tổ hợp.** Đây là một ngưỡng **suy biến**: khi mọi agent
đồng ý trên mọi task thì mọi `d = 0`, thứ hạng do tie-break hash quyết định → AP đúng bằng nền, theo
định nghĩa. Vì vậy ngưỡng hữu ích phải là ngưỡng **suy giảm**, không phải ngưỡng "chết":

| Ngưỡng | MBPP+ (`random_fp` / `min_d_fp`) | HumanEval+ |
|---|---|---|
| AP ≤ 1,5 × nền | k = 6 (27%) / 7 (32%) | k = 6 (50%) |
| AP ≤ 1,25 × nền | k = 9 (41%) / 10 (45%) | k = 10 (83%) |
| **AP ≤ 1,15 × nền** | **k = 10 (45%) / 11 (50%)** | **k = 11 (92%)** |
| AP ≤ 1,05 × nền | k = 15 (68%) / 17 (77%) | k = 12 (100%) |

## 2. Ba phát hiện

1. **Không có "kẻ địch thông minh" nào đáng kể.** `min_d_fp` (chọn output sai *giống số đông nhất*)
   chỉ hơn `random_fp` khoảng 0,003–0,007 AP ở mọi `k` — tức ~2–4%. Kẻ địch tinh vi **không** mua
   được gì đáng kể, vì cái làm hại `d` không phải "chọn output khéo" mà là **chiếm plurality**.
2. **Thứ hạng giữa các agent trung thực vẫn sống.** AP tính riêng trên ô của agent **không** thông
   đồng, ở mức 91% (MBPP+) và 83% (HE+) thông đồng: **0,204–0,211** (nền 0,166) và **0,284–0,294**
   (nền 0,141) — tức vẫn **1,2–2,1 lần** nền. Khi coalition chiếm plurality, `d` mất khả năng phân
   biệt *toàn cục*, nhưng vẫn phân biệt được **ai lệch trong nhóm còn lại**.
3. **Pool lớn hơn lại *dễ* bị chi phối hơn tính theo tỉ lệ.** MBPP+ (22 model) chạm 1,15 × nền ở
   **45–50%** pool; HumanEval+ (12 model) cần **92%**. Lý do: với 22 model, output của các agent
   trung thực **đa dạng hơn**, nên một khối phối hợp nhỏ hơn đã đủ thành plurality. Bài học: thứ
   quyết định là **độ đa dạng của output trung thực**, không phải số agent.

## 3. Cơ chế (giải thích được toàn bộ đường cong)

Coalition copy một output **sai** → các thành viên đồng ý với nhau → `d = 0` cho họ khi họ là
plurality. Hệ quả:

- Các ô sai (của coalition) **rơi vào khối `d = 0`**, cùng với phần lớn ô đúng.
- Các agent trung thực trở thành "kẻ lệch" → `d > 0` → **ô đúng bị đẩy lên đầu bảng**.

Nên AP giảm vì **đầu bảng bị lấp bằng âm**, chứ không vì dương bị mất dấu. Và nó không bao giờ
xuống dưới nền chừng nào còn ô `d > 0` là âm thuần — tức chừng nào còn ít nhất một agent không
thông đồng. Đây là lý do đường cong **trơn và không có gãy khúc**, khác dự đoán của tôi.

## 4. Dự đoán trước so với thực tế

| Dự đoán (§5) | Thực tế | |
|---|---|---|
| `min_d_fp` sụp sớm hơn `random_fp` rõ rệt | Chênh 2–4% | **Sai** |
| Sụp **quanh lúc coalition chiếm plurality**, có **gãy khúc** | Trơn, không gãy; plurality tăng đều 41 → 128 task | **Sai** |
| HumanEval+ (12 model) sụp ở `k/n` **thấp hơn** MBPP+ | Ngược lại: HE+ cần 92%, MBPP+ chỉ 45–50% | **Sai** — vì đa dạng output, không phải số agent |
| AP trên ô của agent trung thực **không** sụp về nền | Đúng: 1,2–2,1 × nền ở 83–91% thông đồng | **Đúng** |

Ba trong bốn sai, và cả ba đều sai theo cùng một hướng: **tôi đánh giá thấp sức bền của tín hiệu**,
và đánh giá sai biến quyết định (đa dạng, không phải kích thước pool).

## 5. Đọc gì cho luận văn

- Câu được nói: *"`d` chịu được thiểu số thông đồng: ở 18% pool, AP vẫn 0,29–0,30 so với nền 0,166;
  nó chỉ mất tác dụng khi khối phối hợp đủ lớn để **định nghĩa plurality** (45–50% ở pool 22 model),
  và ngay cả khi đó, thứ hạng **trong nhóm trung thực** vẫn còn 1,2–2,1 lần nền."*
- Câu **không** được nói: "`d` bền với mọi kiểu tấn công". Nó **không** chống được một plurality
  sai — và đó chính là lý do #4 cho thấy `AgentRep` thắng `d` khi có 2 agent gian lận hardcode.
- Hệ quả vận hành: nếu nghi ngờ có phối hợp, **đừng dựa vào `d` một mình**; giới hạn pool, hoặc
  dùng prior từ reputation. Đây là chỗ hai tín hiệu **bổ sung**, không thay thế.

## 6. Giới hạn

- Coalition **copy output có thật** — không phải model thật sinh ra output đó; `F` được thừa hưởng từ
  ô nguồn. Đây là phân tích độ nhạy trên phân bố output, không phải claim về hành vi model.
- Chỉ 28/117 task (HE+) và 128/327 task (MBPP+) có ít nhất một ô FP, nên coalition chỉ có thể "sai"
  trên các task đó; các task còn lại nó giữ nguyên output (và có thể vẫn đúng).
- `min_d_fp` chỉ là heuristic khó nhất trong hai; một kẻ địch tối ưu hơn (đúng ở input dễ, sai ở
  input khó) chưa được mô phỏng.
- Ngưỡng "AP ≤ 1,15 × nền" là **quy ước của người viết**, không phải cổng đã đăng ký trước. Cổng đã
  đăng ký (P1: `k*/n ≤ 0,4`) **không đạt** — và §1 đã ghi rõ vì sao ngưỡng đó suy biến.
- HumanEval+ đã dùng cho bảy câu hỏi; đây là confirmation cho câu hỏi này.
