package com.example.interviewpractice.controller;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RequestPart;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

import com.example.interviewpractice.dto.AdminQuestionDto;
import com.example.interviewpractice.dto.BulkResult;
import com.example.interviewpractice.dto.PageResponse;
import com.example.interviewpractice.dto.QuestionBulkRequest;
import com.example.interviewpractice.dto.QuestionImportResult;
import com.example.interviewpractice.dto.QuestionInsights;
import com.example.interviewpractice.dto.QuestionStats;
import com.example.interviewpractice.dto.QuestionUpsertRequest;
import com.example.interviewpractice.entity.Question;
import com.example.interviewpractice.repository.QuestionSpecifications;
import com.example.interviewpractice.security.AuthUser;
import com.example.interviewpractice.service.AdminQuestionService;
import com.example.interviewpractice.service.QuestionImportService;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.Size;

/** Quản trị câu hỏi (UC8); SecurityConfig yêu cầu questions.write (khôi phục: questions.restore). */
@RestController
@RequestMapping("/admin/questions")
public class AdminQuestionController {

    private final AdminQuestionService adminQuestionService;
    private final QuestionImportService questionImportService;

    public AdminQuestionController(AdminQuestionService adminQuestionService,
            QuestionImportService questionImportService) {
        this.adminQuestionService = adminQuestionService;
        this.questionImportService = questionImportService;
    }

    @GetMapping
    public PageResponse<AdminQuestionDto> list(
            @RequestParam(required = false) Question.Status status,
            @RequestParam(required = false)
            @Size(max = QuestionSpecifications.MAX_KEYWORD_LENGTH, message = "Từ khóa tối đa 200 ký tự") String keyword,
            @RequestParam(required = false) @Size(max = 100, message = "Ngành tối đa 100 ký tự") String industry,
            @RequestParam(required = false) @Size(max = 100, message = "Vị trí tối đa 100 ký tự") String position,
            @RequestParam(required = false) Question.Level level,
            @RequestParam(required = false) Question.Type questionType,
            @RequestParam(defaultValue = "0")
            @Min(value = 0, message = "page phải từ 0 đến 1000000")
            @Max(value = QuestionSpecifications.MAX_PAGE, message = "page phải từ 0 đến 1000000") int page,
            @RequestParam(defaultValue = "20")
            @Min(value = 1, message = "size phải từ 1 đến 100")
            @Max(value = 100, message = "size phải từ 1 đến 100") int size) {
        return adminQuestionService.search(new AdminQuestionService.Filter(status, keyword, blankToNull(industry),
                blankToNull(position), level, questionType), page, size);
    }

    /**
     * Nhập câu hỏi từ file CSV UTF-8 (phần "file" của multipart). dryRun=true (mặc định) chỉ kiểm tra từng dòng;
     * dryRun=false lưu các dòng hợp lệ, bỏ qua dòng lỗi.
     */
    @PostMapping(value = "/import", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public QuestionImportResult importCsv(@RequestPart("file") MultipartFile file,
            @RequestParam(defaultValue = "true") boolean dryRun, @AuthenticationPrincipal AuthUser admin)
            throws IOException {
        byte[] bytes = file.getBytes();
        return dryRun ? questionImportService.preview(bytes) : questionImportService.importFile(bytes, admin);
    }

    /** Ẩn, hiện lại hoặc xoá nhiều câu một lần; xem AdminQuestionService.bulk. */
    @PostMapping("/bulk")
    public BulkResult bulk(@Valid @RequestBody QuestionBulkRequest request, @AuthenticationPrincipal AuthUser admin) {
        return adminQuestionService.bulk(request.ids(), request.action(), admin);
    }

    /** CSV ngân hàng câu hỏi theo bộ lọc (cùng định dạng file nhập). */
    @GetMapping("/export")
    public ResponseEntity<byte[]> export(
            @RequestParam(required = false) Question.Status status,
            @RequestParam(required = false)
            @Size(max = QuestionSpecifications.MAX_KEYWORD_LENGTH, message = "Từ khóa tối đa 200 ký tự") String keyword,
            @RequestParam(required = false) @Size(max = 100, message = "Ngành tối đa 100 ký tự") String industry,
            @RequestParam(required = false) @Size(max = 100, message = "Vị trí tối đa 100 ký tự") String position,
            @RequestParam(required = false) Question.Level level,
            @RequestParam(required = false) Question.Type questionType) {
        byte[] body = adminQuestionService.exportCsv(new AdminQuestionService.Filter(status, keyword,
                blankToNull(industry), blankToNull(position), level, questionType)).getBytes(StandardCharsets.UTF_8);
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION,
                        ContentDisposition.attachment().filename("ngan-hang-cau-hoi.csv").build().toString())
                .contentType(new MediaType("text", "csv", StandardCharsets.UTF_8)).body(body);
    }

    /** Câu hỏi cần chú ý: luyện nhiều nhất, điểm TB thấp nhất, chấm lỗi nhiều nhất. */
    @GetMapping("/insights")
    public QuestionInsights insights(
            @RequestParam(required = false) @Size(max = 100, message = "Ngành tối đa 100 ký tự") String industry,
            @RequestParam(required = false) @Size(max = 100, message = "Vị trí tối đa 100 ký tự") String position,
            @RequestParam(defaultValue = "5")
            @Min(value = 1, message = "limit phải từ 1 đến 20")
            @Max(value = 20, message = "limit phải từ 1 đến 20") int limit) {
        return adminQuestionService.insights(blankToNull(industry), blankToNull(position), limit);
    }

    /** Số câu tổng, đang hiển thị, đã ẩn (không phụ thuộc bộ lọc). */
    @GetMapping("/stats")
    public QuestionStats stats() {
        return adminQuestionService.stats();
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public AdminQuestionDto create(@Valid @RequestBody QuestionUpsertRequest request,
            @AuthenticationPrincipal AuthUser admin) {
        return adminQuestionService.create(request, admin);
    }

    @PutMapping("/{id}")
    public AdminQuestionDto update(@PathVariable UUID id, @Valid @RequestBody QuestionUpsertRequest request,
            @AuthenticationPrincipal AuthUser admin) {
        return adminQuestionService.update(id, request, admin);
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void delete(@PathVariable UUID id, @AuthenticationPrincipal AuthUser admin) {
        adminQuestionService.delete(id, admin);
    }

    @PostMapping("/{id}/restore")
    public AdminQuestionDto restore(@PathVariable UUID id, @AuthenticationPrincipal AuthUser admin) {
        return adminQuestionService.restore(id, admin);
    }

    private static String blankToNull(String value) {
        return value == null || value.isBlank() ? null : value.trim();
    }
}
