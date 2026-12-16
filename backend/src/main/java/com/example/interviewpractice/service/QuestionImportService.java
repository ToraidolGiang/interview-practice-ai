package com.example.interviewpractice.service;

import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.example.interviewpractice.dto.QuestionImportResult;
import com.example.interviewpractice.entity.Question;
import com.example.interviewpractice.exception.ApiException;
import com.example.interviewpractice.exception.DbConstraints;
import com.example.interviewpractice.repository.QuestionRepository;
import com.example.interviewpractice.repository.UserRepository;
import com.example.interviewpractice.security.AuthUser;
import com.example.interviewpractice.util.CsvCells;
import com.example.interviewpractice.util.CsvParser;

/**
 * Nhập câu hỏi hàng loạt từ CSV UTF-8. Hàng đầu là tiêu đề (tên cột tiếng Anh hoặc tiếng Việt, không phân biệt hoa
 * thường); độ khó, loại, trạng thái nhận mã (MEDIUM) hoặc nhãn tiếng Việt (Trung bình). dryRun chỉ kiểm tra; nhập thật
 * kiểm lại trong transaction rồi lưu các dòng hợp lệ, bỏ qua dòng lỗi, ghi AuditLog CREATE cho từng câu.
 */
@Service
public class QuestionImportService {

    public static final int MAX_BYTES = 1024 * 1024;
    public static final int MAX_ROWS = 500;
    static final String DUPLICATE_INDEX = "uq_questions_position_content";

    private enum Col { CONTENT, INDUSTRY, POSITION, LEVEL, TYPE, HINT, REFERENCE, STATUS }

    private static final Map<String, Col> HEADERS = new HashMap<>();
    private static final Map<String, Question.Level> LEVELS = new HashMap<>();
    private static final Map<String, Question.Type> TYPES = new HashMap<>();
    private static final Map<String, Question.Status> STATUSES = new HashMap<>();

    static {
        header(Col.CONTENT, "content", "nội dung", "nội dung câu hỏi");
        header(Col.INDUSTRY, "industry", "ngành");
        header(Col.POSITION, "position", "vị trí");
        header(Col.LEVEL, "level", "độ khó");
        header(Col.TYPE, "questiontype", "question_type", "type", "loại", "loại câu hỏi");
        header(Col.HINT, "answerhint", "answer_hint", "gợi ý", "gợi ý trả lời");
        header(Col.REFERENCE, "referenceanswer", "reference_answer", "đáp án tham chiếu");
        header(Col.STATUS, "status", "trạng thái");
        for (Question.Level l : Question.Level.values()) {
            LEVELS.put(key(l.name()), l);
        }
        LEVELS.put(key("Dễ"), Question.Level.EASY);
        LEVELS.put(key("Trung bình"), Question.Level.MEDIUM);
        LEVELS.put(key("Khó"), Question.Level.HARD);
        for (Question.Type t : Question.Type.values()) {
            TYPES.put(key(t.name()), t);
        }
        TYPES.put(key("Hành vi"), Question.Type.BEHAVIORAL);
        TYPES.put(key("Tình huống"), Question.Type.SITUATIONAL);
        TYPES.put(key("Kỹ thuật"), Question.Type.TECHNICAL);
        TYPES.put(key("Giới thiệu"), Question.Type.INTRO);
        for (Question.Status st : Question.Status.values()) {
            STATUSES.put(key(st.name()), st);
        }
        STATUSES.put(key("Hiển thị"), Question.Status.ACTIVE);
        STATUSES.put(key("Ẩn"), Question.Status.HIDDEN);
    }

    private static void header(Col col, String... names) {
        for (String name : names) {
            HEADERS.put(key(name), col);
        }
    }

    /** Khoá so khớp: NFC, bỏ khoảng trắng đầu cuối, chữ thường (để "Trung Bình", "trung bình" đều nhận). */
    private static String key(String value) {
        return Normalizer.normalize(value.trim(), Normalizer.Form.NFC).toLowerCase(Locale.ROOT);
    }

    /** Dòng đã đọc: câu hỏi dựng sẵn (null nếu có lỗi) cùng dữ liệu hiển thị. */
    private record Parsed(QuestionImportResult.Row row, Question question) {
    }

    private final QuestionRepository questions;
    private final UserRepository users;
    private final AuditService auditService;
    private final NamedParameterJdbcTemplate jdbc;

    public QuestionImportService(QuestionRepository questions, UserRepository users, AuditService auditService,
            NamedParameterJdbcTemplate jdbc) {
        this.questions = questions;
        this.users = users;
        this.auditService = auditService;
        this.jdbc = jdbc;
    }

    @Transactional(readOnly = true)
    public QuestionImportResult preview(byte[] file) {
        List<Parsed> parsed = parse(file);
        return result(parsed, 0, true);
    }

    @Transactional
    public QuestionImportResult importFile(byte[] file, AuthUser admin) {
        List<Parsed> parsed = parse(file);
        List<Question> valid = parsed.stream().map(Parsed::question).filter(q -> q != null).toList();
        if (valid.isEmpty()) {
            return result(parsed, 0, false);
        }
        var creator = users.getReferenceById(admin.id());
        valid.forEach(q -> q.setCreatedBy(creator));
        try {
            questions.saveAllAndFlush(valid);
        } catch (DataIntegrityViolationException e) {
            if (!DbConstraints.violates(e, DUPLICATE_INDEX)) {
                throw e;
            }
            // Câu trùng vừa được thêm giữa lúc kiểm tra và lúc lưu: không lưu gì, báo kiểm tra lại
            throw new ApiException(HttpStatus.CONFLICT, "DUPLICATE_QUESTION",
                    "Có câu hỏi trùng vừa được thêm trong lúc nhập. Hãy kiểm tra lại file rồi nhập lại.");
        }
        for (Question q : valid) {
            auditService.record(admin.id(), "CREATE", AdminQuestionService.ENTITY_TYPE, q.getId(), q.getContent(),
                    AdminQuestionService.summary(q) + " · Nhập từ CSV"
                            + (q.getStatus() == Question.Status.HIDDEN ? " · Ẩn" : ""));
        }
        return result(parsed, valid.size(), false);
    }

    private static QuestionImportResult result(List<Parsed> parsed, int imported, boolean dryRun) {
        int valid = (int) parsed.stream().filter(p -> p.question() != null).count();
        return new QuestionImportResult(parsed.size(), valid, parsed.size() - valid, imported, dryRun,
                parsed.stream().map(Parsed::row).toList());
    }

    private List<Parsed> parse(byte[] file) {
        if (file == null || file.length == 0) {
            throw invalid("File trống");
        }
        if (file.length > MAX_BYTES) {
            throw invalid("File tối đa 1 MB");
        }
        String text;
        try {
            text = StandardCharsets.UTF_8.newDecoder().onMalformedInput(CodingErrorAction.REPORT)
                    .onUnmappableCharacter(CodingErrorAction.REPORT).decode(ByteBuffer.wrap(file)).toString();
        } catch (CharacterCodingException e) {
            throw invalid("File phải là CSV mã hoá UTF-8 (trong Excel chọn Lưu thành \"CSV UTF-8\")");
        }
        List<CsvParser.Row> rows;
        try {
            rows = CsvParser.parse(text);
        } catch (CsvParser.CsvFormatException e) {
            throw invalid(e.getMessage());
        }
        if (rows.isEmpty()) {
            throw invalid("File không có dòng tiêu đề");
        }
        Map<Col, Integer> columns = columns(rows.get(0).cells());
        List<CsvParser.Row> data = rows.subList(1, rows.size());
        if (data.isEmpty()) {
            throw invalid("File chưa có dòng câu hỏi nào dưới dòng tiêu đề");
        }
        if (data.size() > MAX_ROWS) {
            throw invalid("Mỗi lần nhập tối đa " + MAX_ROWS + " câu hỏi (file có " + data.size() + ")");
        }

        List<Parsed> result = new ArrayList<>();
        Set<String> seen = new HashSet<>();
        for (CsvParser.Row r : data) {
            result.add(parseRow(r, columns, seen));
        }
        return markExisting(result);
    }

    private static Map<Col, Integer> columns(List<String> header) {
        Map<Col, Integer> columns = new HashMap<>();
        List<String> unknown = new ArrayList<>();
        for (int i = 0; i < header.size(); i++) {
            String name = header.get(i);
            if (name.isBlank()) {
                continue;
            }
            Col col = HEADERS.get(key(name));
            if (col == null) {
                unknown.add(name.trim());
            } else if (columns.putIfAbsent(col, i) != null) {
                throw invalid("Cột \"" + name.trim() + "\" bị lặp");
            }
        }
        if (!unknown.isEmpty()) {
            throw invalid("Không nhận ra cột: " + String.join(", ", unknown));
        }
        List<String> missing = new ArrayList<>();
        if (!columns.containsKey(Col.CONTENT)) {
            missing.add("content");
        }
        if (!columns.containsKey(Col.INDUSTRY)) {
            missing.add("industry");
        }
        if (!columns.containsKey(Col.POSITION)) {
            missing.add("position");
        }
        if (!columns.containsKey(Col.LEVEL)) {
            missing.add("level");
        }
        if (!columns.containsKey(Col.TYPE)) {
            missing.add("questionType");
        }
        if (!missing.isEmpty()) {
            throw invalid("Thiếu cột bắt buộc: " + String.join(", ", missing));
        }
        return columns;
    }

    private static Parsed parseRow(CsvParser.Row r, Map<Col, Integer> columns, Set<String> seen) {
        List<String> errors = new ArrayList<>();
        String content = cell(r, columns, Col.CONTENT);
        String industry = cell(r, columns, Col.INDUSTRY);
        String position = cell(r, columns, Col.POSITION);
        String levelRaw = cell(r, columns, Col.LEVEL);
        String typeRaw = cell(r, columns, Col.TYPE);
        String hint = cell(r, columns, Col.HINT);
        String reference = cell(r, columns, Col.REFERENCE);
        String statusRaw = cell(r, columns, Col.STATUS);

        if (content.isEmpty()) {
            errors.add("Thiếu nội dung câu hỏi");
        } else if (content.length() > 2000) {
            errors.add("Nội dung tối đa 2000 ký tự");
        }
        if (industry.isEmpty() || position.isEmpty()) {
            errors.add(industry.isEmpty() ? "Thiếu ngành" : "Thiếu vị trí");
        } else {
            Taxonomy.validate(industry, position).forEach(f -> errors.add(f.message()));
        }
        Question.Level level = levelRaw.isEmpty() ? null : LEVELS.get(key(levelRaw));
        if (level == null) {
            errors.add(levelRaw.isEmpty() ? "Thiếu độ khó" : "Độ khó \"" + levelRaw + "\" không hợp lệ (Dễ, Trung bình, Khó)");
        }
        Question.Type type = typeRaw.isEmpty() ? null : TYPES.get(key(typeRaw));
        if (type == null) {
            errors.add(typeRaw.isEmpty() ? "Thiếu loại câu hỏi"
                    : "Loại \"" + typeRaw + "\" không hợp lệ (Hành vi, Tình huống, Kỹ thuật, Giới thiệu)");
        }
        Question.Status status = statusRaw.isEmpty() ? Question.Status.ACTIVE : STATUSES.get(key(statusRaw));
        if (status == null) {
            errors.add("Trạng thái \"" + statusRaw + "\" không hợp lệ (Hiển thị, Ẩn)");
        }
        if (hint.length() > 4000) {
            errors.add("Gợi ý trả lời tối đa 4000 ký tự");
        }
        if (reference.length() > 8000) {
            errors.add("Đáp án tham chiếu tối đa 8000 ký tự");
        }
        if (type == Question.Type.TECHNICAL && reference.isEmpty()) {
            errors.add("Câu Kỹ thuật cần đáp án tham chiếu");
        }
        // Chỉ mục duy nhất của CSDL là (position, nội dung), không có ngành
        if (!content.isEmpty() && !position.isEmpty() && !seen.add(position + "\n" + content)) {
            errors.add("Trùng với một dòng phía trên trong file (cùng vị trí, cùng nội dung)");
        }

        QuestionImportResult.Row row = new QuestionImportResult.Row(r.line(), content, industry, position,
                level == null ? levelRaw : level.name(), type == null ? typeRaw : type.name(),
                status == null ? statusRaw : status.name(), errors);
        if (!errors.isEmpty()) {
            return new Parsed(row, null);
        }
        Question q = new Question();
        q.setContent(content);
        q.setIndustry(industry);
        q.setPosition(position);
        q.setLevel(level);
        q.setQuestionType(type);
        q.setAnswerHint(hint.isEmpty() ? null : hint);
        q.setReferenceAnswer(reference.isEmpty() ? null : reference);
        q.setStatus(status);
        return new Parsed(row, q);
    }

    /** Đánh lỗi các dòng trùng câu đã có trong ngân hàng (cùng vị trí, cùng nội dung), dùng một truy vấn theo md5. */
    private List<Parsed> markExisting(List<Parsed> parsed) {
        List<String> hashes = parsed.stream().filter(p -> p.question() != null)
                .map(p -> md5(p.question().getContent())).distinct().toList();
        if (hashes.isEmpty()) {
            return parsed;
        }
        Set<String> existing = new HashSet<>();
        jdbc.query("SELECT position, content FROM questions WHERE md5(content) IN (:hashes)",
                new MapSqlParameterSource("hashes", hashes),
                rs -> {
                    existing.add(rs.getString("position") + "\n" + rs.getString("content"));
                });
        List<Parsed> result = new ArrayList<>(parsed.size());
        for (Parsed p : parsed) {
            Question q = p.question();
            if (q != null && existing.contains(q.getPosition() + "\n" + q.getContent())) {
                List<String> errors = List.of("Đã có câu hỏi trùng nội dung ở vị trí " + q.getPosition());
                QuestionImportResult.Row r = p.row();
                result.add(new Parsed(new QuestionImportResult.Row(r.line(), r.content(), r.industry(), r.position(),
                        r.level(), r.questionType(), r.status(), errors), null));
            } else {
                result.add(p);
            }
        }
        return result;
    }

    /** Ô đã bỏ khoảng trắng hai đầu; bỏ dấu nháy đơn chống công thức do chính hệ thống thêm khi xuất CSV. */
    private static String cell(CsvParser.Row r, Map<Col, Integer> columns, Col col) {
        Integer i = columns.get(col);
        return i == null || i >= r.cells().size() ? "" : CsvCells.unprotect(r.cells().get(i).trim());
    }

    private static String md5(String value) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("MD5").digest(value.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    private static ApiException invalid(String message) {
        return new ApiException(HttpStatus.BAD_REQUEST, "INVALID_IMPORT_FILE", message);
    }
}
