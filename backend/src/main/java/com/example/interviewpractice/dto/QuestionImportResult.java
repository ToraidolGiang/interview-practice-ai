package com.example.interviewpractice.dto;

import java.util.List;

/**
 * Kết quả kiểm tra (dryRun) hoặc nhập file CSV câu hỏi, khớp schema QuestionImportResult. imported là số câu đã lưu
 * (0 khi dryRun); mỗi dòng có errors rỗng nghĩa là hợp lệ.
 */
public record QuestionImportResult(int totalRows, int validRows, int errorRows, int imported, boolean dryRun,
        List<Row> rows) {

    /** Một dòng dữ liệu đã chuẩn hoá (giá trị mã như ACTIVE, TECHNICAL) cùng các lỗi tiếng Việt của dòng. */
    public record Row(int line, String content, String industry, String position, String level, String questionType,
            String status, List<String> errors) {
    }
}
