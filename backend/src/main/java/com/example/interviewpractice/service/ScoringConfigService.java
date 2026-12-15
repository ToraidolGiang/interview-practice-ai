package com.example.interviewpractice.service;

import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import com.example.interviewpractice.dto.ScoringConfigDto;
import com.example.interviewpractice.entity.Question;
import com.example.interviewpractice.service.scoring.DeliveryCalculator;
import com.example.interviewpractice.service.scoring.QuoteValidator;
import com.example.interviewpractice.service.scoring.RubricConfig;
import com.example.interviewpractice.service.scoring.ScoreCalculator;

/** Trang Cấu hình chấm điểm (chỉ xem): đọc từ hằng số và cấu hình đang chạy, không lưu ở CSDL. */
@Service
public class ScoringConfigService {

    private static final String TTS = "FPT.AI Text-to-Speech";

    private final ScoringConfigDto.Models models;

    public ScoringConfigService(@Value("${ai.provider:gemini}") String provider,
            @Value("${ai.gemini.stt-model:}") String geminiStt, @Value("${ai.gemini.llm-model:}") String geminiLlm,
            @Value("${ai.groq.stt-model:}") String groqStt, @Value("${ai.groq.llm-model:}") String groqLlm) {
        boolean groq = "groq".equalsIgnoreCase(provider);
        this.models = groq
                ? new ScoringConfigDto.Models("Groq", groqStt, groqLlm, TTS)
                : new ScoringConfigDto.Models("Gemini", geminiStt, geminiLlm, TTS);
    }

    public ScoringConfigDto config() {
        List<ScoringConfigDto.TypeWeights> weights = Arrays.stream(Question.Type.values()).map(type -> {
            Map<String, Integer> map = new LinkedHashMap<>();
            RubricConfig.llmWeights(type).forEach((code, w) -> map.put(code.name(), w));
            map.put("DELIVERY", RubricConfig.DELIVERY_WEIGHT);
            return new ScoringConfigDto.TypeWeights(type.name(), map);
        }).toList();
        List<ScoringConfigDto.WpmBand> wpm = DeliveryCalculator.WPM_BANDS.stream()
                .map(b -> new ScoringConfigDto.WpmBand(b.getKey(),
                        b.getValue().stream().map(r -> new ScoringConfigDto.Range(r.min(), r.max())).toList()))
                .toList();
        List<ScoringConfigDto.FillerBand> fillers = DeliveryCalculator.FILLER_BANDS.stream()
                .map(b -> new ScoringConfigDto.FillerBand(b.getKey(), b.getValue())).toList();
        return new ScoringConfigDto(
                new ScoringConfigDto.Versions(RubricConfig.RUBRIC_VERSION, RubricConfig.PROMPT_VERSION,
                        DeliveryCalculator.FILLER_LIST_VERSION),
                weights, wpm, fillers, DeliveryCalculator.fillerTerms(), DeliveryCalculator.NOT_FILLERS,
                new ScoringConfigDto.Rules(ScoringPipeline.MIN_WORDS, ScoreCalculator.OFF_TOPIC_CAP,
                        QuoteValidator.MIN_SCORE_REQUIRING_QUOTE, QuoteValidator.DOWNGRADED_SCORE,
                        DeliveryCalculator.MIN_WORDS_FOR_DELIVERY),
                models);
    }
}
