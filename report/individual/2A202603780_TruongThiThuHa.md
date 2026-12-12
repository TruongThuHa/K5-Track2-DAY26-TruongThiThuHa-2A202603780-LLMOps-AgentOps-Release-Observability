# Báo cáo cá nhân · Day26 Release gate — TruongThiThuHa-2A202603780

> Mọi số liệu dưới đây lấy từ report JSON trong `submission/reports/`, `release/registry.json`, `release/audit_log.jsonl` và log trong `submission/evidence/` của repo này. Giờ ghi theo GMT+7.

## 1. Thông tin

- Họ tên: Trương Thị Thu Hà
- MSSV (trùng `student.yaml`): 2A202603780
- Email: 26ai.hattt@vinuni.edu.vn
- Link repository: https://github.com/TruongThuHa/K5-Track2-DAY26-TruongThiThuHa-2A202603780-LLMOps-AgentOps-Release-Observability
- Dataset version (in ra khi chạy `eval`): `ds-6e6fe712de` (20 ticket); dữ liệu cao điểm (B2): `ds-a67c387256`
- Hệ điều hành / Python: MacBook Air M2, macOS; các lệnh CLI chạy bằng Python 3.10.12 (Linux, môi trường làm việc của Claude trên máy) với thư viện theo `requirements.txt` (google-adk 2.11, langfuse 4.15)

## 2. CP1 — Trace agent ADK

- Trace Example 1 (span tool), Example 2 (tên/tag/metadata), Example 3 (span từng agent), Example 4 (score), mỗi trace ghi trace id + ảnh hoặc link:
  - Example 1 — trace `8400c00793e555f472d9a27f7e754d8f`, span tool `say_hello` (output `greeting: Hello Langfuse 👋`): ảnh `submission/evidence/cp1-ex1-tool-span.jpg`
  - Example 2 — trace `bb2ebf533b2c040f0ec81df9d3464254` tên `hello-agent-request`, tags `google-adk`, `cookbook`, metadata `example = named-trace`: ảnh `submission/evidence/cp1-ex2-named-trace.jpg`
  - Example 3 — trace `277a239bf659803443491336b534cda3` tên `research-pipeline` (tags `google-adk`, `multi-agent`, ~1k token), span riêng `researcher` và `writer` + token: ảnh `submission/evidence/cp1-ex3-pipeline.jpg`. Kết quả chạy: `researcher` trả 2 gạch đầu dòng về Langfuse, `writer` tóm tắt đúng 2 ý đó thành một câu (truyền qua session state key `research_result`).
  - Example 4 — trace `adk-request` id `e93a45db598cda00302eb60e8e58fe70`, score `user-feedback = 1` (NUMERIC, comment "The answer was helpful."): ảnh `submission/evidence/cp1-ex4-score.jpg`
- Vì sao Example 2 phải dùng `run_async()`: `propagate_attributes(...)` lưu tên trace, tags và metadata trong ngữ cảnh (OpenTelemetry context) của luồng đang chạy; mọi span sinh ra trong cùng ngữ cảnh sẽ tự mang các thuộc tính đó. `runner.run_async()` chạy agent ngay trong ngữ cảnh hiện tại nên span LLM/tool của Example 2 thừa hưởng tên `hello-agent-request`, tags và metadata (xem ảnh Example 2). `runner.run()` là bản đồng bộ: bên trong nó chạy agent ở một luồng khác, ngữ cảnh không đi theo sang luồng mới nên các span mất tên/tag/metadata.

## 3. CP2 — Release unit và baseline

- Digest của v1: `sha256:417e8368e80dc27a`
- Trường nào nằm trong digest, trường nào không, vì sao: digest chỉ băm 4 trường quyết định hành vi `model`, `params`, `prompt`, `tools` (sau khi chuẩn hoá thành JSON có `sort_keys=True` nên không phụ thuộc thứ tự key, kể cả key lồng trong `params`). Các trường mô tả `name`, `description`, `commit_message` không làm trợ lý trả lời khác đi nên không được làm đổi digest. Nhờ vậy digest định danh đúng "thứ đang chạy": đổi temperature 0.2 → 0.3 là ra digest khác (`sha256:f749318531a3be89`), còn sửa mô tả thì không.
- Metric baseline v1 (`submission/reports/eval-v1-417e8368.json`, có trace, version `v1-417e8368`):

| score | category | priority | escalate | json_valid | tool_error | p95 | cost/item |
|---|---|---|---|---|---|---|---|
| 68,3% | 85,0% | 65,0% | **55,0%** | 95,0% | 0,0% | 1 073,6 ms | $0.000064 |

- Field yếu nhất và 2 trace minh họa: field yếu nhất là **`escalate`** (55%: 9/20 ticket sai). Prompt v1 chỉ ghi "escalate là true hoặc false", không có luật khi nào cần chuyển cấp nên model đoán cả hai chiều:
  - Trace `e337d9c9e8354dd6e7abb33a345eaf69` — ticket **T030** (màn hình vỡ, đơn 11.500.000 đồng): gold `P1, escalate=true`, output `P1, escalate=false` → bỏ sót ca cần chuyển cấp.
  - Trace `57d70ceff3ae96e11f01e77ae8a00ade` — ticket **T004** (máy lọc không khí bị nứt, 1.200.000 đồng): gold `P2, escalate=false`, output `P2, escalate=true` → chuyển cấp thừa.
  - Ảnh Langfuse lọc Version = `v1-417e8368`: `submission/evidence/cp2-langfuse-filter-v1.jpg`; ảnh 2 trace: `cp2-trace-T030.jpg`, `cp2-trace-T004.jpg`.
- Điều gì xảy ra khi sửa `v1.yaml` sau khi đã đăng ký, và vì sao như vậy là đúng: sửa temperature 0.2 → 0.3 rồi chạy `eval --label production` thì CLI dừng: "File release/bundles/v1.yaml đã bị sửa sau khi đăng ký: digest sha256:f749318531a3be89 khác sha256:417e8368e80dc27a trong registry. Version là bất biến…" (`submission/evidence/cp2-sua-v1-bi-chan.log`); sau đó tôi hoàn tác bằng `git checkout`. Đúng vì version phải bất biến: rollback về v1 phải khôi phục chính xác thứ đã chạy; nếu ai cũng sửa được v1 tại chỗ thì lặp lại đúng sự cố 23h của LogiX-VN (không biết production đang chạy gì). Muốn đổi thì tạo bundle mới (v2).

## 4. CP3 — Eval gate

- Lần INCONCLUSIVE: lệnh, kết quả, lý do: `eval --bundle release/bundles/v1.yaml --limit 10 --out submission/reports/eval-v1-limit10.json` rồi `gate --baseline eval-v1-417e8368.json --candidate eval-v1-limit10.json` → **INCONCLUSIVE**, lý do "candidate chỉ có n=10 < min_samples=15" (`submission/evidence/cp3-gate-inconclusive.log`, exit code 2). Đáng chú ý: score của 10 ticket là 70,0% — cao hơn baseline 68,3% — nhưng gate vẫn không cho qua.
- Lần thử với bundle `scratch/`: lệnh, kết quả, check nào hỏng/đạt: `scratch/v1-temp.yaml` = v1 chỉ đổi temperature 0.2 → 0.9 (digest `sha256:a20cae0b039ee835`), report `eval-v1-temp-a20cae0b.json`: score 55,0% (category 75%, priority 50%, escalate 40%). Gate → **FAIL** (`submission/evidence/cp3-gate-temperature.log`): `score_drop = 0.1333 > 0.02` hỏng; `json_valid_rate 0.95 ≥ 0.95`, `tool_error_rate 0 ≤ 0.05`, `p95_latency_ratio 1.0056 ≤ 1.3`, `cost_ratio 1.0 ≤ 2.0` đều đạt. Temperature cao làm model "sáng tạo" hơn nên phân loại lệch nhiều hơn, nhưng chưa đủ cao để làm hỏng JSON.
- INCONCLUSIVE khác FAIL thế nào, vì sao không được coi là PASS: FAIL = đã đủ bằng chứng (đủ mẫu, judge chấm đủ) và thấy candidate tệ hơn. INCONCLUSIVE = chưa đủ bằng chứng để kết luận gì cả. Coi INCONCLUSIVE là PASS nghĩa là cho phát hành khi chưa đo được: ví dụ lần `--limit 10` ở trên trông "tốt hơn" (70% > 68,3%) chỉ vì mẫu nhỏ; với 20 ticket thì kết quả có thể khác. Vì vậy gate kiểm bằng chứng trước (n ≥ 15, coverage ≥ 0,9, đủ metric, baseline p95/cost > 0), thiếu là dừng, không tính tiếp.
- Vì sao `score_drop` so với baseline: ngưỡng tuyệt đối chỉ hỏi "có trên mức tối thiểu không", không hỏi "có tệ hơn bản đang chạy không". Ở lần thử temperature 0.9, cả hai check tuyệt đối đều đạt (JSON 95%, lỗi tool 0%) — nếu policy chỉ có ngưỡng tuyệt đối thì bản này lọt lên production dù điểm tụt 13,3 điểm % so với v1. So với baseline mới bắt được kiểu "tụt nhưng vẫn trên ngưỡng".

## 5. CP4 — Candidate và phát hành

- Bạn sửa gì trong `v2.yaml`, nhắm vào điểm yếu nào ở CP2: nhắm vào field yếu nhất `escalate`. Giữ nguyên model `logix-mini`, temperature 0.2, max_tokens 256, tool schema; chỉ sửa prompt: (1) thêm luật escalate rõ ràng: "escalate = true khi ticket là P1, khi sự cố lặp lại nhiều lần, hoặc khi cần bộ phận khác can thiệp; ngược lại false"; (2) thêm luật cho từng mức P1/P2/P3 (priority 65% là field yếu thứ hai, và luật escalate dựa vào P1); (3) thêm một ví dụ ticket → JSON. Digest v2: `sha256:e2a088e4ed3447c4`.
- Metric v1 → v2 (bảng) (`submission/reports/rel-c6ebd0dab9-baseline.json` và `-candidate.json`):

| Metric | v1 | v2 |
|---|---|---|
| score | 68,3% | **86,7%** |
| category / priority / escalate | 85,0% / 65,0% / 55,0% | 85,0% / **85,0%** / **90,0%** |
| p95 latency | 1 073,6 ms | 1 140 ms |
| cost / item | $0.000064 | $0.000089 |

- Đánh đổi cost/latency so với giới hạn trong policy: prompt dài hơn nên token đầu vào tăng: cost ×1,39 (giới hạn ×2,0) và p95 ×1,06 (giới hạn ×1,3). Đổi lại score +18,3 điểm %. Category không đổi (85%) vì v1 đã liệt kê đủ 5 category. Tôi không đổi sang `logix-pro` vì model đó đắt hơn nhiều (giá token cao ~16 lần) và chậm hơn, dễ vượt `cost_ratio_max`.
- Release `paused` (judge-timeout) và `promoted`: release id, đường dẫn evidence:
  - `rel-08ac6b517c` — `release --judge-timeout 0.3` → INCONCLUSIVE (coverage 0,65 < 0,9 ở cả baseline và candidate) → **PAUSED**, production vẫn v1 (`submission/evidence/cp4-release-paused.log`).
  - `rel-c6ebd0dab9` — `release` → PASS (5/5 check đạt) → **PROMOTED**, production → v2 (`submission/evidence/cp4-release-promoted.log`).
- Link PR có check `eval-gate` xanh: https://github.com/TruongThuHa/K5-Track2-DAY26-TruongThiThuHa-2A202603780-LLMOps-AgentOps-Release-Observability/pull/1 — check `eval-gate / gate (pull_request)` thành công; ảnh `submission/evidence/cp4-pr-green.png`.
- So sánh trace v1 và v2 trên cùng một ticket (trace id): ticket **T030** — v1 `13ad57a44371117e25c041ef17f950e6` trả `escalate=false` (sai), v2 `145878dcf486ee1787aefba06b2bd61c` trả `escalate=true` (đúng, vì luật mới "P1 → escalate"). Ảnh `submission/evidence/cp4-compare-v1.jpg` (version `v1-417e8368`), `cp4-compare-v2.jpg` (version `cand-e2a088e4` = bundle v2 digest `sha256:e2a088e4ed3447c4` trong lần release `rel-c6ebd0dab9`).

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline** (giờ, sự kiện, release id):
  - 20:08 — `make-fault` sinh `v3-hotfix.yaml` từ production v2, commit message của đồng nghiệp: "Đồng bộ naming camelCase theo Order API v2" (digest `sha256:35771e63f7ec7aa5`). Mở PR #2 (`cp5-hotfix` → `main`), không merge.
  - 20:09:07 — `rel-1cbf12ecc0`: gate **FAIL** → **BLOCKED**, production vẫn v2.
  - 20:09 — điều tra: diff + report gate + trace (mục dưới).
  - 20:09:27 — `rel-a6f15ff628`: Sales ép lên → `--override emergency-promotion-v1 --ticket INC-2601` → **OVERRIDE-PROMOTED**, production = v3.
  - 20:09:27 — `eval --label production` quan sát: tool_err 100%, priority 60%, p95 2 160 ms → xác nhận regression (`submission/evidence/cp5-observe-production.log`).
  - 20:09:38 — `rel-96fd12c6db`: **ROLLED-BACK** về v2.
- **Thay đổi trong hotfix** (`diff` với v2, `submission/evidence/cp5-diff.log`): chỉ một trường pinned khác: `tools` — tham số của `lookup_order` đổi từ `order_id` thành `orderId`. Prompt, model, params giữ nguyên.
- **Nguyên nhân gốc** và chuỗi bằng chứng: backend `lookup_order` vẫn yêu cầu tham số `order_id`; hotfix đổi tên trong tool schema thành `orderId` nên **mọi lần gọi tool tra đơn đều trả lỗi** `400 Bad Request: missing required parameter 'order_id'`. Không tra được trạng thái đơn thì model đoán mức ưu tiên, và mỗi lần lỗi tốn thêm thời gian.
  - Diff: `tools.parameters.order_id` → `orderId`.
  - Trace (lọc Version `cand-35771e63` trên Langfuse): `7a27fc0961393c1e02c9d856aeb30fec` (T010) và `377a347b7c1e0c434c22452960c4df7e` (T048) có span tool `lookup_order` ở mức ERROR với thông báo `400 Bad Request: missing required parameter 'order_id'`, priority sai, latency ~2 100 ms so với ~1 100 ms ở v2. Cả 11/11 ticket cần tra đơn đều lỗi tool (`rel-1cbf12ecc0-candidate.json`). Ảnh `submission/evidence/cp5-trace-1.jpg`, `cp5-trace-2.jpg`.
  - Check gate hỏng (`rel-1cbf12ecc0-gate.json`): `tool_error_rate = 1.00 > 0.05`, `score_drop = 0.0833 > 0.02` (priority 85% → 60%), `p95_latency_ratio = 1.8947 > 1.3`. `json_valid_rate 0.95` và `cost_ratio 1.0` vẫn đạt.
- **Nếu policy chỉ có ngưỡng tuyệt đối**, lỗi này có bị bắt không? Có: `tool_error_rate = 100%` vượt xa ngưỡng tuyệt đối 5%, nên riêng ngưỡng tuyệt đối cũng chặn được. Nhưng nó chỉ bắt được **biểu hiện lỗi tool**; phần tụt chất lượng (priority 85% → 60%, score −8,3 điểm %) và độ trễ ×1,89 chỉ có check tương đối mới thấy. Và với kiểu lỗi không làm hỏng tool/JSON (ví dụ temperature 0.9 ở CP3: JSON 95%, lỗi tool 0%) thì ngưỡng tuyệt đối không bắt được.
- **Override:** reason "Sales yêu cầu lên hotfix ngay trong tối nay dù gate FAIL", ticket `INC-2601`, tên `emergency-promotion-v1` (dòng `override-promoted` trong `release/audit_log.jsonl`). Override nên được kiểm soát: chỉ cho các đường có tên trong `allowed_overrides` của policy; bắt buộc lý do + mã sự cố (code đã raise `ValueError` nếu thiếu); ghi audit append-only; cần người thứ hai duyệt (không tự override bản của chính mình); giới hạn thời gian và kèm kế hoạch theo dõi + rollback ngay sau đó; báo cáo sau sự cố.
- **Rollback:** `python src/run.py rollback --to-version 2 --reason "Regression sau override: tool lookup_order lỗi 100%, priority tụt 85% -> 60%" --ticket INC-2601` — mất **1,85 giây** (`time`, `submission/evidence/cp5-rollback.log`). Nhanh hơn rollback code vì chỉ dời nhãn `production` về version 2 đã có trong registry: không build, không deploy lại, không chạy eval; và vì version bất biến (digest khớp) nên chắc chắn quay về đúng bản đã chạy tốt. Chỉ cần: số version, lý do, mã ticket.
- **Phòng ngừa:** (1) thêm test hợp đồng (contract test) so tool schema của bundle với backend trước khi chạy gate; (2) đổi tên tham số API phải đi kèm thay đổi backend và có giai đoạn chấp nhận cả hai tên; (3) override bắt buộc 2 người duyệt; (4) bật branch protection cho `main`: chỉ nhận thay đổi bundle qua PR có check `eval-gate` xanh (xem sự cố PR #2 bên dưới); (5) sau mỗi lần phát hành, theo dõi tự động `tool_error_rate` và p95 trên trace production theo version, vượt ngưỡng thì cảnh báo/rollback.
- Link PR có check `eval-gate` đỏ: https://github.com/TruongThuHa/K5-Track2-DAY26-TruongThiThuHa-2A202603780-LLMOps-AgentOps-Release-Observability/pull/2
  - Diễn biến thật: check `eval-gate / gate (pull_request)` của PR #2 lại **xanh**. Nguyên nhân: để chạy release/override/rollback, tôi đã commit `v3-hotfix.yaml` thẳng vào `main` và push `main` **trước** khi mở PR. Workflow chỉ chạy gate cho bundle mới/đổi so với `main` (`git diff origin/main...HEAD -- release/bundles/*.yaml`), nên với PR #2 nó không thấy bundle nào và in "PR không thêm/sửa bundle nào -> bỏ qua gate" → exit 0.
  - Chạy lại gate cho đúng hotfix bằng `workflow_dispatch` trên nhánh `cp5-hotfix` với `candidate = release/bundles/v3-hotfix.yaml` → check **đỏ**, log `GATE (gate-v1): FAIL` (`tool_error_rate 1.0000`). Ảnh `submission/evidence/cp5-pr-red.png`.
  - Bài học: gate trong CI chỉ chặn được những gì **đi qua PR**. Phải bật branch protection cho `main` (bắt buộc PR + check `eval-gate` xanh, cấm push thẳng), và workflow nên chạy gate cho mọi bundle khác production trong registry chứ không chỉ file mới trong diff.

## 7. Bonus (bỏ trống nếu không làm)

- B1 — Canary: `tests/test_my_canary.py` có 4 test: (1) 200 session gán ở 5%, tăng 25% rồi 50% thì không session nào đổi cohort, và có session stable với bucket < 50 — nếu `assign` bốc thăm lại theo tỉ lệ hiện tại thì test này hỏng; (2) session mới theo tỉ lệ hiện tại; (3) `abort` trả danh sách session canary đã sắp xếp, `canary_percent = 0`, session canary cũ giữ nguyên (drain có kiểm soát), session mới đều stable; (4) `end_session` giải phóng assignment. Vì sao hash ổn định theo session_id vẫn chưa đủ: con số bucket của session cố định, nhưng nếu mỗi lượt lại so nó với **tỉ lệ hiện tại** thì khi tăng 5% → 50%, session có bucket 30 đang ở stable sẽ nhảy sang canary giữa cuộc hội thoại. Phải lưu cohort lần đầu và trả lại cho mọi lượt sau.
- B2 — Drift: PSI giữa 20 ticket của tôi và dữ liệu cao điểm = **0,5976 → drift** (`submission/evidence/b2-drift.log`): giao_tre 35% → 57,5%, hang_hong 30% → 5%. Chạy production (v2, không đổi bundle) trên dữ liệu cao điểm (`ds-a67c387256`): score vẫn 86,7% nhưng thành phần đổi: category 85% → 80%, priority 85% → 90%, p95 1 140 → 1 150 ms (`submission/evidence/b2-eval-peak.log`). Như vậy drift làm metric production thay đổi dù bundle giữ nguyên. Ngưỡng cảnh báo đề xuất: tính PSI theo cửa sổ 1 ngày; < 0,1 bỏ qua, 0,1–0,2 ghi "theo dõi", > 0,2 **liên tục 2–3 ngày** mới cảnh báo (tránh báo động giả vì một ngày lệch), và khi cảnh báo thì chạy lại eval trên mẫu dữ liệu mới để xem chất lượng có tụt không.

## 8. Khó khăn và cách xử lý

- Ở `.env` lúc đầu dán nhầm "Public Key" bằng mã project (`cmxkb8...`) lấy từ khung mẫu trên trang Langfuse, rồi Secret Key bị rơi ký tự cuối → `auth_check()` báo `UnauthorizedError`. Cách xử lý: lấy đúng key `pk-lf-...` bằng nút copy trong bảng API Keys, đối chiếu 4 ký tự cuối Secret Key với bảng (`...31df`).
- GitHub Actions không chạy trên PR (Checks = 0) vì repo fork mặc định tắt workflow. Bật bằng "I understand my workflows, go ahead and enable them" ở tab Actions rồi đóng/mở lại PR → check `eval-gate` chạy và xanh.
- Lệnh `eval --limit 10` mặc định ghi đè report baseline cùng tên → dùng `--out submission/reports/eval-v1-limit10.json`.

## 9. Tự đánh giá

- Điểm tự chấm theo `RUBRIC.md` (C1–C6, bonus): C1 10/10 (đủ 4 trace + giải thích `run_async`), C2 15/15, C3 25/25 (phụ thuộc test ẩn), C4 20/20, C5 20/20, C6 9–10/10 → khoảng 99/100; bonus B1 5, B2 5.
- Điều bạn học được nhiều nhất: với ứng dụng LLM, "thứ được phát hành" là cả gói prompt + model + tham số + tool schema, nên phải có digest và version bất biến; gate phải so với baseline và phân biệt "chưa đủ bằng chứng" với "đạt"; và một thay đổi nghe rất hợp lý (đổi tên tham số sang camelCase) có thể làm hỏng 100% lần gọi tool — trace theo version giúp tìm ra ngay.

## 10. Tài liệu tham khảo

- Tài liệu đã dùng: README, CHECKPOINTS, RUBRIC, RULES của repo đề; Langfuse Cookbook "Observability for Google ADK"; slide Day26.
- Công cụ AI đã dùng, dùng cho phần nào: Claude (Anthropic) — giải thích khái niệm, gợi ý code cho `compute_digest`, `decide`, `decide_and_record`, TODO 2–7 CP1, bonus `canary.py`/`drift.py` và test canary; chạy các lệnh CLI trên máy theo yêu cầu của tôi; soạn nháp báo cáo này từ số liệu, trace và log của chính lần chạy trong repo. Tôi đã kiểm tra lại số liệu với file report/log và chịu trách nhiệm về nội dung.
