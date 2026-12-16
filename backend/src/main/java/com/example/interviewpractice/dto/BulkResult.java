package com.example.interviewpractice.dto;

/** Kết quả thao tác hàng loạt trên câu hỏi, khớp schema QuestionBulkResult. unchanged: đã ở trạng thái đích. */
public record BulkResult(int hidden, int deleted, int restored, int unchanged, int notFound) {
}
