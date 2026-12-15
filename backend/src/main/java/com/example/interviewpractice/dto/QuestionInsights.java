package com.example.interviewpractice.dto;

import java.util.List;

/**
 * Khối "Câu hỏi cần chú ý" ở trang Quản lý câu hỏi, khớp schema QuestionInsights: luyện nhiều nhất, điểm TB thấp nhất
 * (chỉ xét câu có đủ số phiên đã chấm tối thiểu) và chấm lỗi nhiều nhất.
 */
public record QuestionInsights(List<AdminQuestionDto> mostPracticed, List<AdminQuestionDto> lowestScore,
        List<AdminQuestionDto> mostFailed, int minScoredForLowest) {
}
