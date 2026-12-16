package com.example.interviewpractice.util;

/** Ghi ô CSV an toàn: escape theo RFC 4180 và chống formula injection khi mở bằng Excel. */
public final class CsvCells {

    /** Ký tự đầu ô khiến Excel coi là công thức; ô như vậy được thêm dấu nháy đơn phía trước. */
    public static final String FORMULA_PREFIXES = "=+-@\t\r";

    private CsvCells() {
    }

    public static String cell(String value) {
        String text = value == null ? "" : value;
        if (!text.isEmpty() && FORMULA_PREFIXES.indexOf(text.charAt(0)) >= 0) {
            text = "'" + text;
        }
        return "\"" + text.replace("\"", "\"\"") + "\"";
    }

    /** Ngược của cell() khi đọc lại file do hệ thống xuất: bỏ dấu nháy đơn đã thêm trước ký tự công thức. */
    public static String unprotect(String value) {
        if (value.length() >= 2 && value.charAt(0) == '\'' && FORMULA_PREFIXES.indexOf(value.charAt(1)) >= 0) {
            return value.substring(1);
        }
        return value;
    }
}
