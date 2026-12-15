package com.example.interviewpractice.service;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.Clock;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;

import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;

import com.example.interviewpractice.dto.AdminQuestionDto;
import com.example.interviewpractice.dto.BulkResult;
import com.example.interviewpractice.dto.ErrorResponse;
import com.example.interviewpractice.dto.PageResponse;
import com.example.interviewpractice.dto.QuestionInsights;
import com.example.interviewpractice.dto.QuestionStats;
import com.example.interviewpractice.dto.QuestionUpsertRequest;
import com.example.interviewpractice.entity.Question;
import com.example.interviewpractice.exception.ApiException;
import com.example.interviewpractice.exception.DbConstraints;
import com.example.interviewpractice.repository.PracticeSessionRepository;
import com.example.interviewpractice.repository.QuestionRepository;
import com.example.interviewpractice.repository.QuestionSpecifications;
import com.example.interviewpractice.repository.UserRepository;
import com.example.interviewpractice.security.AuthUser;
import com.example.interviewpractice.security.Permissions;
import com.example.interviewpractice.util.CsvCells;

/**
 * Quản trị câu hỏi (UC8): thêm, sửa, ẩn, xoá, hiện lại; mọi thao tác ghi AuditLog trong cùng transaction (NF2),
 * kèm nội dung câu hỏi lúc thao tác (entityLabel) và mô tả thay đổi (detail) cho trang Nhật ký.
 */
@Service
public class AdminQuestionService {

    static final String ENTITY_TYPE = "QUESTION";
    private static final String DUPLICATE_INDEX = "uq_questions_position_content";
    private static final String SESSION_QUESTION_FK = "fk_practice_sessions_question_id";
    /** Số phiên đã chấm tối thiểu để một câu vào danh sách "điểm TB thấp nhất". */
    static final int MIN_SCORED_FOR_LOWEST = 3;

    private static final Map<Question.Level, String> LEVEL_LABELS = Map.of(
            Question.Level.EASY, "Dễ", Question.Level.MEDIUM, "Trung bình", Question.Level.HARD, "Khó");
    private static final Map<Question.Type, String> TYPE_LABELS = Map.of(
            Question.Type.BEHAVIORAL, "Hành vi", Question.Type.SITUATIONAL, "Tình huống",
            Question.Type.TECHNICAL, "Kỹ thuật", Question.Type.INTRO, "Giới thiệu");

    /** Bộ lọc danh sách; trường null thì không lọc theo trường đó. */
    public record Filter(Question.Status status, String keyword, String industry, String position,
            Question.Level level, Question.Type type) {
    }

    private final QuestionRepository questions;
    private final UserRepository users;
    private final AuditService auditService;
    private final PracticeSessionRepository sessions;
    private final TransactionTemplate tx;
    private final Clock clock;

    public AdminQuestionService(QuestionRepository questions, UserRepository users, AuditService auditService,
            PracticeSessionRepository sessions, TransactionTemplate tx, Clock clock) {
        this.questions = questions;
        this.users = users;
        this.auditService = auditService;
        this.sessions = sessions;
        this.tx = tx;
        this.clock = clock;
    }

    @Transactional(readOnly = true)
    public PageResponse<AdminQuestionDto> search(Filter filter, int page, int size) {
        Specification<Question> spec = specOf(filter);
        Page<Question> result = questions.findAll(spec, PageRequest.of(page, size, QuestionSpecifications.NEWEST_FIRST));
        Map<UUID, AdminQuestionDto.Usage> usage = usage(result.getContent().stream().map(Question::getId).toList());
        return PageResponse.from(result, q -> AdminQuestionDto.from(q, usage.getOrDefault(q.getId(),
                AdminQuestionDto.Usage.EMPTY)));
    }

    private static Specification<Question> specOf(Filter filter) {
        Specification<Question> spec = QuestionSpecifications.any();
        if (filter.status() != null) {
            spec = spec.and(QuestionSpecifications.hasStatus(filter.status()));
        }
        if (filter.industry() != null) {
            spec = spec.and(QuestionSpecifications.hasIndustry(filter.industry()));
        }
        if (filter.position() != null) {
            // Admin lọc đúng vị trí đã chọn (không gộp câu "Chung" như màn ứng viên)
            spec = spec.and(QuestionSpecifications.hasPosition(filter.position(), false));
        }
        if (filter.level() != null) {
            spec = spec.and(QuestionSpecifications.hasLevel(filter.level()));
        }
        if (filter.type() != null) {
            spec = spec.and(QuestionSpecifications.hasType(filter.type()));
        }
        return QuestionSpecifications.andIf(spec, QuestionService.keywordSpec(filter.keyword()));
    }

    /**
     * Ba danh sách "cần chú ý" trong phạm vi ngành/vị trí (null là mọi ngành/vị trí), mỗi danh sách tối đa limit câu:
     * luyện nhiều nhất, điểm TB thấp nhất (câu có ít nhất {@value #MIN_SCORED_FOR_LOWEST} phiên đã chấm để một phiên
     * điểm thấp không kéo câu lên đầu), chấm lỗi nhiều nhất.
     */
    @Transactional(readOnly = true)
    public QuestionInsights insights(String industry, String position, int limit) {
        return new QuestionInsights(withUsage(sessions.mostPracticedQuestionIds(industry, position, limit)),
                withUsage(sessions.lowestScoreQuestionIds(industry, position, MIN_SCORED_FOR_LOWEST, limit)),
                withUsage(sessions.mostFailedQuestionIds(industry, position, limit)), MIN_SCORED_FOR_LOWEST);
    }

    /** Câu hỏi theo đúng thứ tự id, kèm số liệu luyện tập. */
    private List<AdminQuestionDto> withUsage(List<UUID> ids) {
        if (ids.isEmpty()) {
            return List.of();
        }
        Map<UUID, Question> byId = new HashMap<>();
        questions.findAllById(ids).forEach(q -> byId.put(q.getId(), q));
        Map<UUID, AdminQuestionDto.Usage> usage = usage(ids);
        return ids.stream().filter(byId::containsKey)
                .map(id -> AdminQuestionDto.from(byId.get(id), usage.getOrDefault(id, AdminQuestionDto.Usage.EMPTY)))
                .toList();
    }

    /** Số câu theo trạng thái, không phụ thuộc bộ lọc đang chọn. */
    @Transactional(readOnly = true)
    public QuestionStats stats() {
        long active = questions.count(QuestionSpecifications.hasStatus(Question.Status.ACTIVE));
        long hidden = questions.count(QuestionSpecifications.hasStatus(Question.Status.HIDDEN));
        return new QuestionStats(active + hidden, active, hidden);
    }

    @Transactional
    public AdminQuestionDto create(QuestionUpsertRequest request, AuthUser admin) {
        Question question = new Question();
        apply(question, request);
        question.setStatus(request.status() == null ? Question.Status.ACTIVE : request.status());
        question.setCreatedBy(users.getReferenceById(admin.id()));
        save(question);
        String detail = summary(question)
                + (question.getStatus() == Question.Status.HIDDEN ? " · Ẩn ngay khi thêm" : "");
        audit(admin, "CREATE", question, detail);
        return AdminQuestionDto.from(question, AdminQuestionDto.Usage.EMPTY);
    }

    /**
     * Sửa nội dung; nếu request có status khác hiện tại thì đổi luôn trạng thái và ghi thêm một dòng nhật ký
     * HIDE hoặc RESTORE. Hiện lại câu đã ẩn cần permission questions.restore như POST /restore.
     */
    @Transactional
    public AdminQuestionDto update(UUID id, QuestionUpsertRequest request, AuthUser admin) {
        Question question = questions.findById(id).orElseThrow(AdminQuestionService::notFound);
        Question.Status target = request.status() == null ? question.getStatus() : request.status();
        boolean statusChanged = target != question.getStatus();
        if (statusChanged && target == Question.Status.ACTIVE) {
            requireRestorePermission();
        }
        List<String> changed = changedFields(question, request);
        apply(question, request);
        if (!changed.isEmpty() || statusChanged) {
            question.setUpdatedAt(clock.instant());
        }
        question.setStatus(target);
        save(question);
        if (!changed.isEmpty()) {
            audit(admin, "UPDATE", question, "Cập nhật " + String.join(", ", changed));
        }
        if (statusChanged) {
            audit(admin, target == Question.Status.HIDDEN ? "HIDE" : "RESTORE", question,
                    target == Question.Status.HIDDEN ? "Hiển thị → Ẩn" : "Ẩn → Hiển thị");
        }
        return AdminQuestionDto.from(question, usageOf(id));
    }

    /**
     * Bật lại câu đã ẩn (HIDDEN thành ACTIVE) và ghi AuditLog "RESTORE". Câu đang ACTIVE: trả 200 nguyên trạng,
     * không ghi log (idempotent). Không tồn tại: 404.
     */
    @Transactional
    public AdminQuestionDto restore(UUID id, AuthUser admin) {
        Question question = questions.findById(id).orElseThrow(AdminQuestionService::notFound);
        if (question.getStatus() == Question.Status.HIDDEN) {
            question.setStatus(Question.Status.ACTIVE);
            question.setUpdatedAt(clock.instant());
            questions.saveAndFlush(question);
            audit(admin, "RESTORE", question, "Ẩn → Hiển thị");
        }
        return AdminQuestionDto.from(question, usageOf(id));
    }

    /**
     * Câu hỏi đã có trong phiên luyện tập thì ẩn (HIDDEN, nhật ký HIDE), chưa có thì xóa cứng (nhật ký DELETE).
     * Nếu một phiên mới được tạo giữa lúc kiểm tra và lúc xóa, khóa ngoại chặn xóa cứng; khi đó làm lại trong
     * transaction mới theo hướng ẩn.
     */
    public Outcome delete(UUID id, AuthUser admin) {
        try {
            return tx.execute(status -> removeOrHide(id, admin, false));
        } catch (DataIntegrityViolationException e) {
            if (!DbConstraints.violates(e, SESSION_QUESTION_FK)) {
                throw e;
            }
            return tx.execute(status -> removeOrHide(id, admin, true));
        }
    }

    /** Kết quả thao tác trên một câu hỏi (dùng để tổng hợp thao tác hàng loạt). */
    public enum Outcome { HIDDEN, DELETED, RESTORED, UNCHANGED }

    /** Thao tác hàng loạt nhận được. */
    public enum BulkAction { HIDE, RESTORE, DELETE }

    /**
     * Áp một thao tác cho nhiều câu, mỗi câu một transaction riêng như khi làm từng câu (một câu lỗi không huỷ các câu
     * khác). HIDE ẩn cả câu chưa có lượt luyện; DELETE xoá vĩnh viễn câu chưa có lượt luyện, câu đã có thì ẩn;
     * RESTORE cần permission questions.restore. Câu không còn tồn tại được đếm vào notFound.
     */
    public BulkResult bulk(List<UUID> ids, BulkAction action, AuthUser admin) {
        if (action == BulkAction.RESTORE) {
            requireRestorePermission();
        }
        Map<Outcome, Integer> counts = new EnumMap<>(Outcome.class);
        int notFound = 0;
        for (UUID id : new LinkedHashSet<>(ids)) {
            try {
                Outcome outcome = switch (action) {
                    case DELETE -> delete(id, admin);
                    case HIDE -> tx.execute(status -> hide(id, admin));
                    case RESTORE -> tx.execute(status -> restoreOutcome(id, admin));
                };
                counts.merge(outcome, 1, Integer::sum);
            } catch (ApiException e) {
                if (e.getStatus() != HttpStatus.NOT_FOUND) {
                    throw e;
                }
                notFound++;
            }
        }
        return new BulkResult(counts.getOrDefault(Outcome.HIDDEN, 0), counts.getOrDefault(Outcome.DELETED, 0),
                counts.getOrDefault(Outcome.RESTORED, 0), counts.getOrDefault(Outcome.UNCHANGED, 0), notFound);
    }

    /** Ẩn một câu (kể cả câu chưa có lượt luyện); đã ẩn thì không đổi, không ghi nhật ký. */
    private Outcome hide(UUID id, AuthUser admin) {
        Question question = questions.findById(id).orElseThrow(AdminQuestionService::notFound);
        if (question.getStatus() == Question.Status.HIDDEN) {
            return Outcome.UNCHANGED;
        }
        question.setStatus(Question.Status.HIDDEN);
        question.setUpdatedAt(clock.instant());
        questions.saveAndFlush(question);
        audit(admin, "HIDE", question, "Hiển thị → Ẩn (thao tác hàng loạt)");
        return Outcome.HIDDEN;
    }

    private Outcome restoreOutcome(UUID id, AuthUser admin) {
        Question question = questions.findById(id).orElseThrow(AdminQuestionService::notFound);
        if (question.getStatus() != Question.Status.HIDDEN) {
            return Outcome.UNCHANGED;
        }
        question.setStatus(Question.Status.ACTIVE);
        question.setUpdatedAt(clock.instant());
        questions.saveAndFlush(question);
        audit(admin, "RESTORE", question, "Ẩn → Hiển thị (thao tác hàng loạt)");
        return Outcome.RESTORED;
    }

    private Outcome removeOrHide(UUID id, AuthUser admin, boolean forceHide) {
        Question question = questions.findById(id).orElseThrow(AdminQuestionService::notFound);
        long used = forceHide ? Math.max(1, sessions.countByQuestionId(id)) : sessions.countByQuestionId(id);
        if (used > 0) {
            if (question.getStatus() == Question.Status.HIDDEN) {
                // Đã ẩn từ trước: không đổi gì nên không ghi nhật ký
                return Outcome.UNCHANGED;
            }
            question.setStatus(Question.Status.HIDDEN);
            question.setUpdatedAt(clock.instant());
            questions.saveAndFlush(question);
            audit(admin, "HIDE", question, "Đã dùng trong " + used + " phiên nên chuyển sang Ẩn thay vì xoá");
            return Outcome.HIDDEN;
        }
        questions.delete(question);
        // flush để vi phạm khóa ngoại lộ ra tại đây thay vì lúc commit
        questions.flush();
        audit(admin, "DELETE", question, "Chưa có lượt luyện nên xoá vĩnh viễn");
        return Outcome.DELETED;
    }

    /** Số tối đa câu hỏi được xuất một lần (ngân hàng hiện vài nghìn câu là nhiều). */
    static final int MAX_EXPORT = 10_000;

    /**
     * CSV ngân hàng theo bộ lọc, cùng cột và nhãn tiếng Việt với file nhập (QuestionImportService) để sửa rồi nhập lại
     * được. Có BOM cho Excel; ô bắt đầu bằng = + - @ được thêm dấu nháy đơn (chống formula injection), bộ nhập bỏ dấu
     * này khi đọc lại.
     */
    @Transactional(readOnly = true)
    public String exportCsv(Filter filter) {
        Specification<Question> spec = specOf(filter);
        long total = questions.count(spec);
        if (total > MAX_EXPORT) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu không hợp lệ",
                    List.of(new ErrorResponse.FieldError("filter",
                            "Quá " + MAX_EXPORT + " câu, hãy lọc bớt trước khi xuất")));
        }
        StringBuilder csv = new StringBuilder("﻿");
        csv.append("Nội dung,Ngành,Vị trí,Độ khó,Loại,Gợi ý trả lời,Đáp án tham chiếu,Trạng thái\r\n");
        for (Question q : questions.findAll(spec, QuestionSpecifications.NEWEST_FIRST)) {
            csv.append(String.join(",", CsvCells.cell(q.getContent()), CsvCells.cell(q.getIndustry()),
                    CsvCells.cell(q.getPosition()), CsvCells.cell(LEVEL_LABELS.get(q.getLevel())),
                    CsvCells.cell(TYPE_LABELS.get(q.getQuestionType())), CsvCells.cell(q.getAnswerHint()),
                    CsvCells.cell(q.getReferenceAnswer()),
                    CsvCells.cell(q.getStatus() == Question.Status.HIDDEN ? "Ẩn" : "Hiển thị"))).append("\r\n");
        }
        return csv.toString();
    }

    private AdminQuestionDto.Usage usageOf(UUID id) {
        return usage(List.of(id)).getOrDefault(id, AdminQuestionDto.Usage.EMPTY);
    }

    /** Số liệu luyện tập theo id câu hỏi trong một truy vấn; câu chưa có phiên không có trong map. */
    Map<UUID, AdminQuestionDto.Usage> usage(List<UUID> ids) {
        Map<UUID, AdminQuestionDto.Usage> result = new HashMap<>();
        if (ids.isEmpty()) {
            return result;
        }
        for (Object[] row : sessions.usageByQuestionIds(ids)) {
            BigDecimal avg = row[2] == null ? null
                    : new BigDecimal(row[2].toString()).setScale(1, RoundingMode.HALF_UP);
            result.put((UUID) row[0], new AdminQuestionDto.Usage(((Number) row[1]).longValue(), avg,
                    ((Number) row[3]).longValue()));
        }
        return result;
    }

    /** Tên các trường thay đổi để ghi vào nhật ký, theo thứ tự trên biểu mẫu. */
    private static List<String> changedFields(Question q, QuestionUpsertRequest r) {
        List<String> changed = new ArrayList<>();
        if (!Objects.equals(q.getContent(), r.content().trim())) {
            changed.add("nội dung");
        }
        if (!Objects.equals(q.getIndustry(), r.industry().trim()) || !Objects.equals(q.getPosition(), r.position().trim())) {
            changed.add("ngành, vị trí");
        }
        if (q.getLevel() != r.level()) {
            changed.add("độ khó");
        }
        if (q.getQuestionType() != r.questionType()) {
            changed.add("loại câu hỏi");
        }
        if (!Objects.equals(q.getAnswerHint(), blankToNull(r.answerHint()))) {
            changed.add("gợi ý trả lời");
        }
        if (!Objects.equals(q.getReferenceAnswer(), blankToNull(r.referenceAnswer()))) {
            changed.add("đáp án tham chiếu");
        }
        return changed;
    }

    private static void requireRestorePermission() {
        Authentication auth = SecurityContextHolder.getContext().getAuthentication();
        boolean allowed = auth != null && auth.getAuthorities().stream()
                .anyMatch(a -> Permissions.QUESTIONS_RESTORE.equals(a.getAuthority()));
        if (!allowed) {
            throw new ApiException(HttpStatus.FORBIDDEN, "FORBIDDEN", "Không có quyền hiển thị lại câu hỏi đã ẩn");
        }
    }

    /** Kiểm tra taxonomy và chuẩn hóa: bỏ khoảng trắng đầu cuối, chuỗi rỗng ở trường tùy chọn thành null. */
    private static void apply(Question question, QuestionUpsertRequest request) {
        String industry = request.industry().trim();
        String position = request.position().trim();
        var fieldErrors = Taxonomy.validate(industry, position);
        if (!fieldErrors.isEmpty()) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu không hợp lệ", fieldErrors);
        }
        question.setContent(request.content().trim());
        question.setIndustry(industry);
        question.setPosition(position);
        question.setLevel(request.level());
        question.setQuestionType(request.questionType());
        question.setAnswerHint(blankToNull(request.answerHint()));
        question.setReferenceAnswer(blankToNull(request.referenceAnswer()));
    }

    private void save(Question question) {
        try {
            // saveAndFlush để vi phạm chỉ mục trùng nội dung lộ ra tại đây, kể cả khi hai admin gửi cùng lúc
            questions.saveAndFlush(question);
        } catch (DataIntegrityViolationException e) {
            if (!DbConstraints.violates(e, DUPLICATE_INDEX)) {
                throw e;
            }
            // Chỉ mục không có cột industry: vị trí Chung dùng chung nên trùng cả với câu Chung của ngành khác
            String where = QuestionSpecifications.COMMON_POSITION.equals(question.getPosition())
                    ? "vị trí Chung (dùng chung cho mọi ngành)"
                    : "vị trí " + question.getPosition();
            throw new ApiException(HttpStatus.CONFLICT, "DUPLICATE_QUESTION", "Câu hỏi này đã có trong " + where);
        }
    }

    /** "IT · Backend Developer · Kỹ thuật · Trung bình", dùng làm chi tiết nhật ký khi thêm câu hỏi. */
    static String summary(Question q) {
        return q.getIndustry() + " · " + q.getPosition() + " · " + TYPE_LABELS.get(q.getQuestionType()) + " · "
                + LEVEL_LABELS.get(q.getLevel());
    }

    private void audit(AuthUser admin, String action, Question question, String detail) {
        auditService.record(admin.id(), action, ENTITY_TYPE, question.getId(), question.getContent(), detail);
    }

    private static String blankToNull(String value) {
        return value == null || value.isBlank() ? null : value.trim();
    }

    private static ApiException notFound() {
        return new ApiException(HttpStatus.NOT_FOUND, "NOT_FOUND", "Không tìm thấy câu hỏi");
    }
}
