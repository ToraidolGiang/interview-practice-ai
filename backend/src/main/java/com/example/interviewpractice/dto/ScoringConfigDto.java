package com.example.interviewpractice.dto;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

/**
 * Cấu hình chấm điểm đang chạy (chỉ xem), khớp schema ScoringConfig. Lấy trực tiếp từ hằng số của bộ chấm
 * (RubricConfig, DeliveryCalculator, ScoreCalculator...) nên không lệch với cách hệ thống thực sự tính điểm.
 */
public record ScoringConfigDto(Versions versions, List<TypeWeights> weights, List<WpmBand> wpmBands,
        List<FillerBand> fillerBands, List<String> fillerTerms, List<String> notFillers, Rules rules,
        Models models) {

    public record Versions(String rubric, String prompt, String fillerList) {
    }

    /** Trọng số (%) theo mã tiêu chí, gồm cả DELIVERY; tiêu chí không áp dụng cho loại câu thì không có khoá. */
    public record TypeWeights(String questionType, Map<String, Integer> weights) {
    }

    public record Range(int min, int max) {
    }

    public record WpmBand(int score, List<Range> ranges) {
    }

    /** Tỷ lệ từ đệm trên 100 từ không vượt maxRate thì được score. */
    public record FillerBand(int score, int maxRate) {
    }

    public record Rules(int minWords, BigDecimal offTopicCap, int minScoreRequiringQuote, int downgradedScore,
            int minWordsForDelivery) {
    }

    public record Models(String provider, String stt, String llm, String tts) {
    }
}
