package com.example.interviewpractice.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.sql.SQLException;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.hibernate.exception.ConstraintViolationException;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

import com.example.interviewpractice.dto.AdminQuestionDto;
import com.example.interviewpractice.dto.QuestionUpsertRequest;
import com.example.interviewpractice.entity.AuditLog;
import com.example.interviewpractice.entity.Question;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.exception.ApiException;
import com.example.interviewpractice.repository.AuditLogRepository;
import com.example.interviewpractice.repository.PracticeSessionRepository;
import com.example.interviewpractice.repository.QuestionRepository;
import com.example.interviewpractice.repository.UserRepository;
import com.example.interviewpractice.security.AuthUser;
import com.example.interviewpractice.security.Permissions;

class AdminQuestionServiceTest {

    private final QuestionRepository questions = mock(QuestionRepository.class);
    private final UserRepository users = mock(UserRepository.class);
    private final AuditLogRepository auditLogs = mock(AuditLogRepository.class);
    private final PracticeSessionRepository sessions = mock(PracticeSessionRepository.class);
    private final AuthUser admin = new AuthUser(UUID.randomUUID(), "admin@example.com", User.Role.ADMIN);
    private static final Instant NOW = Instant.parse("2026-12-01T03:00:00Z");
    private static final Clock CLOCK = Clock.fixed(NOW, ZoneOffset.UTC);
    private AdminQuestionService service;
    private User adminEntity;

    @BeforeEach
    void setUp() {
        // Giao dịch thật do Spring quản lý; ở đây chỉ cần TransactionTemplate chạy callback
        TransactionTemplate tx = new TransactionTemplate(mock(PlatformTransactionManager.class));
        service = new AdminQuestionService(questions, users, new AuditService(auditLogs, users), sessions, tx, CLOCK);
        adminEntity = new User();
        adminEntity.setId(admin.id());
        when(users.getReferenceById(admin.id())).thenReturn(adminEntity);
        when(questions.saveAndFlush(any(Question.class))).thenAnswer(invocation -> {
            Question q = invocation.getArgument(0);
            if (q.getId() == null) {
                q.setId(UUID.randomUUID());
            }
            q.setCreatedAt(Instant.parse("2026-10-28T00:00:00Z"));
            return q;
        });
    }

    private static QuestionUpsertRequest request(String industry, String position) {
        return new QuestionUpsertRequest("  Hãy kể về một dự án bạn tự hào  ", industry, position,
                Question.Level.MEDIUM, Question.Type.BEHAVIORAL, "   ", "");
    }

    private static Question existing(UUID id) {
        User creator = new User();
        creator.setId(UUID.randomUUID());
        Question q = new Question();
        q.setId(id);
        q.setCreatedBy(creator);
        q.setStatus(Question.Status.ACTIVE);
        return q;
    }

    private static DataIntegrityViolationException violation(String constraint) {
        return new DataIntegrityViolationException("lỗi toàn vẹn",
                new ConstraintViolationException("lỗi toàn vẹn", new SQLException(), constraint));
    }

    private AuditLog savedAudit() {
        ArgumentCaptor<AuditLog> captor = ArgumentCaptor.forClass(AuditLog.class);
        verify(auditLogs).save(captor.capture());
        return captor.getValue();
    }

    @Test
    void createTrimsInputNormalizesBlankOptionalFieldsAndWritesAudit() {
        AdminQuestionDto dto = service.create(request(" IT ", " Backend Developer "), admin);

        ArgumentCaptor<Question> saved = ArgumentCaptor.forClass(Question.class);
        verify(questions).saveAndFlush(saved.capture());
        Question q = saved.getValue();
        assertEquals("Hãy kể về một dự án bạn tự hào", q.getContent());
        assertEquals("IT", q.getIndustry());
        assertEquals("Backend Developer", q.getPosition());
        assertNull(q.getAnswerHint());
        assertNull(q.getReferenceAnswer());
        assertSame(adminEntity, q.getCreatedBy());
        assertEquals(admin.id(), dto.createdBy());
        AuditLog audit = savedAudit();
        assertEquals("CREATE", audit.getAction());
        assertEquals("Hãy kể về một dự án bạn tự hào", audit.getEntityLabel());
        assertEquals("IT · Backend Developer · Hành vi · Trung bình", audit.getDetail());
        assertEquals(Question.Status.ACTIVE, q.getStatus());
        assertEquals(0, dto.practiceCount());
        assertNull(q.getUpdatedAt());
        assertEquals("QUESTION", audit.getEntityType());
        assertEquals(q.getId(), audit.getEntityId());
        assertSame(adminEntity, audit.getAdmin());
    }

    @Test
    void createRejectsUnknownIndustryOnTheIndustryField() {
        ApiException e = assertThrows(ApiException.class, () -> service.create(request("Y tế", "Chung"), admin));

        assertEquals(HttpStatus.BAD_REQUEST, e.getStatus());
        assertEquals("VALIDATION_ERROR", e.getCode());
        assertEquals("industry", e.getFieldErrors().get(0).field());
        verify(questions, never()).saveAndFlush(any());
        verify(auditLogs, never()).save(any());
    }

    @Test
    void createRejectsPositionOfAnotherIndustryOnThePositionField() {
        ApiException e = assertThrows(ApiException.class,
                () -> service.create(request("Marketing", "Backend Developer"), admin));

        assertEquals("position", e.getFieldErrors().get(0).field());
    }

    @Test
    void taxonomyIsMatchedVerbatimIncludingCase() {
        assertThrows(ApiException.class, () -> service.create(request("it", "Chung"), admin));
    }

    @Test
    void createMapsDuplicateIndexTo409AndWritesNoAudit() {
        when(questions.saveAndFlush(any(Question.class))).thenThrow(violation("uq_questions_position_content"));

        ApiException e = assertThrows(ApiException.class, () -> service.create(request("IT", "Chung"), admin));

        assertEquals(HttpStatus.CONFLICT, e.getStatus());
        assertEquals("DUPLICATE_QUESTION", e.getCode());
        verify(auditLogs, never()).save(any());
    }

    @Test
    void duplicateInCommonPositionExplainsThatItIsSharedAcrossIndustries() {
        when(questions.saveAndFlush(any(Question.class))).thenThrow(violation("uq_questions_position_content"));

        ApiException e = assertThrows(ApiException.class, () -> service.create(request("Marketing", "Chung"), admin));

        assertEquals("Câu hỏi này đã có trong vị trí Chung (dùng chung cho mọi ngành)", e.getMessage());
    }

    @Test
    void createRethrowsIntegrityErrorsFromOtherConstraints() {
        DataIntegrityViolationException other = violation("ck_questions_level");
        when(questions.saveAndFlush(any(Question.class))).thenThrow(other);

        DataIntegrityViolationException thrown = assertThrows(DataIntegrityViolationException.class,
                () -> service.create(request("IT", "Chung"), admin));

        assertSame(other, thrown);
    }

    @Test
    void updateKeepsCreatorAndWritesAudit() {
        UUID id = UUID.randomUUID();
        Question q = existing(id);
        UUID creatorId = q.getCreatedBy().getId();
        when(questions.findById(id)).thenReturn(Optional.of(q));

        AdminQuestionDto dto = service.update(id, request("IT", "Chung"), admin);

        assertEquals(creatorId, dto.createdBy());
        assertEquals("Chung", q.getPosition());
        assertEquals(NOW, q.getUpdatedAt());
        assertEquals("UPDATE", savedAudit().getAction());
    }

    private static Question filled(UUID id) {
        Question q = existing(id);
        q.setContent("Hãy kể về một dự án bạn tự hào");
        q.setIndustry("IT");
        q.setPosition("Chung");
        q.setLevel(Question.Level.MEDIUM);
        q.setQuestionType(Question.Type.BEHAVIORAL);
        return q;
    }

    private List<AuditLog> savedAudits(int expected) {
        ArgumentCaptor<AuditLog> captor = ArgumentCaptor.forClass(AuditLog.class);
        verify(auditLogs, times(expected)).save(captor.capture());
        return captor.getAllValues();
    }

    @Test
    void updateListsChangedFieldsInTheAuditDetail() {
        UUID id = UUID.randomUUID();
        Question q = filled(id);
        when(questions.findById(id)).thenReturn(Optional.of(q));

        service.update(id, new QuestionUpsertRequest("Hãy kể về một dự án bạn tự hào", "IT", "Chung",
                Question.Level.HARD, Question.Type.BEHAVIORAL, "Nêu kết quả đo được", null), admin);

        assertEquals("Cập nhật độ khó, gợi ý trả lời", savedAudit().getDetail());
    }

    @Test
    void updateWithoutAnyChangeWritesNoAuditAndKeepsUpdatedAt() {
        UUID id = UUID.randomUUID();
        Question q = filled(id);
        when(questions.findById(id)).thenReturn(Optional.of(q));

        service.update(id, request("IT", "Chung"), admin);

        assertNull(q.getUpdatedAt());
        verify(auditLogs, never()).save(any(AuditLog.class));
    }

    @Test
    void updateCanHideTheQuestionAndLogsTheStatusChangeSeparately() {
        UUID id = UUID.randomUUID();
        Question q = filled(id);
        when(questions.findById(id)).thenReturn(Optional.of(q));
        when(sessions.usageByQuestionIds(List.of(id)))
                .thenReturn(List.<Object[]>of(new Object[] {id, 7L, new java.math.BigDecimal("64.25"), 1L}));

        AdminQuestionDto dto = service.update(id, new QuestionUpsertRequest("Nội dung mới", "IT", "Chung",
                Question.Level.MEDIUM, Question.Type.BEHAVIORAL, null, null, Question.Status.HIDDEN), admin);

        assertEquals(Question.Status.HIDDEN, dto.status());
        assertEquals(7, dto.practiceCount());
        assertEquals(new java.math.BigDecimal("64.3"), dto.averageScore());
        assertEquals(1, dto.failedCount());
        List<AuditLog> audits = savedAudits(2);
        assertEquals("UPDATE", audits.get(0).getAction());
        assertEquals("Cập nhật nội dung", audits.get(0).getDetail());
        assertEquals("HIDE", audits.get(1).getAction());
        assertEquals("Hiển thị → Ẩn", audits.get(1).getDetail());
    }

    @Test
    void updateCannotUnhideWithoutTheRestorePermission() {
        UUID id = UUID.randomUUID();
        Question q = filled(id);
        q.setStatus(Question.Status.HIDDEN);
        when(questions.findById(id)).thenReturn(Optional.of(q));
        SecurityContextHolder.getContext().setAuthentication(new UsernamePasswordAuthenticationToken(admin, null,
                List.of(new SimpleGrantedAuthority(Permissions.QUESTIONS_WRITE))));
        try {
            ApiException e = assertThrows(ApiException.class, () -> service.update(id, new QuestionUpsertRequest(
                    q.getContent(), "IT", "Chung", Question.Level.MEDIUM, Question.Type.BEHAVIORAL, null, null,
                    Question.Status.ACTIVE), admin));

            assertEquals(HttpStatus.FORBIDDEN, e.getStatus());
            assertEquals(Question.Status.HIDDEN, q.getStatus());
            verify(auditLogs, never()).save(any(AuditLog.class));
        } finally {
            SecurityContextHolder.clearContext();
        }
    }

    @Test
    void updateUnhidesWithTheRestorePermission() {
        UUID id = UUID.randomUUID();
        Question q = filled(id);
        q.setStatus(Question.Status.HIDDEN);
        when(questions.findById(id)).thenReturn(Optional.of(q));
        SecurityContextHolder.getContext().setAuthentication(new UsernamePasswordAuthenticationToken(admin, null,
                List.of(new SimpleGrantedAuthority(Permissions.QUESTIONS_WRITE),
                        new SimpleGrantedAuthority(Permissions.QUESTIONS_RESTORE))));
        try {
            service.update(id, new QuestionUpsertRequest(q.getContent(), "IT", "Chung", Question.Level.MEDIUM,
                    Question.Type.BEHAVIORAL, null, null, Question.Status.ACTIVE), admin);

            assertEquals(Question.Status.ACTIVE, q.getStatus());
            AuditLog audit = savedAudit();
            assertEquals("RESTORE", audit.getAction());
            assertEquals("Ẩn → Hiển thị", audit.getDetail());
        } finally {
            SecurityContextHolder.clearContext();
        }
    }

    @Test
    void createCanStartHidden() {
        AdminQuestionDto dto = service.create(new QuestionUpsertRequest("Câu mới", "IT", "Chung",
                Question.Level.EASY, Question.Type.INTRO, null, null, Question.Status.HIDDEN), admin);

        assertEquals(Question.Status.HIDDEN, dto.status());
        assertEquals("IT · Chung · Giới thiệu · Dễ · Ẩn ngay khi thêm", savedAudit().getDetail());
    }

    @Test
    void searchAttachesPracticeCountsOfThePage() {
        Question used = filled(UUID.randomUUID());
        used.setCreatedAt(NOW);
        Question unused = filled(UUID.randomUUID());
        unused.setCreatedAt(NOW);
        when(questions.findAll(any(org.springframework.data.jpa.domain.Specification.class),
                any(org.springframework.data.domain.Pageable.class)))
                .thenReturn(new org.springframework.data.domain.PageImpl<>(List.of(used, unused)));
        when(sessions.usageByQuestionIds(any()))
                .thenReturn(List.<Object[]>of(new Object[] {used.getId(), 12L, null, 0L}));

        var page = service.search(new AdminQuestionService.Filter(null, null, "IT", null, null, null), 0, 20);

        assertEquals(12, page.content().get(0).practiceCount());
        assertNull(page.content().get(0).averageScore());
        assertEquals(0, page.content().get(1).practiceCount());
    }

    @Test
    void updateUnknownQuestionIs404() {
        UUID id = UUID.randomUUID();
        when(questions.findById(id)).thenReturn(Optional.empty());

        ApiException e = assertThrows(ApiException.class, () -> service.update(id, request("IT", "Chung"), admin));

        assertEquals(HttpStatus.NOT_FOUND, e.getStatus());
    }

    @Test
    void updateMapsDuplicateIndexTo409() {
        UUID id = UUID.randomUUID();
        when(questions.findById(id)).thenReturn(Optional.of(existing(id)));
        when(questions.saveAndFlush(any(Question.class))).thenThrow(violation("uq_questions_position_content"));

        ApiException e = assertThrows(ApiException.class, () -> service.update(id, request("IT", "Chung"), admin));

        assertEquals("DUPLICATE_QUESTION", e.getCode());
    }

    @Test
    void deleteHidesQuestionAlreadyUsedInASession() {
        UUID id = UUID.randomUUID();
        Question q = existing(id);
        when(questions.findById(id)).thenReturn(Optional.of(q));
        when(sessions.countByQuestionId(id)).thenReturn(3L);

        service.delete(id, admin);

        assertEquals(Question.Status.HIDDEN, q.getStatus());
        assertEquals(NOW, q.getUpdatedAt());
        verify(questions, never()).delete(any(Question.class));
        AuditLog audit = savedAudit();
        assertEquals("HIDE", audit.getAction());
        assertEquals(id, audit.getEntityId());
        assertEquals("Đã dùng trong 3 phiên nên chuyển sang Ẩn thay vì xoá", audit.getDetail());
    }

    @Test
    void deletingAnAlreadyHiddenUsedQuestionChangesNothingAndWritesNoAudit() {
        UUID id = UUID.randomUUID();
        Question q = existing(id);
        q.setStatus(Question.Status.HIDDEN);
        when(questions.findById(id)).thenReturn(Optional.of(q));
        when(sessions.countByQuestionId(id)).thenReturn(3L);

        service.delete(id, admin);

        verify(questions, never()).saveAndFlush(any(Question.class));
        verify(auditLogs, never()).save(any(AuditLog.class));
    }

    @Test
    void deleteRemovesUnusedQuestionForGood() {
        UUID id = UUID.randomUUID();
        Question q = existing(id);
        when(questions.findById(id)).thenReturn(Optional.of(q));
        when(sessions.countByQuestionId(id)).thenReturn(0L);

        service.delete(id, admin);

        verify(questions).delete(q);
        verify(questions).flush();
        assertEquals(Question.Status.ACTIVE, q.getStatus());
        AuditLog audit = savedAudit();
        assertEquals("DELETE", audit.getAction());
        // Nhãn giữ lại nội dung để Nhật ký còn đọc được sau khi câu hỏi biến mất
        assertEquals(q.getContent(), audit.getEntityLabel());
        assertEquals("Chưa có lượt luyện nên xoá vĩnh viễn", audit.getDetail());
    }

    @Test
    void deleteFallsBackToHidingWhenASessionAppearsBeforeTheHardDelete() {
        UUID id = UUID.randomUUID();
        Question q = existing(id);
        when(questions.findById(id)).thenReturn(Optional.of(q));
        when(sessions.countByQuestionId(id)).thenReturn(0L);
        org.mockito.Mockito.doThrow(violation("fk_practice_sessions_question_id")).when(questions).flush();

        service.delete(id, admin);

        assertEquals(Question.Status.HIDDEN, q.getStatus());
        // Lần thử đầu bị hủy nên chỉ lần ẩn câu hỏi ghi audit
        verify(auditLogs, times(1)).save(any(AuditLog.class));
    }

    @Test
    void deleteRethrowsOtherIntegrityErrors() {
        UUID id = UUID.randomUUID();
        when(questions.findById(id)).thenReturn(Optional.of(existing(id)));
        DataIntegrityViolationException other = violation("fk_something_else");
        org.mockito.Mockito.doThrow(other).when(questions).flush();

        DataIntegrityViolationException thrown = assertThrows(DataIntegrityViolationException.class,
                () -> service.delete(id, admin));

        assertSame(other, thrown);
        verify(auditLogs, never()).save(any());
    }

    @Test
    void deleteUnknownQuestionIs404() {
        UUID id = UUID.randomUUID();
        when(questions.findById(id)).thenReturn(Optional.empty());

        ApiException e = assertThrows(ApiException.class, () -> service.delete(id, admin));

        assertEquals(HttpStatus.NOT_FOUND, e.getStatus());
        verify(auditLogs, never()).save(any());
    }

    @Test
    void restoreTurnsHiddenQuestionActiveAndWritesOneAudit() {
        UUID id = UUID.randomUUID();
        Question q = existing(id);
        q.setStatus(Question.Status.HIDDEN);
        when(questions.findById(id)).thenReturn(Optional.of(q));

        AdminQuestionDto dto = service.restore(id, admin);

        assertEquals(NOW, q.getUpdatedAt());
        assertEquals(Question.Status.ACTIVE, q.getStatus());
        assertEquals(Question.Status.ACTIVE, dto.status());
        verify(questions).saveAndFlush(q);
        AuditLog audit = savedAudit();
        assertEquals("RESTORE", audit.getAction());
        assertEquals("QUESTION", audit.getEntityType());
        assertEquals(id, audit.getEntityId());
        assertSame(adminEntity, audit.getAdmin());
    }

    @Test
    void restoreOfActiveQuestionIsIdempotentAndWritesNoAudit() {
        UUID id = UUID.randomUUID();
        Question q = existing(id);
        when(questions.findById(id)).thenReturn(Optional.of(q));

        AdminQuestionDto dto = service.restore(id, admin);

        assertEquals(Question.Status.ACTIVE, dto.status());
        verify(questions, never()).saveAndFlush(any(Question.class));
        verify(auditLogs, never()).save(any(AuditLog.class));
    }

    @Test
    void restoreUnknownQuestionIs404AndWritesNoAudit() {
        UUID id = UUID.randomUUID();
        when(questions.findById(id)).thenReturn(Optional.empty());

        ApiException e = assertThrows(ApiException.class, () -> service.restore(id, admin));

        assertEquals(HttpStatus.NOT_FOUND, e.getStatus());
        verify(auditLogs, never()).save(any(AuditLog.class));
    }
}
