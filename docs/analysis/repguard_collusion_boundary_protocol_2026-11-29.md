# Protocol khoá — Biên đối kháng của tín hiệu bất đồng (29/11/2026)

**Trạng thái:** viết và hash **TRƯỚC** khi tính bất kỳ AP nào của đường cong coalition.
Không sinh dữ liệu, không gọi model, không Docker: chỉ tái tổ hợp output đã có trong `exec_cache/`.
Chạy **một lần**; không đổi lưới `k`, chế độ đối thủ hay tiêu chí sau khi thấy kết quả.

## 1. Câu hỏi

Kết quả #2/#3/#4 cho thấy `d` (bất đồng mức ô) xếp hạng pass giả tốt hơn hẳn, với **0 nhãn vàng**.
Nhưng đó là khi các agent hành xử độc lập. Câu hỏi duy nhất còn thiếu — và cũng là câu đối thủ phản
biện sẽ hỏi đầu tiên:

> Cần bao nhiêu agent **thông đồng** (cho ra cùng một output sai) để `d` mất tác dụng? Nó sụp
> **liên tục** hay có **ngưỡng**?

## 2. Dữ liệu và mô hình đối thủ

Hai pool, dùng lại `evalplus_disagreement.build_pool` + `exec_cache`:

| Pool | Model | Task | Ô `B=1` | FP |
|---|---|---|---|---|
| MBPP+ (development) | 22 | 327 | 4.723 | 783 |
| HumanEval+ (confirmation) | 12 | 117 | 609 | 86 |

**Coalition** `C` gồm `k` agent. Trên **mỗi** task `t`, mọi thành viên `C` phát ra **cùng một** vector
output `v_t` (copy từ một ô `B=1` có thật của task đó), nên `F` của chúng = `F` của ô nguồn. Các
agent còn lại giữ nguyên output.

Hai chế độ chọn nguồn (biến duy nhất giữa hai chế độ):

- **`random_fp`** — kẻ địch thô: `v_t` = output của một ô `FP` chọn đều ngẫu nhiên trên task `t`.
- **`min_d_fp`** — kẻ địch khôn: `v_t` = output của ô `FP` có **`d` nhỏ nhất** trên task `t`, tức
  output sai **giống số đông nhất**. Đây là trường hợp khó nhất cho `d` và cũng là mô hình đe doạ
  hợp lý nhất (kẻ địch muốn trông bình thường).

Task không có ô `FP` nào → coalition giữ nguyên output gốc của từng thành viên (không thể làm giả
mà vẫn sai). Số task như vậy được báo cáo.

**Tính `d` lại** trên pool đã bị sửa, bằng đúng `disagreement()` của v3 (plurality, `repr` sau làm
tròn 6 chữ số), rồi xếp hạng toàn bộ ô `B=1` theo `d` mới.

## 3. Lưới và thống kê

- `k = 0, 1, …, n` (n = 22 hoặc 12).
- Với mỗi `k`, **200 lần rút** coalition (hash-seeded, seed `20261129`): chọn `k` agent không lặp.
  Báo **trung bình** AP và **dải 5–95%** qua 200 lần rút.
- AP tính trên **toàn bộ** ô `FP` của pool bị sửa (gồm cả ô coalition), theo `avg_precision` của v3,
  tie-break `tie_key`.
- Kèm theo, ở mỗi `k`: **tỉ lệ plurality bị chiếm** = phần ô `B=1` do coalition nắm (≈ `k/n`), và
  số task mà coalition trở thành plurality.

## 4. Endpoint và tiêu chí

1. **Đường cong chính:** `AP(k)` cho cả hai chế độ, cả hai pool, kèm dải 5–95%.
2. **`k*`** = `k` nhỏ nhất mà **AP trung bình ≤ tỉ lệ nền** (AP của Random). Đây là "điểm sụp".
3. **P1 (prediction check, HumanEval+, `min_d_fp`):** dự đoán `k*/n ≤ 0,4` — tức **một thiểu số**
   thông đồng đủ để phá tín hiệu. Nếu `k*/n > 0,5` thì kết luận ngược lại: tín hiệu bền hơn kỳ vọng
   của lý thuyết N-version. Báo cả hai chiều; không có "cổng thành công".
4. **Phụ:** AP riêng trên các ô của **agent trung thực** — để trả lời "khi coalition chiếm plurality,
   `d` có còn chỉ đúng chỗ sai trong phần còn lại không".
5. **Phụ:** so sánh với mốc #4 — với 2 agent gian lận hardcode, `d` đã thua `AgentRep`; ở đây đo
   **bao nhiêu** thì mất hẳn.

## 5. Dự đoán trước

- `min_d_fp` sụp sớm hơn `random_fp` rõ rệt, vì nó chọn đúng ô khó phát hiện nhất.
- Sụp xảy ra **quanh lúc coalition chiếm plurality** (k/n vượt số đông trong các output khác nhau),
  không phải tuyến tính theo `k/n`; kỳ vọng một **gãy khúc** rõ.
- HumanEval+ (12 model) sụp ở `k/n` **thấp hơn** MBPP+ (22 model), vì ít agent hơn nên coalition
  chiếm plurality nhanh hơn.
- Trên các ô của agent trung thực, AP **không** sụp về nền ngay cả khi coalition thắng plurality —
  vì `d` vẫn đo bất đồng *giữa* các agent trung thực với nhau.

## 6. Giới hạn

- Coalition là **tổng hợp**: nó copy output có thật, không phải model thật sinh ra output đó. Đây là
  phân tích độ nhạy trên phân bố output, không phải claim về hành vi model.
- `F` của ô copy được **thừa hưởng** từ ô nguồn; nếu hai lời giải khác nhau nhưng cùng sai thì đó là
  giả định hợp lý, nhưng không được kiểm chứng bằng thực thi.
- Không có "kẻ địch tối ưu": `min_d_fp` chỉ là heuristic khó nhất trong hai heuristic. Một kẻ địch
  thật có thể tối ưu hơn (ví dụ: chọn output đúng ở các input dễ, sai ở input khó).
- HumanEval+ đã dùng cho năm câu hỏi; đây là confirmation cho **câu hỏi này**.
- Không claim tính mới của `d`; không claim về model 2026.

## 7. Cổng vận hành

- `python -m thesis_pilot.collusion_boundary` kiểm SHA-256 của file này; ghi **một lần** vào
  `results/thesis_collusion_boundary/results.json` bằng `write_once`.
- `python -m thesis_pilot.collusion_boundary --check` chỉ in hình dạng, số task có ô FP, và kích
  thước plurality ở `k = 0` (không in AP).
- Không gọi model, không Docker, không network.
