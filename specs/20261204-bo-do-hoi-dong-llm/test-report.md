# Báo cáo kiểm thử: Bộ đo hội đồng LLM (Gemini + Groq)   — Vòng 1
Kết luận: PASS (phần kiểm được offline). Suite 279/279 OK (277 có sẵn + 2 probe mới). 35/37 AC có test chứng minh; AC-36 và phần "thật" của AC-1/AC-13/AC-28 không kiểm được offline (xem dưới). Không có CODE_BUG.

## Ma trận AC
Đã đối chiếu bảng truy vết design.md:156-192 với test thực tồn tại (grep tên test; đã đọc test khi cần).
| AC | Test chứng minh | Kết quả | Ghi chú |
|---|---|---|---|
| 1 | test_pilot.py: four_technical_distinct…deterministic, check_scaled_by_technical_ratio, prints_tokens_extrapolation…, cost_printed_only_with_prices, 404_stops… | PASS | Token thật chỉ kiểm bằng provider giả |
| 2 | test_runner_budget.py::budget_exhausted_writes_incomplete_state_exit_4_then_resume_no_recall, budget_counts_infra_retries; test_cli::run_without_max_calls_exits_2…; test_runner_pacing::daily_quota… | PASS | Cũng chạy CLI thật: `run` thiếu --max-calls -> mã 2 |
| 3 | test_secrets.py (8), test_output_scan::generated_files_do_not_contain_fake_key, test_runner_budget::no_secret_or_authorization…, test_runner_pacing::no_key_or_header…on_daily_429, test_cli::no_key_leaks… | PASS | |
| 4 | test_cli::missing_key_stops_before_request_and_names_variable, test_secrets | PASS | |
| 5 | test_port_prompt_schema (12), test_port_calculators, test_port_quote, test_port_scorer | PASS | Comment `Java:` quét bằng regex: có trong test_port_* |
| 6 | test_port_calculators (27), test_port_quote (16) | PASS | Ví dụ cố định từ Java test (CORRECTNESS, HALF_UP) |
| 7 | test_pipeline::cache_rows_carry_versions_and_system_hash, test_cache::row_format_has_versions… | PASS | |
| 8, 9 | test_sync_check.py (13); test_cli::check_sync_returns_its_code | PASS | CLI thật: check-sync mã 0 |
| 10 | test_pipeline::invalid_retried_exactly_once_with_distinct_keys, second_attempt_can_succeed; test_runner_budget::invalid_counted | PASS | |
| 11 | test_http_backoff.py (10) | PASS | sleep giả |
| 12 | test_pipeline::check_*, test_port_knowledge (5) | PASS | |
| 13 | test_providers.py (11), test_port_prompt_schema | PASS | Body request kiểm bằng fake session; độ chính xác thật của Groq json_object: KHÔNG KIỂM ĐƯỢC OFFLINE |
| 14 | test_cache.py (8), test_runner_budget::refresh_calls_again… | PASS | |
| 15 | test_safety.py (7), test_cache::ensure_cache_ignored_called_before_first_write, test_runner_budget::gitignore_written_before_cache | PASS | |
| 16 | test_report_deterministic.py (2) | PASS | |
| 17 | test_runner_budget::repeat_writes_k_results…, test_pipeline::repeat_uses_different_cache_key, test_report (nêu một lần chạy) | PASS | |
| 18 | test_agreement.py (hand-made datasets) | PASS | |
| 19 | test_agreement::test_ac19_gemini_groq_council_vs_nguoi_cham_1_n100 | PASS | |
| 20 | test_agreement::test_ac20_vs_claude_blind_n144… | PASS | |
| 21 | test_bootstrap.py (11) | PASS | |
| 22 | test_agreement::n_duoi_nguong_co_mau_nho_va_khong_tu_khen_che, test_bootstrap::small_flag_threshold | PASS | |
| 23, 24 | test_agreement::loai_invalid_error_dem_n_that…, ty_le_co_phu…; test_runner_budget | PASS | |
| 25, 26, 27 | test_synth.py (12) | PASS | gồm refuses_to_write_into_data_gold |
| 28 | test_prf.py (7), test_synth_eval.py (8) | PASS | Độ chính xác trên chạy thật: KHÔNG KIỂM ĐƯỢC OFFLINE |
| 29 | test_report::limits_block_has_all_mandatory_items; test_synth_eval::report_info_… | PASS | |
| 30, 31, 32 | test_review_list.py (7) | PASS | |
| 33, 34 | test_report.py (12), test_output_scan.py (7) | PASS | |
| 35 | test_review_list::csv_bom_utf8_injection_and_redaction, test_report::review_summary_and_csv_written_utf8, test_safety::setup_utf8_console… | PASS | |
| 36 | — | KHÔNG KIỂM ĐƯỢC | Cần snapshot đầu task. `git diff --stat` hiện có thay đổi ở backend/, docs/api/, .gitignore (14 file) nhưng thuộc việc Groq backend đã có trước (git status đầu phiên); không đối chiếu được với snapshot. scripts/gold, data/gold: không có diff |
| 37 | Toàn suite offline, không khóa/mạng | PASS | 279 test, ~8.5s |

## Hồi quy / rủi ro theo yêu cầu soát
| Rủi ro | Test | Kết quả |
|---|---|---|
| (a) Quy ước chỉ số ý (index từ 1 vs point_index từ 0) | MỚI test_qa_probes::IndexConventionCrossTest (pipeline thật -> review_list -> synth.evaluate._verdicts); có sẵn test_pipeline::ok_points_index_from_one…, test_review_list::point_index_is_one_based…, test_synth_eval::points_without_index_use_position | PASS: khớp (1-based ở kết quả/review; evaluate đổi sang 0-based) |
| (b) Khóa cache không chứa khóa API/header | test_cache::key_changes_with_every_component (thành phần khóa), secret_redacted_in_written_line, test_runner_budget::no_secret_or_authorization… | PASS |
| (c) Hết --max-calls rồi resume không gọi lại | test_runner_budget::budget_exhausted_…_then_resume_no_recall | PASS |
| (d) INVALID retry đúng 1 lần | test_pipeline::invalid_retried_exactly_once… | PASS |
| (e) Cụm cấm chặn; phủ định trong khối Giới hạn không chặn nhầm | test_output_scan::negated_phrase_allowed_only_inside_limits_block, report_blocked_and_nothing_written…; MỚI test_qa_probes::LimitsNegationTest (câu phủ định ở dòng khác không che câu khẳng định) | PASS |
| (f) Hạn mức ngày -> mã 4 | test_runner_pacing::daily_quota_stops_that_provider_only_exit_4_and_resumes, cli_exit_4_with_daily_quota_reason | PASS |
| (g) Report byte-identical trừ dòng thời gian | test_report_deterministic | PASS |
| (h) Bootstrap tất định theo seed | test_bootstrap::same_seed_repeats…, test_prf::ci_repeatable_and_bounded | PASS |
| (i) CORRECTNESS/HALF_UP với ví dụ Java | test_port_calculators (27 test, trích Java test file:dòng), test_agreement::half_up_trung_binh_hai_ben | PASS |

## CLI offline (chạy thật, không mạng)
- `cli.py --help`: liệt kê check-sync, pilot, run, report, synth. OK.
- `run` không --max-calls: thoát mã 2.
- `check-sync`: mã 0 ("khớp SOURCE_PIN.md").
- `report` khi thiếu results: được test bằng test_report::missing_results_raises_and_cli_exits_2 và test_cli::report_without_results_exits_2…. Chạy trực tiếp với data/eval mặc định thì mã 0 vì data/eval/results/{gemini,groq}.jsonl đã tồn tại (có dòng ERROR_HTTP_429/ERROR_TIMEOUT).

## Lỗi phát hiện
- Không có CODE_BUG / TEST_BUG / SPEC_GAP.
- E1 [LƯU Ý, không phải lỗi] Lệnh `report` tôi chạy để kiểm mã thoát đã ghi đè data/eval/report.md và các CSV (đều là đầu ra untracked, git-ignored theo thiết kế). Dữ liệu results trong data/eval có từ trước phiên này; chưa rõ do ai chạy (có nhiều lượt lỗi 429/timeout).
- E2 [LƯU Ý] `review_list.build` nhận criteria dạng dict, còn kết quả pipeline là list; việc chuẩn hóa nằm ở report.py:346 (agreement.normalize_criteria). Gọi review_list trực tiếp với kết quả thô sẽ TypeError. Không phải lỗi hiện tại (chỉ một đường gọi), nhưng dễ dính khi thêm lối gọi mới.

## Lệnh đã chạy & kết quả tóm tắt
- `PYTHONUTF8=1 python -I -m unittest discover -s scripts/eval/tests -t scripts/eval`: lần 1 Ran 277 OK; sau khi thêm probe Ran 279 OK.
- 4 lệnh CLI nêu trên.

## Test mới đã thêm
- scripts/eval/tests/test_qa_probes.py: IndexConventionCrossTest (1), LimitsNegationTest (1).

## Chưa kiểm được offline
- Chạy đủ 144 mẫu x 2 provider thật; hạn mức/TPM/RPD thật; độ chính xác thật của Groq json_object trên toàn bộ mẫu; token thật/ngoại suy pilot với API thật; bảng giá (chưa xác minh).
- AC-36 (không đổi backend/docs/api/scripts/gold/.gitignore bởi task này): cần snapshot đầu task.
- Không đọc code Java ngoài các test port; không soi từng thân hàm port ngoài regex `Java:`.
