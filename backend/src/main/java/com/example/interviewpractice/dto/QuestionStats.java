package com.example.interviewpractice.dto;

/** Số câu hỏi theo trạng thái cho dòng chip dưới tiêu đề trang Quản lý câu hỏi, khớp schema QuestionStats. */
public record QuestionStats(long total, long active, long hidden) {
}
