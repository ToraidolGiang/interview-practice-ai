# Đối chiếu tài liệu hướng dẫn môn học với code dự án

Ngày lập: 2026-12-16. Đối chiếu từng yêu cầu của 4 tài liệu (unit test, kiểm thử API, RBAC, CI/CD) với repo ở nhánh `main` (commit `94e5be6`).

**Cách lập:** 4 agent đọc tài liệu và code song song, chỉ đọc, không chạy build. Các số đếm (79 file test, 524 `@Test`, 0 `springdoc`, frontend không có script `test`) đã được kiểm lại bằng lệnh. Các dòng "chưa kiểm" là chưa mở tới đúng dòng code.

**Trạng thái:** ĐÃ LÀM · MỘT PHẦN · CHƯA LÀM · KHÔNG ÁP DỤNG (nêu lý do, thường vì tài liệu ví dụ bằng .NET còn dự án dùng Java/Spring).

| Tài liệu | Số mục | Đã làm | Một phần | Chưa làm | Không áp dụng | Thiếu lớn nhất |
|---|---|---|---|---|---|---|
| A. Unit test | 46 | 25 | 16 | 2 | 3 | Frontend không có test; chưa có % coverage và ngưỡng; kim tự tháp ngược (khoảng 19/79 file là unit thuần) |
| B. Kiểm thử API | 61 | 30 | 15 | 12 | 4 | Không có Postman, Swagger UI, load test, rate limit chung |
| C. RBAC | 45 | ~31 | ~8 | 2 | 4 | ERD và Data_Dictionary chưa có 4 bảng RBAC; `questions.read`, `sessions.own` chưa được enforce |
| D. CI/CD | 37 | ~25 | 5 | 5 | 2 | CD chưa deploy thật lên EC2; frontend chưa có test; backend chưa có lint |

Số của C và D là số agent đếm gần đúng. Bảng chi tiết bên dưới.


---

## A. Unit test

Nguồn tài liệu: `huong_dan_unit_test.pdf`

### Đối chiếu "Hướng dẫn viết Unit Test" với dự án interview-practice-ai

Gốc repo: `C:\Users\Admin\.vscode\Interview-ai-project\interview-practice-ai` (viết tắt `R/`). Test backend: `R/backend/src/test/java/com/example/interviewpractice/` (viết tắt `T/`).

Ánh xạ công cụ: xUnit -> JUnit 5; [Fact] -> @Test; [Theory]+[InlineData] -> @ParameterizedTest + @ValueSource/@EnumSource; Moq -> Mockito (`mock()`, `when().thenReturn()`, `verify()`, `never()`, `any()`) và `@MockitoBean` của Spring; Assert -> AssertJ (`assertThat`, `assertThatThrownBy`); Coverlet/reportgenerator -> JaCoCo; ASP.NET Controller test -> MockMvc standalone.

Số liệu đếm bằng lệnh (grep trên `backend/src/test`): 79 file .java; 524 `@Test`; 8 `@ParameterizedTest`; 145 `verify(`; 51 `never()`; 97 `assertThrows/assertThatThrownBy`; 6 `@Nested`; 0 `@DisplayName`; 40 file là test Spring (`@SpringBootTest` hoặc kế thừa `AbstractSessionApiTest`); 19 file dùng mock nhưng không khởi động Spring (unit thuần). Số test chạy đã ghi: 307 (specs/AI-PIPELINE/test-report.md:4). Thư mục `backend/target/surefire-reports` có số liệu cũ (tổng 390 chạy, 0 fail, 34 error ở 5 class cần DB, báo cáo cũ nên không dùng làm kết luận) -> chưa kiểm lại.

| # | Mục trong tài liệu | Yêu cầu | Trạng thái | Bằng chứng (file:dòng, tên test) | Ghi chú/thiếu gì |
|---|---|---|---|---|---|
| 1 | 1.1 Unit Test là gì | Kiểm tra đơn vị cô lập, tách khỏi DB/mạng | ĐÃ LÀM | `T/service/QuestionServiceTest.java:37-38` mock `QuestionRepository`, `RandomGenerator`; `T/service/AdminUserServiceTest.java:32-33` mock `UserRepository`, `AuditService`; `T/service/scoring/ScoreCalculatorTest.java:33` lớp thuần | Chỉ 19/79 file là unit thuần; 40 file khởi động Spring/DB (xem #3) |
| 2 | 1.2 Vì sao cần test | Phát hiện lỗi sớm, tài liệu sống, tự tin refactor | MỘT PHẦN | CI chạy test mỗi push/PR: `R/.github/workflows/ci.yml:3-6,51`; tên test mô tả hành vi: `T/service/AuthServiceTest.java:151` `fifthWrongPasswordLocksAccountAndNextAttemptIsRejectedEvenWithCorrectPassword` | Đây là mục lý thuyết; bằng chứng gián tiếp |
| 3 | 1.3 Kim tự tháp kiểm thử | Unit nhiều nhất, tích hợp vừa, E2E ít | MỘT PHẦN | Unit thuần ~19 file; tích hợp 40 file (`T/controller/*IntegrationTest.java`, `T/service/EvaluationPipelineIntegrationTest.java`); E2E: không có (frontend không có test) | Tỉ lệ ngược kim tự tháp: tích hợp nhiều hơn unit thuần. Nên ghi nhận có chủ đích (conventions.md:19 chọn mẫu integration) |
| 4 | 1.4 F.I.R.S.T - Fast | Test chạy nhanh | MỘT PHẦN | Unit thuần nhanh; nhưng test tích hợp cần Postgres (`R/.github/workflows/ci.yml:21-34`); `T/service/EvaluationAsyncIntegrationTest.java:55` có `Thread.sleep(50)` | Chưa kiểm thời gian chạy toàn bộ; chưa đo |
| 5 | 1.4 F.I.R.S.T - Independent | Test không phụ thuộc thứ tự/trạng thái nhau | MỘT PHẦN | `@BeforeEach` dựng dữ liệu riêng: `T/controller/AbstractSessionApiTest.java:60`, `T/service/AuthServiceTest.java:62`; dùng ngày riêng mỗi lớp (`DAY = "2001-05-05"` ở `T/controller/AdminAnalyticsIntegrationTest.java:26`, `2001-06-06` ở AdminFigmaApiIntegrationTest.java:32...) để tránh đụng nhau | Test tích hợp dùng chung 1 DB Postgres; tránh đụng bằng dữ liệu riêng chứ không rollback; chưa kiểm chạy ngẫu nhiên thứ tự |
| 6 | 1.4 F.I.R.S.T - Repeatable | Lặp lại, không phụ thuộc giờ/ngẫu nhiên | ĐÃ LÀM | Clock cố định: `T/security/JwtServiceTest.java:24`, `T/security/JwtAuthenticationFilterTest.java:43`, `T/service/AdminQuestionServiceTest.java:55`; nguồn ngẫu nhiên mock: `T/service/QuestionServiceTest.java:38,96` `randomPicksTheOffsetChosenByTheRandomSource`; main có `config/ClockConfig.java` | Còn vài chỗ `Instant.now()` trong test (`T/service/AdminUserServiceTest.java:77`, `T/repository/PracticeSessionRepositoryResetTest.java:59`) - ít rủi ro |
| 7 | 1.4 F.I.R.S.T - Self-validating | Tự pass/fail, không kiểm thủ công | ĐÃ LÀM | Toàn bộ dùng assertion AssertJ/MockMvc; `./mvnw -B verify` ở `ci.yml:51` | `T/service/ai/GoldSetRunner.java` là công cụ chạy tay (không phải @Test) - không tính |
| 8 | 1.4 F.I.R.S.T - Timely | Viết test cùng lúc với code | MỘT PHẦN | Mỗi spec có `test-report.md` map AC -> test: `R/specs/AI-PIPELINE/test-report.md:19-38` | Không có bằng chứng TDD (test trước code); chỉ có test đi kèm tính năng |
| 9 | 2.1 Mẫu AAA | Arrange - Act - Assert rõ ràng | MỘT PHẦN | Cấu trúc AAA ngầm, ví dụ `T/service/scoring/ScoreCalculatorTest.java:33` `viDuOpenApiChoDiem57Phay5VaContent55Phay6`; `T/controller/QuestionControllerTest.java:62-77` (when -> perform -> verify) | Không dùng comment `// Arrange/Act/Assert` (grep = 0 kết quả); không có quy ước AAA trong `R/docs/knowledge/conventions.md` |
| 10 | 2.2 Quy tắc đặt tên test | TenPhuongThuc_DieuKien_KetQua, tên mô tả | MỘT PHẦN | Tên mô tả hành vi: `T/service/AuthServiceTest.java:105` `registerRejectsDuplicateEmail`, `:163` `accountUnlocksAfterLockDuration`; `T/service/scoring/RubricConfigTest.java:45` `tongTrongSoCongDeliveryBang100` | Không theo đúng mẫu 3 phần có dấu `_`; tên camelCase kiểu "hành vi" (tiếng Anh/Việt không dấu lẫn lộn); không có `Test1`-kiểu tên vô nghĩa (grep test1/test[0-9] = 0); 0 `@DisplayName` |
| 11 | 3.1 Cài đặt, project test riêng | Project test tách, thêm gói mock | ĐÃ LÀM (tương đương) | Maven chuẩn: code ở `R/backend/src/main`, test ở `R/backend/src/test`; `R/backend/pom.xml` có spring-boot-starter-test (JUnit 5, Mockito, AssertJ) | Không cần `dotnet new xunit`; chưa kiểm từng dependency trong pom |
| 12 | 3.2 [Fact] | Test không tham số | ĐÃ LÀM | 524 `@Test`, ví dụ `T/security/JwtServiceTest.java` (class), `T/util/CsvParserTest.java:13` `readsQuotedCellsWithCommasQuotesAndLineBreaks` | |
| 13 | 3.2 [Theory]+[InlineData] | Test tham số hoá | ĐÃ LÀM | `T/service/ai/LlmResultValidatorTest.java:60-63` `@ValueSource(...) diemNgoaiKhoangHoacKhongNguyenLaSaiSchema`; `T/service/scoring/RubricConfigTest.java:45,52` `@EnumSource`; `T/service/scoring/DeliveryCalculatorTest.java:126,142`; `T/controller/PracticeSessionUploadIntegrationTest.java:66,76,126` | Chỉ 8 @ParameterizedTest, nhiều chỗ có thể gộp |
| 14 | 3.3 / Phụ lục A Assert phổ biến | Equal, True/False, Null, Throws, Contains, IsType | ĐÃ LÀM (tương đương) | AssertJ: `assertThat`, `assertThatThrownBy` (97 lần throws), ví dụ `T/service/scoring/ScoreCalculatorTest.java:4` import `assertThatThrownBy`; `hasSize` ở `LlmResultValidatorTest.java:57` | Thay `IsType<OkObjectResult>` bằng `status().isOk()` của MockMvc |
| 15 | 4.1-4.2 Hàm nghiệp vụ đơn giản + boundary | Test biên (0, âm, rỗng, tối đa, nhánh rẽ) | ĐÃ LÀM | `T/service/scoring/ScoreCalculatorTest.java:60` `toiDaVaToiThieu`, `:93` `lamTronHalfUpMotChuSoKhiPhanThapPhanLa75`; `T/service/scoring/DeliveryCalculatorTest.java` (3 `@Nested`); báo cáo `R/specs/AI-PIPELINE/test-report.md:21` `fourteenWordsFailsAnswerTooShort...` / `fifteenWordsIsScored`; `R/docs/knowledge/conventions.md:22` ghi biên 14/15 từ, 0/6/3.5 | |
| 16 | 4.3 Chạy test, lọc theo tên | Lệnh chạy, `--filter` | ĐÃ LÀM (tương đương) | `./mvnw -B verify` (`ci.yml:51`); lọc bằng `-Dtest=...` của surefire | Chưa thấy hướng dẫn lệnh chạy/lọc test trong docs/knowledge (chưa kiểm README) |
| 17 | 5.1 Vì sao Mock / Test Double | Mock phụ thuộc ngoài (DB, API) để thành unit test | ĐÃ LÀM | `R/docs/knowledge/conventions.md:14` mọi lệnh gọi ngoài qua interface để mock; `:19` `@MockitoBean` cho `SttClient`, `LlmClient`, `AudioStorage`; `T/service/ai/GeminiLlmClientTest.java`, `GroqSttClientTest.java`, `S3AudioStorageTest.java` | |
| 18 | 5.1 Phân loại Stub/Mock/Fake | Hiểu các loại Test Double | MỘT PHẦN | Stub: `T/service/scoring/StubDeliveryMetricsProvider.java` (Fake/Stub thủ công); Mock: Mockito ở #19; Fake DB: dùng Postgres thật (CI service), không có H2 | Không có tài liệu nội bộ phân biệt các loại |
| 19 | 5.2 Mock cơ bản (Setup/Returns) | `mock()` + `when().thenReturn()` | ĐÃ LÀM | `T/service/QuestionServiceTest.java:37-38,96`; `T/service/AdminUserServiceTest.java:32-33`; `T/controller/QuestionControllerTest.java:62` `when(service.search(...)).thenReturn(...)` | `@ExtendWith(MockitoExtension)` = 0; dùng `mock()` thủ công |
| 20 | 5.3 Verify (số lần, tham số) | `verify(..., times(1))`, `never()` | ĐÃ LÀM | 145 `verify(`, 51 `never()`; `T/controller/QuestionControllerTest.java:75` `verify(service).search(eq("IT"), isNull(), ...)` (kiểm tham số) | `ArgumentCaptor` có dùng (18 lần theo grep) |
| 21 | 6 Service có phụ thuộc, nhánh lỗi | Test nhánh thành công + kiểm KHÔNG gọi (`Times.Never`) khi sai điều kiện | ĐÃ LÀM | `T/controller/PracticeSessionUploadIntegrationTest.java:72,100,141` `verify(storage, never()).put(...)`; `T/controller/PasswordResetIntegrationTest.java:91` `verify(mail, never()).sendPasswordReset(...)`; `T/controller/PracticeSessionEvaluateIntegrationTest.java:87` `verify(executor, never()).execute(any())`; tài liệu AC: `fourteenWordsFailsAnswerTooShortWithoutCallingLlm` | Phần lớn "never" nằm ở test tích hợp (Spring+DB), không phải unit thuần |
| 22 | 6 Service test cô lập (RBAC/quyền) | Kiểm quyền trước khi thao tác | ĐÃ LÀM | `T/controller/AuthorizationIntegrationTest.java:94` (401), `:232` (403 `FORBIDDEN`); `T/service/AuthServiceTest.java:177` `adminLockedAccountWithCorrectPasswordGetsForbiddenAccountDisabled`; `T/service/AuthorityLoaderTest.java` | |
| 23 | 7 Controller: kiểm status HTTP | 200 / 404 / 401 / 403 | ĐÃ LÀM | `T/controller/QuestionControllerTest.java:47,62` MockMvc standalone + `status().isOk()`; `T/service/...` `QuestionServiceTest.java:111` `randomWithNoMatchIs404`; `T/exception/GlobalExceptionHandlerTest.java`; `T/controller/AuthorizationIntegrationTest.java:94,232` | Chỉ 1 class unit-controller (`QuestionControllerTest`); các controller còn lại test qua tích hợp |
| 24 | 8.1 Đo code coverage | Công cụ coverage + báo cáo HTML | ĐÃ LÀM (tương đương) | `R/backend/pom.xml:173-197` `jacoco-maven-plugin` 0.8.16, goal `prepare-agent` + `report` ở phase `verify`, loại `BackendApplication`; `backend/target/jacoco.exec` tồn tại | Có `jacoco.exec` nhưng KHÔNG có thư mục `target/site/jacoco` -> chưa có số % thực tế, ghi "chưa kiểm" |
| 25 | 8.1 Coverage chỉ tham khảo, không phải mục tiêu | Không đặt ngưỡng cứng, tránh test vô nghĩa | ĐÃ LÀM | `R/backend/pom.xml:168-171` chú thích "Chi bao cao, chua dat nguong bat buoc (khong co goal check)" | Tuân thủ đúng tinh thần, nhưng cũng nghĩa là chưa có ngưỡng nào |
| 26 | 8.1 Coverage cho frontend | (Không yêu cầu riêng) | KHÔNG ÁP DỤNG | Tài liệu chỉ nói .NET; frontend: `R/frontend/package.json` không có script test, không có file `*.test.*` | Xem mục thiếu |
| 27 | 8.2 Chạy test tự động trên GitHub Actions | Workflow chạy test khi push/PR vào main | ĐÃ LÀM | `R/.github/workflows/ci.yml:3-6` (push main, pull_request), `:51` `./mvnw -B verify`, `:47-48` Java 21 Temurin | Backend tích hợp cần service Postgres 16 (`:21-34`) - ngoài phạm vi tài liệu |
| 28 | 8.2 Báo cáo coverage trong CI | Xem được kết quả coverage | ĐÃ LÀM (vượt hướng dẫn) | `ci.yml:52-73` tóm tắt Line/Branch vào `GITHUB_STEP_SUMMARY`; `:74-79` upload artifact `jacoco-report` | |
| 29 | 8.2 Branch Protection bắt buộc PASS trước merge | Thiết lập required check | CHƯA LÀM / chưa kiểm | Không có file cấu hình trong repo (cài đặt nằm trên GitHub, không kiểm được từ đây) | Chưa kiểm trên GitHub settings; không thấy ghi trong `docs/knowledge/` |
| 30 | 8.2 CI cho frontend | (Chỉ ví dụ .NET) test frontend trong CI | MỘT PHẦN | `ci.yml:94-95` chỉ `npm run lint` và `npm run build` | Không có bước test frontend |
| 31 | 9.1 Mỗi test một hành vi | Tránh nhồi nhiều Assert không liên quan | MỘT PHẦN | Nhiều test nhỏ một hành vi: `T/service/scoring/ScoreCalculatorTest.java:77,86` tách `offTopicChanTai30...` / `offTopicKhongLamDoiContentScore` | Chưa kiểm toàn bộ; test tích hợp có xu hướng assert nhiều bước |
| 32 | 9.1 Test hành vi, không test cài đặt | Không phụ thuộc chi tiết nội bộ | MỘT PHẦN | Test qua HTTP/JSON (`jsonPath`, `status()`), `T/controller/QuestionControllerTest.java:62-77` | Có `ReflectionTestUtils`/`verify` nhiều (145) - có nguy cơ coupling; chưa kiểm cụ thể |
| 33 | 9.1 Ưu tiên test biên | 0, âm, rỗng, null, tối đa | ĐÃ LÀM | `T/service/ai/LlmResultValidatorTest.java:62` giá trị `"0","6","3.5","-1","null"`; `T/util/CsvParserTest.java:31` `keepsEmptyTrailingCells`, `:23` `skipsBlankLinesButKeepsLineNumbers` | |
| 34 | 9.1 Cả thành công VÀ lỗi/ngoại lệ | Không chỉ happy path | ĐÃ LÀM | 97 `assertThrows/assertThatThrownBy`; `T/service/AuthServiceTest.java:105,117,139` (trùng email, sai confirm, sai mật khẩu); `T/service/OneRetryTest.java`, `T/service/ai/GeminiSttClientTest.java` (`twoFailuresThrowSttException`) | |
| 35 | 9.1 Test độc lập hoàn toàn | Không dùng trạng thái chung | MỘT PHẦN | Như #5; dùng `@BeforeEach`; có lớp kiểm đồng thời `T/service/AuthLoginConcurrencyTest.java`, `T/service/EvaluateConcurrencyTest.java` | Không cô lập bằng rollback/Testcontainers; DB Postgres dùng chung |
| 36 | 9.2 Lỗi: phụ thuộc thứ tự chạy | Tránh | MỘT PHẦN | Như #5, #35 | Chưa kiểm bằng chạy ngẫu nhiên thứ tự |
| 37 | 9.2 Lỗi: mock quá nhiều / mock chính đối tượng kiểm thử | Chỉ mock phụ thuộc ngoài | ĐÃ LÀM (chưa kiểm sâu) | Mock chỉ repository/client/executor (`QuestionServiceTest.java:37-38`, `AdminUserServiceTest.java:32-41`); lớp tính điểm test không mock | `AdminUserServiceTest.java:39-41` mock cả `NamedParameterJdbcTemplate`, `PlatformTransactionManager` - hơi nhiều; chưa rà toàn bộ |
| 38 | 9.2 Lỗi: flaky test (DateTime.Now, Sleep) | Inject Clock, tránh sleep | MỘT PHẦN | Clock inject: `T/security/JwtServiceTest.java:24`, `AuthServiceTest.java:74 useClock(...)`; còn `Thread.sleep(50)` ở `T/service/EvaluationAsyncIntegrationTest.java:55` (polling có timeout, conventions.md:20) | Có chủ đích nhưng vẫn có sleep; `Instant.now()` ở `AdminUserServiceTest.java:77` |
| 39 | 9.2 Lỗi: tên test không rõ (Test1...) | Đặt tên theo 2.2 | ĐÃ LÀM | grep `void test[0-9]/Test1` = 0 kết quả | Xem #10 |
| 40 | 9.2 Lỗi: chỉ viết test sau khi code xong | Viết song song | MỘT PHẦN | Xem #8; `specs/*/test-report.md` ghi test bổ sung sau ("MỚI") | Không có bằng chứng TDD |
| 41 | Phụ lục A: Mock/Setup/Verify/It.IsAny | Bảng Mockito tương đương | ĐÃ LÀM | `any()`, `eq()`, `isNull()`, `anyString()`: `T/controller/QuestionControllerTest.java:62-75`, `PasswordResetIntegrationTest.java:91` | |
| 42 | Phụ lục B: NullReference do quên Setup mock | Hiểu hậu quả | KHÔNG ÁP DỤNG | Java: mock mặc định trả null/rỗng tương tự; không có test riêng cho điều này | Là mục khắc phục lỗi, không phải yêu cầu code |
| 43 | Phụ lục B: Test chậm do gọi DB/API thật | Mock đầy đủ phụ thuộc ngoài | MỘT PHẦN | API ngoài đều mock (`conventions.md:14,19`); DB thật qua Postgres cho 40 file tích hợp | Chủ ý (integration), nhưng làm bộ test cần DB |
| 44 | Phụ lục C: Tài liệu tham khảo | (Thông tin) | KHÔNG ÁP DỤNG | | |
| 45 | Mục 0 Mục tiêu: Service + Controller thực tế | Test tầng Service và Controller | ĐÃ LÀM | Service: `T/service/AuthServiceTest.java`, `QuestionServiceTest.java`, `AdminRoleServiceTest.java`, `PasswordResetServiceTest.java`, `MailServiceTest.java`; Controller: `T/controller/QuestionControllerTest.java` + 25 file `*IntegrationTest` | |
| 46 | Test frontend | (Tài liệu không đề cập; hỏi riêng của dự án) | CHƯA LÀM | `R/frontend/package.json` không có script test/vitest; không có `*.test.*`/`*.spec.*` trong `R/frontend/src` | |

#### Tổng hợp theo trạng thái (46 mục)
- ĐÃ LÀM (kể cả "tương đương"): 25
- MỘT PHẦN: 16
- CHƯA LÀM: 2 (#29 Branch Protection chưa kiểm được; #46 test frontend)
- KHÔNG ÁP DỤNG: 3 (#26, #42, #44)

#### Còn thiếu / nên bổ sung
- Chưa có số % coverage thật: `backend/target/site/jacoco` chưa được tạo; chạy `./mvnw verify` (cần Postgres) hoặc đọc artifact `jacoco-report` trên CI rồi ghi số vào docs/knowledge; cân nhắc đặt ngưỡng `check` sau khi có số.
- Frontend chưa có test nào (không có vitest/jest, CI chỉ lint + build); thêm Vitest + bước `npm test` vào `ci.yml:94-95`.
- Chưa xác nhận Branch Protection bắt buộc job `backend` PASS trước khi merge (cài đặt trên GitHub, không có trong repo).
- Ghi quy ước test vào `docs/knowledge/conventions.md`: mẫu AAA (comment hoặc khoảng trắng), mẫu đặt tên (hiện camelCase hành vi, lẫn Anh/Việt không dấu), khi nào dùng unit thuần vs tích hợp.
- Tăng unit thuần (chỉ ~19/79 file) cho các controller/service hiện chỉ có test tích hợp; chỉ 1 controller (`QuestionController`) có unit test riêng; kim tự tháp đang ngược.
- Mở rộng `@ParameterizedTest` (hiện 8) cho các nhóm test lặp lại; cân nhắc `@DisplayName` nếu muốn tên dễ đọc.
- Giảm `Thread.sleep` (`EvaluationAsyncIntegrationTest.java:55`) và `Instant.now()` trong test bằng Clock/Awaitility.
- Cô lập dữ liệu tích hợp (rollback/Testcontainers) thay vì dùng ngày riêng trên DB chung; kiểm chạy ngẫu nhiên thứ tự để chứng minh độc lập.


---

## B. Kiểm thử API

Nguồn tài liệu: `huong_dan_kiem_thu_api.pdf`

### Đối chiếu "Hướng dẫn kiểm thử API" với dự án interview-practice-ai

Repo: C:\Users\Admin\.vscode\Interview-ai-project\interview-practice-ai (Java 21, Spring Boot, JUnit5 + MockMvc, Postgres thật).
Ánh xạ công cụ: WebApplicationFactory/HttpClient = `@SpringBootTest` + `@AutoConfigureMockMvc` + `MockMvc`; EF InMemory = Postgres thật (service CI `postgres:16`) + dọn dữ liệu bằng JdbcTemplate; Swagger = springdoc (KHÔNG có); Postman/k6 = không có file nào.
Số liệu đếm bằng lệnh (đường dẫn gốc `backend/src/test/java/com/example/interviewpractice/`, viết tắt `T/`):
- 79 file .java trong backend/src/test; 532 chú thích @Test/@ParameterizedTest toàn bộ.
- 11 file khai báo trực tiếp `@SpringBootTest`; cộng các lớp `extends AbstractSessionApiTest` thì có 39 file chạy context Spring đầy đủ (237 @Test, gồm cả vài test service/repository dùng context, không toàn là test HTTP). Chỉ 5 file có cả @SpringBootTest và MockMvc trực tiếp (phần còn lại dùng MockMvc qua lớp cha). 2 file dùng MockMvc standalone (không context): QuestionControllerTest, GlobalExceptionHandlerTest.
- Số lần assert mã HTTP trong test (grep `status().isXxx()`): 200:95, 400:58, 403:28, 404:21, 401:20, 409:15, 204:6, 201:5, 202:4, 503:3, 415:1, 429:1, 405:1, 500:1.
- Chưa chạy test nào (theo yêu cầu không build); số test đạt/không là "chưa kiểm" trong phiên này.

| # | Mục trong tài liệu | Yêu cầu | Trạng thái | Bằng chứng (file:dòng, tên test) | Ghi chú/thiếu gì |
|---|---|---|---|---|---|
| 1 | 1.1 | Gửi request trực tiếp vào endpoint, kiểm mã HTTP, cấu trúc, giá trị dữ liệu, thời gian phản hồi | MỘT PHẦN | `T/controller/PracticeSessionCreateIntegrationTest.java:32` (isCreated + jsonPath); `T/controller/AuthorizationIntegrationTest.java:95` | Kiểm mã + body có; KHÔNG kiểm thời gian phản hồi |
| 2 | 1.2 | Có tầng Integration/API giữa Unit và E2E | ĐÃ LÀM | `T/controller/AbstractSessionApiTest.java:26-27` (@SpringBootTest + @AutoConfigureMockMvc), 39 file/237 @Test | Có thêm unit test (service/security/util) |
| 3 | 1.3 | Functional Testing | ĐÃ LÀM | `T/controller/QuestionApiIntegrationTest.java`, `PracticeSessionCreateIntegrationTest.java`, `HistoryControllerIntegrationTest.java` | |
| 4 | 1.3 | Integration Testing với DB/service khác | ĐÃ LÀM | Postgres thật: `.github/workflows/ci.yml:20-33` (service postgres:16); `AbstractSessionApiTest.java:23` ("Postgres thật, S3 được mock"); `T/service/EvaluationPipelineIntegrationTest.java` | AudioStorage/Gemini bị mock (`@MockitoBean AudioStorage` dòng 47) |
| 5 | 1.3 | Contract Testing theo OpenAPI | MỘT PHẦN | `docs/api/openapi.yaml` (3272 dòng, v0.4.0); `T/controller/QuestionControllerTest.java:48` `listUsesDefaultsAndReturnsOpenApiPageShape`; `T/service/QuestionServiceTest.java:66` | Chỉ vài test kiểm hình dạng theo OpenAPI bằng tay; không có kiểm tự động toàn bộ response so với openapi.yaml (không có validator/schema) |
| 6 | 1.3 | Security Testing (xác thực, phân quyền, injection, rate limit) | MỘT PHẦN | `T/controller/AuthorizationIntegrationTest.java` (15 test); `T/service/InjectionHandlingTest.java` (chưa kiểm nội dung: tên gợi ý chống prompt-injection, không chắc là SQL injection) | Không thấy test SQL injection/XSS cho tham số API |
| 7 | 1.3 | Performance/Load Testing | CHƯA LÀM | Không có file k6/JMeter/Gatling/.jmx | Xem mục 34-36 |
| 8 | 2.1 | Cài Postman | CHƯA LÀM | `README.md:20` chỉ liệt kê "Git (GitHub), Jira, Postman" trong bảng công cụ | Không có bằng chứng dùng thực tế |
| 9 | 2.2 | Tạo request đầu tiên (GET) | CHƯA LÀM | Không có collection/.http trong repo (find ngoài node_modules/worktrees: không ra gì) | |
| 10 | 2.3 | Collection nhóm request theo controller, có thư mục Auth | CHƯA LÀM | Không có file `*postman*` | |
| 11 | 2.4 | Biến môi trường baseUrl, token | CHƯA LÀM | Không có | |
| 12 | 2.5 | Test script pm.test: mã, thời gian <500ms, cấu trúc, lưu token | CHƯA LÀM | Không có | Phần tương đương tự động có ở MockMvc (mục 17-30) |
| 13 | 2.5 | Collection Runner / Newman trong quy trình | CHƯA LÀM | Không có; `ci.yml` không gọi newman | |
| 14 | 3.1 | Swagger/OpenAPI sinh UI từ code | CHƯA LÀM | `backend/pom.xml` không có springdoc/swagger (grep); `backend/src/main` không có cấu hình swagger/api-docs | Có spec viết tay `docs/api/openapi.yaml`, không phục vụ qua UI |
| 15 | 3.2 | Truy cập /swagger-ui | CHƯA LÀM | Không có endpoint; `SecurityConfig` (`backend/src/main/java/com/example/interviewpractice/config/SecurityConfig.java:49-52`) không mở đường dẫn swagger | Có thể xem openapi.yaml bằng công cụ ngoài (chưa kiểm) |
| 16 | 3.3 | Try it out / Execute | KHÔNG ÁP DỤNG | Do chưa có Swagger UI (mục 14) | Hệ quả của mục 14 |
| 17 | 4.1 | Integration test đi qua đầy đủ Middleware/Routing/Auth/Model Binding | ĐÃ LÀM | `T/controller/MultipartErrorHandlingTest.java:35` (`RANDOM_PORT`, server thật); MockMvc + filter chain thật ở `AbstractSessionApiTest` | MockMvc có đi qua Security filter chain thật |
| 18 | 4.2 | Thiết lập dự án integration test (xunit + Mvc.Testing) | ĐÃ LÀM (tương đương) | `backend/pom.xml:112-125` (starter-data-jpa-test, security-test, webmvc-test) | Cùng module `backend`, không tách dự án test riêng (chuẩn Maven) |
| 19 | 4.3 | GET tồn tại -> 200 + đúng dữ liệu | ĐÃ LÀM | `T/controller/QuestionApiIntegrationTest.java` (nhiều test GET, jsonPath); `T/controller/AuthorizationIntegrationTest.java:84-90` `questionEndpointNeedsToken` (200 cho owner/admin) | |
| 20 | 4.3 | GET không tồn tại -> 404 | ĐÃ LÀM | 21 lần `isNotFound()` (ví dụ `T/controller/*`) | Chưa mở từng dòng để liệt kê; đếm bằng grep |
| 21 | 4.3 | POST hợp lệ -> 201 Created + header Location | MỘT PHẦN | 201: `T/controller/PracticeSessionCreateIntegrationTest.java:32`, `QuestionApiIntegrationTest.java:126`, `AdminOperationsIntegrationTest.java:71` | Không có assert header `Location` (grep `Location` trong test: 0; chỉ `Allow` ở `GlobalExceptionHandlerTest.java:88`); chưa kiểm main có đặt Location hay không |
| 22 | 4.3 | Không mock Controller/Repository, chạy pipeline HTTP thật | ĐÃ LÀM | `AbstractSessionApiTest.java:26-47`: repo thật, chỉ mock `AudioStorage` | |
| 23 | 4.4 | Dùng DB test riêng thay DB thật (in-memory) | MỘT PHẦN | Dùng Postgres thật qua `DATABASE_URL` (`T/../resources/config/application.yml:1` + `ci.yml:36`); không dùng H2/Testcontainers (grep testcontainers: không có trong pom/test/CI) | Cùng một DB thật cục bộ cho dev + test nếu đặt `DATABASE_URL` trùng DB dev; docs/ci-cd.md:47 hướng dẫn `docker run postgres:16`. Không có profile/DB riêng bắt buộc; nên dùng Testcontainers hoặc schema riêng |
| 24 | 5.1 | Đăng nhập lấy JWT, gắn `Authorization: Bearer` | ĐÃ LÀM | `T/controller/AuthorizationIntegrationTest.java:77-82`; token sinh bằng `JwtService` trong `AbstractSessionApiTest` (dùng `jwtService`, dòng ~46); `T/controller/PasswordResetIntegrationTest.java:105` có `login(...)` qua HTTP | |
| 25 | 5.2 | Không token -> 401 | ĐÃ LÀM | `T/controller/AuthorizationIntegrationTest.java:77` `authenticatedEndpointNeedsToken`, `:92` `unauthorizedResponseHasErrorBody` (jsonPath code=UNAUTHORIZED), `:133` `adminEndpointsRejectAnonymousWith401` | 20 lần `isUnauthorized()` |
| 26 | 5.2 | Sai quyền -> 403 | ĐÃ LÀM | `:140` `adminEndpointsDenyCandidateWith403`, `:104` `sessionOfAnotherUserIsDeniedButOwnerAllowed`, `:229` `forbiddenResponseHasErrorBody` (code=FORBIDDEN); `AdminRoleApiIntegrationTest`, `AdminUserApiIntegrationTest` | 28 lần `isForbidden()` |
| 27 | 5.2 | Mỗi role/permission có test "được phép" + "bị từ chối" | ĐÃ LÀM | `:147` `adminEndpointsAllowAdmin`; `:156` `customRoleWithOnlyAnalyticsReadCanReadAnalyticsButNotWriteQuestions`; `:169` `...QuestionsRestore...`; `:179` `...QuestionsWrite...`; `:188` `adminPathWithoutSpecificRuleIsDeniedEvenForAdmin`; `:198` `roleChangeInDatabaseTakesEffectOnNextRequest`; `T/controller/RbacMigrationIntegrationTest.java` | Quy tắc ở `SecurityConfig.java:53-78`. Chưa kiểm mọi permission có đủ cặp test |
| 28 | 5.2/App.B | Token sai / hết hạn / sai chữ ký / sai Bearer | MỘT PHẦN | Sai: `AuthorizationIntegrationTest.java:98` `invalidTokenGets401` (HTTP). Hết hạn/sai chữ ký/hỏng: `T/security/JwtServiceTest.java:47` `tokenIsValidJustBeforeExpiryAndRejectedAfter`, `:55` `tokenSignedWithAnotherSecretIsRejected`, `:62` `malformedTokenIsRejected`. Không có header Bearer: `T/security/JwtAuthenticationFilterTest.java:140` `missingOrNonBearerHeaderIsAnonymous` | Hết hạn/sai chữ ký chỉ ở mức unit (JwtService), chưa thấy test HTTP gửi token hết hạn nhận 401 |
| 29 | 5.2 | Tài khoản bị khóa/xóa vẫn có token | ĐÃ LÀM (ngoài tài liệu) | `AuthorizationIntegrationTest.java:209` `lockedAdminGets401EvenWithValidToken`; `JwtAuthenticationFilterTest.java:111,119` | |
| 30 | 5.3 | Rate limiting: gửi nhiều request liên tiếp, nhận 429 | MỘT PHẦN | Không có rate limiter chung (grep bucket4j/resilience4j/RateLimit trong main/pom: 0). Có giới hạn nghiệp vụ trả 429: đăng nhập sai 5 lần `AuthService.java:34,102` (`ACCOUNT_LOCKED`), test `T/service/AuthLoginConcurrencyTest.java:53` + `T/controller/PasswordResetIntegrationTest.java:105`; `EvaluationService.java:107,114` (`TOO_MANY_PROCESSING`, `DAILY_LIMIT_EXCEEDED`), test `T/service/EvaluationUserLimitTest.java:31`, `EvaluationDailyLimitTest.java:36` | Chỉ 1 chỗ assert 429 qua HTTP (`PasswordResetIntegrationTest:105`); không có giới hạn theo IP/toàn cục |
| 31 | 5.3 | Chống tấn công cơ bản (brute-force, lộ email, CSRF/CORS) | MỘT PHẦN | Brute-force: khóa tài khoản (trên). Chống dò email: `AuthService.java:95` băm giả khi không có user. CSRF tắt `SecurityConfig.java:46`; CORS: comment `:44` (chưa kiểm cấu hình) | Không có test cho CORS/CSRF/header bảo mật |
| 32 | 6.1 | Hiểu/đưa Load Testing vào đồ án | CHƯA LÀM | Không có script/báo cáo tải trong `docs/`, `specs/` (grep k6/load test/jmeter: không ra) | |
| 33 | 6.2 | Script k6 (vus, duration, check status & <300ms), chạy `k6 run` | CHƯA LÀM | Không có `*k6*` | Nên có `scripts/k6/*.js` cho /auth/login, /questions, /history |
| 34 | 6.2 | Đọc p95/p99, req/s, tìm bottleneck | CHƯA LÀM | Không có số liệu | Có `GlobalExceptionHandler` xử lý khóa/hàng đợi chấm đầy (503, `T/controller/PracticeSessionEvaluateQueueFullIntegrationTest.java:34`) nhưng đó là test đúng/sai, không phải đo tải |
| 35 | 6.2 | Kiểm thử đồng thời (gần với tải) | MỘT PHẦN (ngoài tài liệu) | `T/service/AuthLoginConcurrencyTest.java`, `EvaluateConcurrencyTest.java`, `T/controller/AdminConcurrencyIntegrationTest.java` | Kiểm race condition, không đo hiệu năng |
| 36 | 7.1 | Test cả thành công và mã lỗi 400/401/403/404/409/500 | ĐÃ LÀM | 400:58, 401:20, 403:28, 404:21, 409:15, 500: `T/exception/GlobalExceptionHandlerTest.java:64`; còn 405 `:87`, 415 `:95`, 503, 429 | Đủ 6 mã tài liệu nêu |
| 37 | 7.1 | Dữ liệu test độc lập với dữ liệu thật | MỘT PHẦN | `AbstractSessionApiTest` tạo user/question riêng (`owner`, `other`) rồi xóa; `ci.yml:20-33` DB dùng một lần | Không có cơ chế chặn chạy nhầm lên DB dev/production (chỉ biến `DATABASE_URL`); xem mục 23 |
| 38 | 7.1 | Tự động hóa test vào CI/CD | ĐÃ LÀM | `.github/workflows/ci.yml:18-52` (`./mvnw -B verify` trên mỗi push main và PR, JaCoCo); `docs/ci-cd.md:9,47` | CI frontend chỉ lint+build, không test |
| 39 | 7.1 | Kiểm tra cấu trúc response (schema), không chỉ status | MỘT PHẦN | 27 file dùng `jsonPath` (457 lần), ví dụ `AuthorizationIntegrationTest.java:95`, `AdminRoleApiIntegrationTest.java:208` | Kiểm từng field, không có kiểm schema/OpenAPI đầy đủ; `T/service/ai/LlmPointsSchemaTest.java` là schema của LLM, không phải API |
| 40 | 7.1 | Cleanup dữ liệu sau test | ĐÃ LÀM | `AbstractSessionApiTest.java:69-73` `@AfterEach cleanUp()` xóa theo thứ tự khóa ngoại; `AuthorizationIntegrationTest.java:47` `removeAdmin` | |
| 41 | 7.2 | Không chỉ test happy path | ĐÃ LÀM | Nhiều test lỗi: 58 isBadRequest; `T/dto/RegisterRequestValidationTest.java`; `T/exception/GlobalExceptionHandlerTest.java` | |
| 42 | 7.2 | Test độc lập thứ tự/dữ liệu cũ | MỘT PHẦN | `@BeforeEach` tạo dữ liệu mới, `@AfterEach` dọn (`AbstractSessionApiTest.java:69`) | Chưa kiểm thứ tự chạy ngẫu nhiên; khả năng rò dữ liệu nếu test fail giữa chừng là chưa kiểm |
| 43 | 7.2 | Không test trên production | ĐÃ LÀM | Test dùng `DATABASE_URL` + khóa giả (`ci.yml:36-42`, `resources/config/application.yml:1-14`); `docs/ci-cd.md:47` | `deploy/`, `cd.yml` không chạy test API |
| 44 | 7.2 | Kiểm Content-Type / cấu trúc JSON | MỘT PHẦN | `AdminAnalyticsIntegrationTest.java:175` `contentTypeCompatibleWith("text/csv")`; 415: `GlobalExceptionHandlerTest.java:95` | Chưa thấy assert `application/json` cho response thường (grep `contentType` 67 lần chủ yếu là request) |
| 45 | 7.2 | Kiểm thử phân quyền | ĐÃ LÀM | xem mục 25-27 | |
| 46 | Phụ lục A | 200 cho GET/PUT thành công | ĐÃ LÀM | 95 `isOk()` | |
| 47 | Phụ lục A | 201 cho POST tạo mới | ĐÃ LÀM | `PracticeSessionCreateIntegrationTest.java:32`, `QuestionApiIntegrationTest.java:126` | Có thêm 202 Accepted cho chấm điểm bất đồng bộ (4 lần) |
| 48 | Phụ lục A | 204 cho DELETE | ĐÃ LÀM | `QuestionApiIntegrationTest.java:369,413`, `AdminFigmaApiIntegrationTest.java:117,139,284`, `AdminOperationsIntegrationTest.java:102` | |
| 49 | Phụ lục A | 400 dữ liệu không hợp lệ | ĐÃ LÀM | 58 lần; `T/dto/RegisterRequestValidationTest.java` | |
| 50 | Phụ lục A | 401 chưa đăng nhập/token sai | ĐÃ LÀM | `SecurityConfig.java:80-81` entryPoint trả ErrorResponse; test mục 25 | |
| 51 | Phụ lục A | 403 không đủ quyền | ĐÃ LÀM | `GlobalExceptionHandler.java:49` (AccessDeniedException); test mục 26 | |
| 52 | Phụ lục A | 404 | ĐÃ LÀM | 21 lần | |
| 53 | Phụ lục A | 409 xung đột | ĐÃ LÀM | `AdminUserApiIntegrationTest.java:198,202` (CANNOT_LOCK_SELF/ADMIN), `AdminRoleApiIntegrationTest.java:208`; `EvaluationService.java:55` SESSION_ALREADY_SCORED | |
| 54 | Phụ lục A | 429 rate limit | MỘT PHẦN | mục 30 | 429 dùng cho khóa tài khoản/hạn mức, đúng ý nghĩa "vượt giới hạn" |
| 55 | Phụ lục A | 500 + log chi tiết | ĐÃ LÀM | `GlobalExceptionHandler.java:63` `@ExceptionHandler(Exception.class)`; `GlobalExceptionHandlerTest.java:64` | Chưa kiểm log có chi tiết hay không |
| 56 | Phụ lục B | Postman SSL tự ký | KHÔNG ÁP DỤNG | Không dùng Postman; backend chạy HTTP cục bộ (chưa kiểm cấu hình SSL) | |
| 57 | Phụ lục B | Khai báo `public partial class Program` | KHÔNG ÁP DỤNG | Spring Boot không cần; `T/BackendApplicationTests.java:6` `@SpringBootTest` là tương đương | |
| 58 | Phụ lục B | Test PASS cục bộ nhưng FAIL CI: cấu hình môi trường (appsettings.Testing.json) | ĐÃ LÀM (tương đương) | `backend/src/test/resources/config/application.yml` (giá trị giả cho test), `ci.yml:36-42` env; `docs/ci-cd.md:47` lưu ý `TZ=UTC` | |
| 59 | Phụ lục B | 401 dù đã gắn token: hết hạn hoặc thiếu "Bearer " | MỘT PHẦN | `JwtAuthenticationFilterTest.java:140`; `JwtServiceTest.java:47`; `AuthorizationIntegrationTest.java:98` (token sai) | Không có test HTTP "token hết hạn" riêng; không có test thiếu dấu cách sau Bearer |
| 60 | Phụ lục B | So sánh JSON theo property thay vì chuỗi thô | ĐÃ LÀM | `jsonPath(...)` 457 lần / 27 file | |
| 61 | Phụ lục C | Tài liệu tham khảo | KHÔNG ÁP DỤNG | Chỉ là danh sách liên kết | |

#### Tổng kết số mục theo trạng thái (61 mục, đếm bằng lệnh từ cột Trạng thái)
- ĐÃ LÀM (gồm "tương đương"): 30
- MỘT PHẦN: 15
- CHƯA LÀM: 12
- KHÔNG ÁP DỤNG: 4

#### Còn thiếu / nên bổ sung
- Chưa có Swagger UI: thêm `springdoc-openapi-starter-webmvc-ui` (hoặc phục vụ `docs/api/openapi.yaml`), mở đường dẫn `/swagger-ui/**` và `/v3/api-docs/**` trong `SecurityConfig` chỉ cho profile dev.
- Chưa có Postman collection + biến môi trường (baseUrl, token) + test script, và Newman trong CI; có thể sinh từ `openapi.yaml`.
- Chưa có load test k6 (vd `scripts/k6/login-and-questions.js`: 50 VUs/30s, ngưỡng p95<300ms) và chưa có số liệu p95/p99, req/s.
- Rate limiting chỉ theo nghiệp vụ (5 lần đăng nhập sai, hạn mức chấm/ngày); chưa có giới hạn theo IP/toàn cục và chỉ 1 test HTTP assert 429 (`PasswordResetIntegrationTest.java:105`).
- Thiếu test HTTP cho token hết hạn (chỉ unit `JwtServiceTest:47`), thiếu test header Authorization sai tiền tố "Bearer".
- Không có contract test tự động so response với `openapi.yaml`; chưa assert header `Location` của 201 và Content-Type JSON.
- Chưa dùng Testcontainers/DB test tách biệt; test dựa vào Postgres ngoài qua `DATABASE_URL` (rủi ro chạy nhầm lên DB dev).
- Chưa có test SQL injection/XSS cho tham số API và test CORS/CSRF/header bảo mật.


---

## C. Phân quyền RBAC

Nguồn tài liệu: `huong_dan_phan_quyen_rbac.pdf`

### Đối chiếu "Hướng dẫn phân quyền RBAC" với dự án interview-practice-ai

Gốc repo: C:\Users\Admin\.vscode\Interview-ai-project\interview-practice-ai. Viết tắt: BE = backend/src/main/java/com/example/interviewpractice, MIG = backend/src/main/resources/db/migration, T = backend/src/test/java/com/example/interviewpractice.
Ánh xạ ASP.NET -> Spring: [Authorize(Roles)] ~ hasRole; [Authorize(Policy)] ~ hasAuthority trong SecurityConfig (dự án KHÔNG dùng @PreAuthorize); ClaimTypes.Role/permission claim ~ GrantedAuthority; AuthorizationHandler động ~ AuthorityLoader + JwtAuthenticationFilter; HasData seed ~ migration Flyway; Global Query Filter ~ không có.
Mức tin cậy: đọc trực tiếp code, chưa chạy test (không build theo yêu cầu).

| # | Mục trong tài liệu | Yêu cầu | Trạng thái | Bằng chứng (file:dòng) | Ghi chú/thiếu gì |
|---|---|---|---|---|---|
| 1 | 1.1 | Phân biệt Authentication/Authorization; xác thực trước phân quyền | ĐÃ LÀM | BE/config/SecurityConfig.java:47-48,85 (jwtFilter addFilterBefore, rồi authorizeHttpRequests); BE/security/JwtAuthenticationFilter.java:40-52 | Filter xác thực chạy trước luật quyền |
| 2 | 1.2/1.3 | Chọn mô hình RBAC (quyền gán cho role, user gán role) | ĐÃ LÀM | MIG/V6__rbac.sql:1-2,31-38; docs/rbac.md:1-10 | |
| 3 | 2.1/3.1 | Bảng Users | ĐÃ LÀM | MIG/V1__init.sql (bảng users, chưa đọc từng dòng); docs/architecture/Data_Dictionary.md:32 | Có thêm cột legacy users.role (V6__rbac.sql:1-2) |
| 4 | 3.1/3.3 | Bảng Roles (Id, Name/Code, UNIQUE) | ĐÃ LÀM | MIG/V6__rbac.sql:3-8 (id uuid, code UNIQUE, name) | Dùng code + name thay vì Name + Description; khác biệt nhỏ |
| 5 | 3.1/3.3 | Bảng Permissions (Id, Code UNIQUE, Description) | ĐÃ LÀM | MIG/V6__rbac.sql:10-15 | Khớp mẫu |
| 6 | 3.1/3.3 | UserRoles khoá chính kép, FK | ĐÃ LÀM | MIG/V6__rbac.sql:17-24 (PK(user_id,role_id), FK CASCADE, index role_id); BE/entity/User.java:58-61 (@ManyToMany @JoinTable user_roles) | |
| 7 | 3.1/3.3 | RolePermissions khoá chính kép, FK | ĐÃ LÀM | MIG/V6__rbac.sql:26-33 | |
| 8 | 2.2 | Quan hệ nhiều-nhiều 2 chiều; một user nhiều role | ĐÃ LÀM | MIG/V6__rbac.sql:17-33; BE/entity/User.java:61 (Set<Role>); BE/service/AdminRoleService.java:56-92 (thay tập role); T/controller/AdminRoleApiIntegrationTest.java:185 | Thực tế chỉ có 2 role seed, nhưng mô hình hỗ trợ nhiều |
| 9 | 3.3 mẹo | Đặt tên permission "tainguyen.hanhdong" | ĐÃ LÀM | MIG/V6__rbac.sql:41-49 (questions.read, users.lock...); BE/security/Permissions.java:14-27 | |
| 10 | 3.2/Data dict | Tài liệu hoá sơ đồ RBAC trong ERD/Data Dictionary | MỘT PHẦN | docs/rbac.md:3-9 mô tả đủ; docs/architecture/Data_Dictionary.md:32 chỉ có cột users.role; docs/architecture/ERD.md:21 chỉ `varchar role` (grep không thấy roles/permissions/user_roles/role_permissions) | ERD và Data Dictionary chưa cập nhật 4 bảng RBAC; còn mô tả mô hình cũ |
| 11 | 2.3 | Least Privilege: role chỉ có quyền cần thiết | ĐÃ LÀM | MIG/V6__rbac.sql:51-53 (CANDIDATE chỉ questions.read, sessions.own); docs/rbac.md:57 | |
| 12 | 2.3 | Separation of Duties (tách quyền nhạy cảm nhiều role) | MỘT PHẦN | docs/rbac.md:80-82 (tự nhận chưa có quy tắc "không gán role nhiều quyền hơn mình"); BE/service/AdminRoleService.java:68-73 (chặn tự bỏ ADMIN); BE/service/AdminUserService (khoá admin, chưa kiểm dòng) | Chỉ có 1 role quản trị chứa mọi permission; chưa tách role (vd người duyệt câu hỏi vs người quản user) |
| 13 | 2.3/6.1 | Explicit over Implicit: quyền khai báo rõ | ĐÃ LÀM | BE/security/Permissions.java:9-27; BE/config/SecurityConfig.java:53-76 | Quyền khai báo tập trung, không suy luận ngầm |
| 14 | 4.1 | Role-based Authorize đơn giản | KHÔNG ÁP DỤNG (cố ý không dùng) | grep hasRole/@PreAuthorize/@EnableMethodSecurity trong main/java: không có | Dự án chọn kiểm theo permission thay vì tên role (docs/rbac.md:59) |
| 15 | 4.1 hạn chế | Không hard-code tên role ở nhiều nơi | MỘT PHẦN | BE/service/AdminRoleService.java:68,78 dùng hằng Role.ADMIN; BE/security/JwtService.java:49, JwtAuthenticationFilter.java:48 và FE frontend/src/auth/AuthContext.jsx:43 vẫn dùng cột legacy role === 'ADMIN' | Hằng Role.ADMIN tập trung nhưng còn phụ thuộc cột users.role cũ (được đồng bộ ở AdminRoleService.java:78) |
| 16 | 4.2 | Đưa role vào JWT (claims) | MỘT PHẦN | BE/security/JwtService.java:46-52 (claim email, role legacy, sub, exp); JwtService.java:74-77 chỉ đọc id/email/role | Role trong JWT chỉ là cột legacy ADMIN/CANDIDATE, chỉ để thông tin; không có claim permission. Cố ý: quyền nạp từ DB mỗi request (JwtAuthenticationFilter.java:47). Khác mẫu có chủ đích |
| 17 | 4.2 | JWT có hạn, ký bằng khoá bí mật | ĐÃ LÀM | BE/security/JwtService.java:29-41,50-51,66-72 (HS256, khoá >=32 byte, kiểm exp); application.yml expiration-hours: 24 | Mẫu 2 giờ, dự án 24 giờ (giảm rủi ro nhờ nạp quyền từ DB và kiểm status mỗi request) |
| 18 | 4.3/4.3.2 | Policy theo permission, gắn vào endpoint | ĐÃ LÀM (tương đương) | BE/config/SecurityConfig.java:53-76 (hasAuthority(Permissions.X) theo đường dẫn+method); BE/security/Permissions.java | Dùng request matcher tập trung thay vì annotation trên từng controller |
| 19 | 4.3.1 | Đăng ký policy tập trung | ĐÃ LÀM (tương đương) | BE/config/SecurityConfig.java:41-87 | |
| 20 | 4.4 | Handler kiểm quyền động từ DB, đổi quyền không cần build | ĐÃ LÀM (tương đương) | BE/security/AuthorityLoader.java:26-35; BE/repository/UserRepository.java:28-31 (1 truy vấn join role+permission); JwtAuthenticationFilter.java:47-50; T/controller/AuthorizationIntegrationTest.java:198-199 (roleChangeInDatabaseTakesEffectOnNextRequest) | Không có PermissionHandler riêng nhưng tác dụng tương đương; tốn 1 truy vấn DB mỗi request (không cache), chấp nhận được |
| 21 | 4.4 | Thêm permission/role mới chỉ qua dữ liệu | MỘT PHẦN | docs/rbac.md:36-44 (quy trình: migration + hằng + SecurityConfig); MIG/V8:21-26, V9:2-7, V10:2-6, V11:41-45 | Thêm permission mới vẫn phải sửa code (Permissions + SecurityConfig). Gán role cho user có API; tạo role / đổi permission của role chưa có API (docs/rbac.md:72) |
| 22 | 5.1 | Thiết kế role/permission cho miền bài toán | ĐÃ LÀM | docs/rbac.md:12-22 (ma trận); MIG/V6__rbac.sql:41-53; 14 permission trong Permissions.java:14-27 | 2 role (CANDIDATE, ADMIN) |
| 23 | 5.2 | Seed role, permission, role_permission ban đầu | ĐÃ LÀM | MIG/V6__rbac.sql:35-61; migration bổ sung V8:21-26, V9:2-7, V10:2-6, V11:41-45; T/controller/RbacMigrationIntegrationTest.java:20,29,36 | Seed qua Flyway (không sửa migration cũ) |
| 24 | 5.3 | Áp dụng controller cho nghiệp vụ chính (admin) | ĐÃ LÀM | BE/config/SecurityConfig.java:53-76; docs/rbac.md:24-27 | |
| 25 | 5.3 / 7.2 | Row-level: user chỉ truy cập dữ liệu của mình | ĐÃ LÀM | BE/service/SessionAccess.java:26-29 (404 nếu không có, 403 nếu không phải chủ); T/controller/AuthorizationIntegrationTest.java:104-105; T/controller/PracticeSessionAccessIntegrationTest.java; HistoryService (docs/rbac.md:24-27, chưa đọc dòng) | Quyền sessions.own nạp vào authority nhưng endpoint ứng viên chỉ yêu cầu đăng nhập (docs/rbac.md:24-27); row-level kiểm ở service |
| 26 | 5.1 | Permission sessions.own/questions.read thực sự được enforce | MỘT PHẦN | BE/security/Permissions.java:14,23 khai báo nhưng không có hasAuthority tương ứng trong BE/config/SecurityConfig.java:48-79 (anyRequest().authenticated()) | Hai permission của CANDIDATE chỉ "trang trí"; thu hồi chúng không chặn được gì |
| 27 | 6.1 | Role phân cấp (hierarchy) | CHƯA LÀM | grep RoleHierarchy/parent_role: không có trong main | Không cần với 2 role; ADMIN được cấp toàn bộ permission trực tiếp (V6:55-56) |
| 28 | 6.2 | Permission/role động qua giao diện quản trị | MỘT PHẦN | BE/service/AdminRoleService.java (GET /admin/roles + PUT /admin/users/{id}/roles); frontend/src/pages/AdminUserDetail.jsx (RolesEditor, theo docs/knowledge/flows/admin.md) | Gán/thu hồi role có UI+API; tạo role mới / đổi permission của role chỉ qua migration (docs/rbac.md:72) |
| 29 | 6.3 | Multi-tenant RBAC (Tenants, UserRoles.TenantId, tenant_id trong JWT, query filter) | KHÔNG ÁP DỤNG | grep tenant trong main: không có kết quả; ứng dụng 1 tổ chức | Đúng phạm vi; nếu bị hỏi thì ghi là hướng mở rộng (docs/tien-do/Huong_Mo_Rong.md, chưa kiểm có nhắc) |
| 30 | 6.3.6 | Không tin TenantId từ client / test rò rỉ chéo tenant / log theo tenant | KHÔNG ÁP DỤNG | như #29 | Nguyên tắc tương đương "không tin client" xem #36 |
| 31 | 7.1 | Luôn kiểm quyền ở server | ĐÃ LÀM | BE/config/SecurityConfig.java:26-30,53-79; docs/rbac.md:58 | |
| 32 | 7.1/7.2 | Không chỉ ẩn nút ở UI | ĐÃ LÀM | frontend/src/auth/RequireAuth.jsx:12-17 (RequireAdmin hiện 403 ở UI) song song chặn thật ở BE; frontend/src/App.jsx:56 | UI chỉ tiện dùng; kiểm UI dựa trên role legacy, không theo permission |
| 33 | 7.1 | Role mặc định ít quyền nhất | ĐÃ LÀM | BE/service/AuthService.java:74-75 (user mới gán CANDIDATE); BE/entity/Role.java:27 ("Role mặc định khi đăng ký: ít quyền nhất"); BE/entity/User.java:56 | |
| 34 | 7.1 | Tách kiểm Role và kiểm Permission | ĐÃ LÀM | Chỉ kiểm theo permission: BE/config/SecurityConfig.java:53-76; docs/rbac.md:59 | |
| 35 | 7.1 | Audit log mọi thay đổi quyền (ai, gán gì, cho ai, khi nào) | ĐÃ LÀM | BE/service/AdminRoleService.java:84-91 (ASSIGN_ROLE/REVOKE_ROLE, entityType ROLE_ASSIGNMENT, detail before/after, actor admin.id()); MIG/V7__audit_detail.sql; T/controller/AdminRoleApiIntegrationTest.java:150,169,195 | Chỉ gán/thu hồi role cho user. Thay đổi permission của role làm bằng migration nên không có audit runtime. Cột "khi nào" lấy từ created_at của audit_logs (chưa kiểm dòng) |
| 36 | 7.1 | Test authorization: cả "được" lẫn "bị từ chối" | ĐÃ LÀM | T/controller/AuthorizationIntegrationTest.java:113-154 (ma trận endpoint x {không token, CANDIDATE, ADMIN}); :156-186 (role tuỳ biến chỉ có 1 permission); :188 (đường /admin/ chưa có luật bị từ chối); :209 (user bị khoá 401); T/controller/AdminRoleApiIntegrationTest.java:101-144; RbacMigrationIntegrationTest.java:20-36 | Ma trận ban đầu liệt kê questions/analytics; các endpoint thêm sau (audit, monitoring, operations, users) kiểm trong test riêng (AdminOperationsIntegrationTest, AdminMonitoringIntegrationTest, AdminUsersManagementIntegrationTest — chưa kiểm từng test có đủ ma trận 401/403/200) |
| 37 | Phụ lục B | 401 (chưa đăng nhập) vs 403 (thiếu quyền) phân biệt, có body lỗi | ĐÃ LÀM | BE/config/SecurityConfig.java:80-84 (entry point 401 UNAUTHORIZED, accessDeniedHandler 403 FORBIDDEN, ErrorResponse JSON); T/controller/AuthorizationIntegrationTest.java:92-96,133-147,229 | |
| 38 | Phụ lục B | Deny by default (đường chưa có luật) | ĐÃ LÀM | BE/config/SecurityConfig.java:77-79 (/admin/** denyAll, anyRequest().authenticated()); T/controller/AuthorizationIntegrationTest.java:188; AdminRoleApiIntegrationTest.java:144 | Ngoài /admin/** thì "authenticated" chứ không denyAll (hợp lý) |
| 39 | Phụ lục B | Thứ tự filter đúng, policy đăng ký trước khi build | ĐÃ LÀM | BE/config/SecurityConfig.java:85 (jwtFilter trước UsernamePasswordAuthenticationFilter); luật cụ thể trước luật chung :53-56,:77 | Khái niệm UseAuthentication/UseAuthorization là của ASP.NET, Spring tự cấu hình |
| 40 | Phụ lục B | Chuỗi role/permission khớp (hoa/thường, chính tả) | ĐÃ LÀM | BE/security/Permissions.java:9-12 hằng duy nhất; V6:41-49 khớp hằng; AuthorityLoader.java:129-132 | Không có test tự động đối chiếu hằng với bảng permissions (chưa kiểm RbacMigrationIntegrationTest đủ phủ 14 permission) |
| 41 | 7.2 | Không thu hồi quyền khi user đổi vai trò -> đổi có hiệu lực ngay | ĐÃ LÀM | BE/security/AuthorityLoader.java:111-114 (javadoc), JwtAuthenticationFilter.java:47; T/controller/AuthorizationIntegrationTest.java:198; AdminRoleApiIntegrationTest.java:150; khoá tài khoản có hiệu lực ngay JwtAuthenticationFilter.java:45, T AuthorizationIntegrationTest.java:209 | Quy trình rà soát định kỳ quyền: không có tính năng hay tài liệu (CHƯA LÀM, mức quy trình) |
| 42 | 7.2 | Permission quá chung chung (chỉ admin/user) | ĐÃ LÀM | BE/security/Permissions.java:14-27 (14 permission chi tiết tài nguyên.hành động); MIG/V6:41-49 | |
| 43 | 7.2 | Chống leo thang/khoá hệ thống khi đổi quyền (mở rộng) | ĐÃ LÀM (vượt tài liệu) | BE/service/AdminRoleService.java:68-73,80-83 (CANNOT_REVOKE_OWN_ADMIN, LAST_ADMIN); service/AdminRowLocks (khoá dòng chống deadlock, docs/rbac.md:46-49) | |
| 44 | 7.2 | Rò rỉ dữ liệu role tuỳ biến: "không gán role nhiều quyền hơn mình" | CHƯA LÀM | docs/rbac.md:80-82 (tự ghi nhận, chưa là lỗ hổng vì chỉ ADMIN có roles.manage) | Cần bổ sung nếu mở roles.manage cho role khác |
| 45 | Phụ lục A/C | Thuật ngữ/ tài liệu tham khảo | KHÔNG ÁP DỤNG | | Tài liệu tham chiếu, không phải yêu cầu |

#### Đếm theo trạng thái (45 mục)
- ĐÃ LÀM (gồm "tương đương" và "vượt tài liệu"): 31 (#1-9, 11, 13, 17-20, 22-25, 31-43; trừ các mục dưới)
- MỘT PHẦN: 8 (#10, 12, 15, 16, 21, 26, 28; cộng #41 phần quy trình rà soát tính trong ĐÃ LÀM)
- CHƯA LÀM: 2 (#27 phân cấp role, #44 chống gán role mạnh hơn)
- KHÔNG ÁP DỤNG: 4 (#14 hasRole cố ý không dùng, #29, #30, #45)
(Số liệu tính tay từ bảng; có thể lệch 1-2 do mục ghép.)

#### Còn thiếu / nên bổ sung
- Cập nhật docs/architecture/ERD.md và Data_Dictionary.md: thêm roles, permissions, user_roles, role_permissions, audit_logs.detail (hiện chỉ còn users.role).
- questions.read và sessions.own chưa được enforce ở SecurityConfig (anyRequest().authenticated()); hoặc gắn hasAuthority cho /questions/** và /sessions/**, hoặc ghi rõ là permission thông tin.
- Hết phụ thuộc cột legacy users.role ở JWT claim, JwtAuthenticationFilter (AuthUser) và frontend isAdmin (AuthContext.jsx:43); frontend nên dựa vào danh sách permission/role từ API thay vì chuỗi 'ADMIN'.
- Chưa có API tạo role mới / đổi permission của role, nên không có audit runtime cho thay đổi permission (mới ghi audit gán/thu hồi role).
- Bổ sung quy tắc "không gán role nhiều quyền hơn chính mình" trước khi cho role tuỳ biến giữ roles.manage (docs/rbac.md:80-82).
- Mở rộng ma trận test AuthorizationIntegrationTest:121-130 cho mọi endpoint /admin/** đã thêm (audit-logs, scoring-config, monitoring, users, operations, roles, password-reset) và thêm test tự động đối chiếu Permissions.java với bảng permissions.
- Không có quy trình/tài liệu rà soát định kỳ quyền (phụ lục 7.2) và không có tính năng xem "ai đang giữ role gì".
- Cân nhắc tách role quản trị (Separation of Duties): hiện ADMIN giữ toàn bộ permission.


---

## D. CI/CD

Nguồn tài liệu: `lms_huong_dan_cicd_github.pdf`

### Đối chiếu tài liệu CI/CD với dự án interview-practice-ai

Nguồn đối chiếu: ci.yml, cd.yml, backend/Dockerfile, deploy/docker-compose.yml, README.md, docs/ci-cd.md, docs/Trien_Khai.md, lệnh gh (chỉ đọc, ngày 2026-12-16). Đường dẫn gốc: C:\Users\Admin\.vscode\Interview-ai-project\interview-practice-ai

| # | Mục trong tài liệu | Yêu cầu | Trạng thái | Bằng chứng | Ghi chú/thiếu gì |
|---|---|---|---|---|---|
| 1 | 2.2 | Workflow đặt trong .github/workflows/*.yml | ĐÃ LÀM | .github/workflows/ci.yml, cd.yml | |
| 2 | 3.1/5.2 | Trigger push + pull_request vào main | ĐÃ LÀM | ci.yml:3-6 (push main; pull_request mọi nhánh) | PR không giới hạn nhánh đích, rộng hơn mẫu |
| 3 | 3.1/5.2 | checkout + setup-java 21 temurin + mvn test | ĐÃ LÀM | ci.yml:44-51 (`./mvnw -B verify`, Java 21 temurin) | Dùng verify (gồm test + JaCoCo) |
| 4 | 5.1 | Node: setup-node, cache npm, npm ci, lint, build/test | MỘT PHẦN | ci.yml:87-95 (Node 22, cache npm, ci, lint, build) | Frontend không có bước `npm test` (package.json chỉ có script lint, không có test) |
| 5 | Mục tiêu / 9.3 | CI có lint | ĐÃ LÀM | ci.yml:94 `npm run lint` (oxlint, frontend/package.json:11) | Backend Java không có lint (checkstyle/spotbugs) |
| 6 | 5.1/App.A | Cache dependency | ĐÃ LÀM | ci.yml:49 `cache: maven`; :91 `cache: npm`; :107-108 cache gha cho Docker | |
| 7 | 5.3 | Matrix build nhiều phiên bản | CHƯA LÀM | ci.yml không có `strategy.matrix` | Tài liệu đặt là kỹ thuật tuỳ chọn; dự án chỉ cần Java 21 cố định nên có thể ghi KHÔNG ÁP DỤNG kèm lý do |
| 8 | App.A / lỗi | Service container (DB cho test tích hợp) | ĐÃ LÀM (vượt mẫu) | ci.yml:22-34 postgres:16 + healthcheck | |
| 9 | 4.1 | Biến môi trường env | ĐÃ LÀM | ci.yml:35-42 env cấp job; cd.yml:124-126 env cấp workflow | Giá trị CI là giả, ghi chú rõ ci.yml:36 |
| 10 | 4.2 | Không ghi mật khẩu/khoá thật vào workflow | ĐÃ LÀM | ci.yml:36-42 chỉ giá trị giả (`ci`); .gitignore:2 loại .env; .env.example để trống khoá | Không có secret nào dùng thật |
| 11 | 4.2 | Dùng GitHub Secrets `${{ secrets.X }}` | MỘT PHẦN | cd.yml:144 dùng `secrets.GITHUB_TOKEN` (secret hệ thống). `gh secret list` trả rỗng (0 secret repo) | Không có DOCKERHUB_*/SERVER_* vì dùng GHCR + không deploy qua SSH |
| 12 | 4.2 | Giới hạn quyền, không lộ secret cho PR fork | ĐÃ LÀM | ci.yml:8-9, cd.yml:120-122 `permissions` tối thiểu; CI không dùng secret | |
| 13 | 3.3 | Theo dõi kết quả run trong tab Actions | ĐÃ LÀM | `gh run list`: nhiều run success (vd 49726770900 CI PR, 49691656574 CD) | |
| 14 | App.A | concurrency / huỷ run cũ | ĐÃ LÀM (ngoài tài liệu) | ci.yml:12-14 | |
| 15 | 1.3 | Build + Test chặn khi lỗi | ĐÃ LÀM | docs/ci-cd.md mục 4: PR #92 CI failure, BLOCKED (đã đóng); run lịch sử có `cancelled`/failure | |
| 16 | 1.3/9 | Lưu artifact build/báo cáo | ĐÃ LÀM | ci.yml:73-79 upload-artifact `jacoco-report`; :52-72 tóm tắt vào Job Summary | JaCoCo chỉ báo cáo, chưa có ngưỡng (pom.xml: ghi chú "chua dat nguong", không có goal check) |
| 17 | 1.3/9.4 | CD chỉ sau khi CI PASS (needs) | ĐÃ LÀM (cách khác) | cd.yml:114-118 `workflow_run` + :131 `conclusion == 'success'`; ci-cd.md ghi lý do tách file | Không dùng `needs` vì hai file; tương đương chức năng. Run CD bị skipped khi CI lỗi (ci-cd.md mục 4) |
| 18 | 9.4 | CD chỉ chạy trên main | ĐÃ LÀM | cd.yml:118 `branches: [main]` | |
| 19 | 6.2/9.4 | Build & push Docker image lên registry | ĐÃ LÀM (GHCR thay Docker Hub) | cd.yml:139-163 login GHCR bằng GITHUB_TOKEN, build-push-action@v6 push: true | Tài liệu chấp nhận "Docker Hub / GHCR" ở 6.2; không có DOCKERHUB_USERNAME/TOKEN (9.2 nêu Docker Hub) |
| 20 | 6.2 | Tag image | ĐÃ LÀM | cd.yml:152-154 `latest` + `sha-<short>` (metadata-action) | Chưa có tag theo version/release |
| 21 | 6.2 | Checkout đúng commit | ĐÃ LÀM | cd.yml:135-137 head_sha | |
| 22 | 7.2 | Docker image build kiểm trong CI (không push) | ĐÃ LÀM | ci.yml:98-108 job docker-backend push:false | Chỉ backend; frontend/web image (deploy/Dockerfile.web) không build trong CI/CD |
| 23 | 9.1 | Dockerfile và docker-compose.yml | ĐÃ LÀM | backend/Dockerfile (multi-stage, user non-root, :1-23); docker-compose.yml gốc; deploy/docker-compose.yml, deploy/Dockerfile.web | Dockerfile không có HEALTHCHECK; compose chỉ healthcheck cho db |
| 24 | 6.3 | Triển khai tự động lên máy chủ qua SSH | CHƯA LÀM | cd.yml không có bước SSH/appleboy; docs/Trien_Khai.md:71 "Không có CD tự động ... mọi lần cập nhật làm tay" | Là "gợi ý mở rộng" ở Phần 9 (không bắt buộc) nhưng là điểm nhấn kỹ thuật. Hạ tầng đã có EC2 + docker compose (deploy/) sẵn sàng. Không có secret SERVER_HOST/USER/SSH_KEY, không có GitHub Environment (`gh api .../environments` total_count 0) |
| 25 | 1.1/1.3 | Staging/Production, duyệt thủ công | CHƯA LÀM | Không có environment; CD dừng ở đẩy image | Mức hiện tại ≈ Continuous Delivery một phần (image sẵn sàng), chưa Deployment |
| 26 | (ngoài mẫu) | Health check sau deploy / rollback tự động | CHƯA LÀM | Trien_Khai.md:70-75 rollback tay bằng git checkout commit cũ; không có smoke test | Rollback tay được tài liệu hoá |
| 27 | 6.1 | Deploy GitHub Pages | KHÔNG ÁP DỤNG | Frontend phục vụ qua Caddy + backend (deploy/Dockerfile.web), cần API | Không phải trang tĩnh thuần |
| 28 | 8.1 | Branch Protection trên main | ĐÃ LÀM | `gh api .../branches/main/protection`: required_status_checks contexts [backend, frontend], strict=false; required_pull_request_reviews có (0 approval); allow_force_pushes/deletions=false | enforce_admins=false (admin bypass); strict=false (không bắt nhánh cập nhật main); chặn merge được chứng minh bằng PR #92 (đã đóng) |
| 29 | 8.1 | Bắt buộc CI PASS trước merge | ĐÃ LÀM | contexts backend + frontend như trên | Job `docker-backend` chưa nằm trong required checks |
| 30 | 8.1 | Require PR + Require approvals | MỘT PHẦN | required_approving_review_count = 0 | Bắt buộc PR nhưng không bắt duyệt; ghi lý do trong ci-cd.md mục 2 |
| 31 | 8.2 | Status Badge CI trong README | ĐÃ LÀM | README.md:3 badge ci.yml; :4 badge cd.yml | Đúng URL repo ToraidolGiang/interview-practice-ai |
| 32 | 9.2 | Docker Hub token + DOCKERHUB_USERNAME/TOKEN | KHÔNG ÁP DỤNG (thay thế) | Dùng GHCR + GITHUB_TOKEN (cd.yml:139-144); gh secret list rỗng | Cần nêu rõ trong báo cáo là chọn GHCR |
| 33 | 9.3 | CI lint + test trên mọi push/PR | MỘT PHẦN | ci.yml (xem #3-5) | Lint chỉ frontend; test chỉ backend |
| 34 | 9.7 | Kiểm thử toàn quy trình: nhánh feature, PR, CI, merge, CD push image | ĐÃ LÀM | gh pr list: PR #110-#113 MERGED; run CI trên PR rồi CI main (push) rồi CD workflow_run success (vd 49691417134 -> 49691656574) | docs/ci-cd.md mục 4 liệt kê minh chứng; ghi nhận còn thiếu ảnh chụp giao diện GitHub và tag thực tế trên GHCR |
| 35 | Phần 9 / tài liệu nộp | Tài liệu hoá quy trình | ĐÃ LÀM | docs/ci-cd.md (47 dòng), docs/Trien_Khai.md (deploy, backup, rollback) | |
| 36 | App.A | workflow_dispatch / schedule | CHƯA LÀM | ci.yml, cd.yml không có | Tuỳ chọn; thiếu nút chạy tay (hữu ích để chạy lại CD) |
| 37 | App.B | Pipeline không quá chậm | ĐÃ LÀM | run CI ~1m10s-1m33s | |

Tổng: ĐÃ LÀM 25 (gồm 4 mục "cách khác/thay thế" #17, #19, #8, #14), MỘT PHẦN 5 (#4, #11, #30, #33, #16 xếp ĐÃ LÀM nhưng thiếu ngưỡng), CHƯA LÀM 5 (#7, #24, #25, #26, #36), KHÔNG ÁP DỤNG 2 (#27, #32). (Đếm gần đúng theo bảng.)

#### Còn thiếu / nên bổ sung
- Thêm bước CD triển khai tự động lên EC2 (appleboy/ssh-action hoặc ssh trực tiếp) sau khi đẩy image; lưu SERVER_HOST/SERVER_USER/SERVER_SSH_KEY trong Secrets; hiện Trien_Khai.md:71 xác nhận không có CD tự động. Đây là mục lớn nhất theo "gợi ý mở rộng" Phần 9.
- Thêm health check/smoke test sau deploy (curl endpoint /api sức khoẻ) và cơ chế rollback (deploy theo tag `sha-...` để quay lại bản cũ); thêm HEALTHCHECK cho backend trong compose.
- Frontend chưa có test tự động (`npm test`); backend chưa có lint (checkstyle/spotbugs); đặt ngưỡng JaCoCo (goal check) khi đã có số liệu.
- Matrix build: hoặc thêm (vd Node 20/22) hoặc ghi rõ "không áp dụng, chỉ hỗ trợ Java 21".
- Branch Protection: cân nhắc bật strict, thêm `docker-backend` vào required checks, bật enforce_admins; ghi rõ lý do 0 approval.
- Thêm workflow_dispatch cho CD; thêm tag theo version/release; build image web (Dockerfile.web) trong CI.
- Bổ sung minh chứng còn thiếu theo ci-cd.md: ảnh chụp giao diện GitHub chặn merge, tag thực tế trên GHCR.
- Ghi rõ trong báo cáo việc dùng GHCR thay Docker Hub (Phần 9.2) và `workflow_run` thay `needs`.

