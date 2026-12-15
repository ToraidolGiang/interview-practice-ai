package com.example.interviewpractice.dto;

import java.util.List;
import java.util.UUID;

import com.example.interviewpractice.service.AdminQuestionService;

import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

/** Body POST /admin/questions/bulk: thao tác và danh sách id (1-200 câu). */
public record QuestionBulkRequest(
        @NotNull(message = "Thiếu thao tác") AdminQuestionService.BulkAction action,
        @NotEmpty(message = "Chọn ít nhất một câu hỏi")
        @Size(max = 200, message = "Mỗi lần tối đa 200 câu hỏi") List<@NotNull UUID> ids) {
}
