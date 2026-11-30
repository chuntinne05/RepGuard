# Kết quả — Chi phí audit mức input: 30 lần chạy rút còn bao nhiêu (30/11/2026)

**Trạng thái:** chạy theo `repguard_input_audit_protocol_2026-11-30.md` (SHA-256 `70eed4c6…`).
Pha `canonical` chạy Docker một lần (378 + 164 task); pha `score` không chạy gì.
Kết quả: `results/thesis_input_audit/{canonical_outs,results}.json`.
**P1 (E3, HumanEval+): FAIL** — CI `[0,000, 0,273]` chạm 0.

## 0. Sự cố trong pha canonical (ghi lại, không giấu)

Lần chạy đầu, toàn bộ HumanEval+ ra `EXC:KeyError`: `canonical_solution` của HumanEval chỉ là **thân
hàm**, phải ghép `prompt + canonical_solution` (MBPP thì `canonical_solution` đã là hàm đầy đủ).
Đã sửa cách ghép, **xoá artifact bị lỗi và chạy lại**; MBPP+ cho output **giống hệt** trước khi sửa
(đã so sánh từng task), nên không có endpoint nào bị diễn giải từ artifact lỗi. Protocol không sửa
(vì hash được nhúng trong script); sai sót ghi ở đây.

## 1. Trần mới, và nó quan trọng hơn cả câu hỏi ban đầu

**Bộ 30 input đột biến của repo KHÔNG nhìn thấy hết pass giả** — vì `F` được định nghĩa bởi
`plus_input` của EvalPlus, còn 30 input là bộ mutation riêng của repo:

| | FP (`F=0`) | FP **thấy được** bởi 30 input | Tỉ lệ phủ |
|---|---|---|---|
| MBPP+ | 783 | **487** | **62,2%** |
| HumanEval+ | 86 | **62** | **72,1%** |

⇒ **38% (MBPP+) và 28% (HE+) pass giả không thể bị bắt bởi bất kỳ tập con nào của 30 input này.**
Đây là **trần thứ ba**, sau trần bất đồng (28–35%) và trần probe (62–72%), và nó **giải thích** trần
bất đồng: phần lớn FP "đồng thuận" cũng chính là phần bộ mutation không phủ tới.

## 2. Đường cong `catch(k)` (tỉ lệ FP thấy được bị bắt)

### HumanEval+ (62 FP, 14 task có FP)

| k | `random` | **`disagree_global`** | `disagree_percell` |
|---|---|---|---|
| 1 | 19,4% | **80,6%** | 37,1% |
| 2 | 53,2% | **83,9%** | 67,7% |
| 3 | 54,8% | **91,9%** | 67,7% |
| 6 | 67,7% | **100%** | 79,0% |
| 15 | 93,5% | 100% | 100% |
| 30 | 100% | 100% | 100% |

`k95`: **random 20** · **`disagree_global` 4** · `disagree_percell` 15.
⇒ chọn input theo bất đồng **mức task** đạt 95% phát hiện với **4 lần chạy thay vì 30** — audit rẻ đi
**7,5 lần**.

### MBPP+ (487 FP, 324 task)

`k95`: random **24** · `disagree_global` **17** · `disagree_percell` **23** ⇒ chỉ rẻ đi **1,4 lần**.
Kết quả **phụ thuộc pool** rất mạnh, giống mọi kết quả khác của ta.

## 3. Cổng đã khoá: FAIL

**E3 (primary, HumanEval+, k = 6, `percell − random`):** +0,113, CI95 **[0,000, 0,273]** → **không đạt**
(cận dưới = 0). Trên MBPP+ (dev): +0,111, CI [+0,057, +0,165] → đạt, nhưng dev không dùng để tuyên bố.

Nghĩa là: **quy tắc mạnh nhất mà tôi dự đoán (`percell`) không chứng minh được là hơn random** trên
confirmation. Cái thắng là `disagree_global` — một quy tắc **phụ**, và nó thắng rất đậm trên HE+.

## 4. Dự đoán trước so với thực tế

| Dự đoán (§7) | Thực tế | |
|---|---|---|
| median số input một FP sai là **1–3** | **4** (HE+) và **8** (MBPP+); 34 ô MBPP+ sai cả 30 | **Sai** |
| `percell ≥ global ≥ random` | `global` **>** `percell` ở mọi k trên HE+ | **Sai** — và đây là phát hiện |
| `percell` đạt `k95 ≤ 6` | 15 (HE+) / 23 (MBPP+) | **Sai** |
| canonical fail ở một số input (E5) | **194 / 11.210 cặp (1,7%)** không bình thường | **Đúng** |

## 5. Vì sao `global` > `percell` — và đây là điều đáng viết

`percell` chọn input mà **chính ô đó** lệch plurality. Nhưng nhiều FP sai ở những input mà **mọi ô
cùng sai** (chúng đồng ý với plurality) → `percell` không bao giờ chọn input đó.

`global` chọn input mà **cả task** bị tranh chấp → nó vô tình nhắm đúng những input "khó", nơi lỗi
tập trung, kể cả lỗi đồng thuận.

> **Ở mức input, tín hiệu tốt là mức TASK, không phải mức ô.** Điều này ngược với mức ô (#3), nơi
> `d` mức ô mới là tín hiệu. Hai câu không mâu thuẫn: chúng đo hai thứ khác nhau — "ô nào đáng kiểm"
> (mức ô) và "chạy input nào cho lô ô đó" (mức task).

## 6. Ý nghĩa cho luận văn

1. **Audit có thể rẻ đi 7,5 lần trên HumanEval+** (30 → 4 lần chạy/ô) mà vẫn bắt 95% FP *thấy được* —
   nhưng đây là endpoint **phụ**, và chỉ đúng ở pool 12 model. Không được viết thành kết luận chung.
2. **Không có "miễn phí trưa"**: trần probe 62–72% nghĩa là kể cả chạy đủ 30 input, vẫn không thấy
   28–38% pass giả. Ba trần xếp tầng: **bất đồng (28–35%) ⊂ probe (62–72%) ⊂ toàn bộ F**.
3. **Chất lượng canonical:** 1,7% cặp (task, input) mà chính lời giải chuẩn cũng lỗi/timeout → bộ
   mutation có vấn đề ở một số input; đã loại khỏi mẫu số và báo cáo.
4. **Nối với mô hình hai tầng:** `k95 = 4` là số đo đầu tiên cho `c_run` thực dụng — "một audit cần
   4 lần chạy, không phải 30". Đây là con số nên đưa vào bảng chi phí.

## 7. Giới hạn

- 30 input là **bộ mutation của repo** (seed `20261122`), không phải `plus_input` gốc; kết quả là về
  bộ này, và trần 62–72% là hệ quả trực tiếp.
- `k95` là điểm trên lưới rời; `catch(30) = 100%` theo định nghĩa mẫu số (đã loại ô không thấy được).
- HumanEval+ chỉ có **62 FP trên 14 task** → CI rất rộng; E3 fail một phần vì thế, không hẳn vì hiệu
  ứng nhỏ (điểm ước lượng +11,3 điểm %).
- `disagree_global` là endpoint **phụ**; kết quả của nó **không** thay thế cổng đã khoá. Muốn claim
  nó, phải có protocol riêng với nó làm primary.
- HumanEval+ đã dùng cho chín câu hỏi; nhãn `F` vẫn là evaluator, không phải người.
