# Protocol khoá — Chi phí audit mức input: 30 lần chạy có thể rút còn bao nhiêu (30/11/2026)

**Trạng thái:** viết và hash **TRƯỚC** khi chạy canonical hoặc tính bất kỳ tỉ lệ bắt nào.
Chạy **một lần**. Không gọi model; có **một** lượt Docker để chạy lời giải chuẩn (canonical) trên
đúng 30 input đột biến đã dùng cho `exec_cache` — không sinh dữ liệu mới, không mutation mới.

## 1. Câu hỏi

Một lần audit hiện tốn **30 lần thực thi** (toàn bộ 30 input đột biến của một ô). Nếu chỉ chạy **k**
input thì:

- **Q1:** mất bao nhiêu phần phát hiện? (đường `catch(k)` cho `k = 1…30`)
- **Q2:** có quy tắc chọn input **miễn phí** (chỉ dùng output đã có của các model, không cần nhãn vàng)
  tốt hơn chọn ngẫu nhiên không?
- **Q3:** ở mức `k` nào thì bắt được ≥95% số pass giả mà 30 input bắt được? Tức **hệ số tiết kiệm
  chi phí** thật là bao nhiêu (30/k), và nó nhân với ngân sách audit thành bao nhiêu ô.
- **Q4 (kiểm tra dữ liệu):** có input nào mà **chính lời giải chuẩn cũng fail** không? Nếu có, đó là
  khuyết tật của mutation/bộ test, không phải lỗi của model.

## 2. Dữ liệu

| Pool | Ô `B=1` | Task | Nguồn output | Vai trò |
|---|---|---|---|---|
| MBPP+ v0.2.0 | 4.723 | 327 | `results/thesis_evalplus_disagreement_v3/exec_cache/` + `mutated_inputs.pkl` | development |
| HumanEval+ v0.1.10 | 609 | 117 | `results/thesis_ecrt_v2/confirm_humaneval/exec_cache/` + `mutated_inputs.pkl` | confirmation |

**Pha `canonical` (Docker, một lần):** chạy `canonical_solution` của từng task trên **đúng** 30 input
trong `mutated_inputs.pkl`, bằng `disagree_runner.py` chế độ `exec` trong ảnh `repguard-evalplus:v2`
(`--network none`, cùng giới hạn như các lần trước). Ghi **một lần** vào
`results/thesis_input_audit/canonical_outs.json` (write_once). Task crash → loại khỏi mọi phép tính
và ghi vào `excluded`; **không** bịa output.

## 3. Định nghĩa

- Chuẩn hoá output: dùng đúng `norm` của `thesis_pilot.false_pass_cases` (mirror
  `disagree_runner.py`: `repr(round(x, 6))`, dict/list/set được chuẩn hoá).
- **Input dùng được** tại task `t`, vị trí `j`: output canonical tại `(t, j)` là bình thường
  (không `null`, không `TIMEOUT`, không `EXC:`).
- **Ô sai tại `j`**: output của ô khác output canonical tại `j` (cả hai đều bình thường; nếu ô là
  `EXC/TIMEOUT` còn canonical bình thường → tính là sai).
- **Pass giả (FP)** = ô `B=1, F=0` (đã có trong `eval.jsonl`). Theo định nghĩa `F`, mọi FP **phải**
  sai ở ≥1 input; nếu không, đó là bất nhất dữ liệu → đếm và loại, báo cáo.
- **Bắt được ô** với tập input `S`: ô đó sai ở ≥1 `j ∈ S`.

## 4. Quy tắc chọn input (đều miễn phí — chỉ dùng output của các ô `B=1`)

Với mỗi task, tính plurality **theo từng input** trên các ô `B=1` (dùng `Counter`, tie-break từ điển,
đúng quy ước v3), rồi:

| Quy tắc | Chọn gì |
|---|---|
| `random` | `k` input dùng được, thứ tự theo `sha256("input|<task>|<j>")` |
| `disagree_global` | `k` input có **tỉ lệ ô lệch plurality** cao nhất (cùng một tập cho mọi ô của task) |
| `disagree_percell` | với **từng ô**, `k` input mà **chính ô đó** lệch plurality (tie-break hash) |

`disagree_percell` là quy tắc mạnh nhất nhưng vẫn miễn phí: nó chỉ dùng output đã có của ô đang xét.

## 5. Endpoint

1. **E1:** phân bố số input mà một FP sai (min / 25% / median / 75% / max), mỗi pool.
2. **E2:** `catch(k)` cho `k ∈ {1, 2, 3, 6, 10, 15, 30}` × 3 quy tắc × 2 pool — tỉ lệ FP **bị bắt**.
   `k = 30` là mốc tham chiếu (phải ≈ 100% nếu dữ liệu nhất quán).
3. **E3 (primary, HumanEval+):** tại `k = 6`, `catch_percell − catch_random`, bootstrap theo **task**
   (2.000 lần, seed `20261130`), thành công khi CI95 loại 0.
4. **E4:** `k95` = `k` nhỏ nhất đạt ≥95% của `catch(30)` cho `disagree_percell`; hệ số tiết kiệm
   `30/k95`. Cũng báo cho `random` để thấy chênh.
5. **E5:** số `(task, input)` mà canonical **fail** (Q4), và số input bị loại vì canonical không bình
   thường.
6. **E6:** hiệu ứng lên ngân sách: với `k95`, một lần audit rẻ đi `30/k95` lần ⇒ cùng ngân sách kiểm
   được `30/k95` lần số ô. Báo hệ số, **không** cộng dồn với kết quả #2 (khác đơn vị đo).

## 6. Tiêu chí và cách đọc (viết trước)

- P1 (E3) là cổng duy nhất. Nếu đạt: **"chọn input theo bất đồng, miễn phí, bắt nhiều pass giả hơn
  chọn ngẫu nhiên ở cùng chi phí"** — và đây là bản sao mức-input của kết quả `d` mức-ô.
- Nếu `k95 ≤ 6` cho `disagree_percell`: kết luận **"audit có thể rẻ đi ≥5 lần mà gần như không mất
  phát hiện"**, và đó là con số nối trực tiếp với mô hình chi phí hai tầng.
- Nếu `k95 = 30` (không giảm được): kết luận ngược lại — **"phải chạy đủ bộ"**, và mọi tối ưu chi phí
  phải đến từ việc chọn **ô**, không từ chọn input. Cũng là kết quả, và nó bảo vệ mạch #2/#7.
- Không chọn `k` sau khi thấy số; `k95` là phép suy ra từ đường cong, không phải tham số.

## 7. Dự đoán trước

- **E1: median số input mà một FP sai là 1–3** (lỗi thường lộ ở một vài input biên). Nếu đúng, `random`
  ở `k = 6` chỉ bắt được ~20–30% FP.
- **`disagree_percell ≥ disagree_global ≥ random`** ở mọi `k`, và `disagree_percell` đạt `k95 ≤ 6`.
- **`disagree_global` chỉ hơn `random` vừa phải** (nó bị "pha loãng" bởi các ô đúng trong task).
- **E5 > 0**: một số input có thể làm canonical fail (mutation quá tay) — nếu đúng, phải loại và báo.

## 8. Giới hạn

- 30 input là tập mutation **của repo** (seed `20261122`), không phải `plus_input` gốc của EvalPlus
  (MBPP+ có 102): kết quả là về **bộ mutation này**, không phải về EvalPlus nói chung.
- Canonical fail ở một input ⇒ input đó bị loại, nên tỉ lệ bắt được tính trên tập input **hợp lệ**;
  nếu nhiều input bị loại, mẫu số nhỏ và phải báo.
- Chọn input theo "lệch plurality" có thể trùng với chính tín hiệu `d`; đây là **cùng một tín hiệu ở
  mức mịn hơn**, không phải tín hiệu mới. Không claim tính mới.
- HumanEval+ đã dùng cho tám câu hỏi; đây là confirmation cho câu hỏi này.
- Chi phí thực thi được quy ước = số lần chạy; không đo thời gian/tiền.

## 9. Cổng vận hành

- `python -m thesis_pilot.input_audit canonical` → chạy Docker **một lần**, ghi
  `canonical_outs.json` (write_once); nếu file đã tồn tại thì **từ chối**.
- `python -m thesis_pilot.input_audit score` → đọc canonical + `exec_cache`, kiểm SHA protocol, ghi
  `results.json` (write_once).
- `python -m thesis_pilot.input_audit --check` → chỉ in số task/canonical/input hợp lệ (không in tỉ lệ).
