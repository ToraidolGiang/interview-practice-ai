package com.example.interviewpractice.util;

import java.util.ArrayList;
import java.util.List;

/**
 * Đọc CSV theo RFC 4180: dấu phẩy ngăn cột, ô trong ngoặc kép được chứa dấu phẩy, xuống dòng và "" (nháy kép thoát).
 * Chấp nhận CRLF hoặc LF, bỏ BOM đầu file, bỏ dòng trống hoàn toàn. Mỗi bản ghi kèm số dòng bắt đầu (tính từ 1)
 * để báo lỗi đúng dòng người dùng thấy trong trình soạn thảo.
 */
public final class CsvParser {

    /** Một bản ghi: số dòng đầu tiên của nó trong file và các ô. */
    public record Row(int line, List<String> cells) {
    }

    /** Nháy kép không đóng tới cuối file. */
    public static class CsvFormatException extends RuntimeException {
        private final int line;

        public CsvFormatException(int line, String message) {
            super(message);
            this.line = line;
        }

        public int getLine() {
            return line;
        }
    }

    private CsvParser() {
    }

    public static List<Row> parse(String text) {
        String s = text.startsWith("﻿") ? text.substring(1) : text;
        List<Row> rows = new ArrayList<>();
        List<String> cells = new ArrayList<>();
        StringBuilder cell = new StringBuilder();
        boolean quoted = false;
        boolean cellStarted = false;
        int line = 1;
        int rowStart = 1;
        int quoteStart = 1;
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (quoted) {
                if (c == '"') {
                    if (i + 1 < s.length() && s.charAt(i + 1) == '"') {
                        cell.append('"');
                        i++;
                    } else {
                        quoted = false;
                    }
                } else {
                    if (c == '\n') {
                        line++;
                    }
                    cell.append(c);
                }
                continue;
            }
            switch (c) {
                case '"' -> {
                    if (cell.isEmpty() && !cellStarted) {
                        quoted = true;
                        cellStarted = true;
                        quoteStart = line;
                    } else {
                        // Nháy kép giữa ô không có ngoặc: giữ nguyên như ký tự thường (Excel cũng làm vậy)
                        cell.append(c);
                    }
                }
                case ',' -> {
                    cells.add(cell.toString());
                    cell.setLength(0);
                    cellStarted = false;
                }
                case '\r' -> {
                    // CR trước LF bỏ qua; CR đứng một mình coi như xuống dòng
                    if (i + 1 >= s.length() || s.charAt(i + 1) != '\n') {
                        rowStart = endRow(rows, cells, cell, rowStart, ++line);
                        cellStarted = false;
                    }
                }
                case '\n' -> {
                    rowStart = endRow(rows, cells, cell, rowStart, ++line);
                    cellStarted = false;
                }
                default -> {
                    cell.append(c);
                    cellStarted = true;
                }
            }
        }
        if (quoted) {
            throw new CsvFormatException(quoteStart, "Dòng " + quoteStart + ": dấu nháy kép không được đóng");
        }
        endRow(rows, cells, cell, rowStart, line);
        return rows;
    }

    private static int endRow(List<Row> rows, List<String> cells, StringBuilder cell, int rowStart, int nextLine) {
        cells.add(cell.toString());
        cell.setLength(0);
        boolean blank = cells.stream().allMatch(String::isBlank);
        if (!blank) {
            rows.add(new Row(rowStart, List.copyOf(cells)));
        }
        cells.clear();
        return nextLine;
    }
}
