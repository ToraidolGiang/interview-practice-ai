package com.example.interviewpractice.util;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.List;

import org.junit.jupiter.api.Test;

class CsvParserTest {

    @Test
    void readsQuotedCellsWithCommasQuotesAndLineBreaks() {
        List<CsvParser.Row> rows = CsvParser.parse("﻿a,b\r\n\"x, y\",\"nói \"\"to\"\"\nhai dòng\"\r\n");

        assertThat(rows).hasSize(2);
        assertThat(rows.get(0).cells()).containsExactly("a", "b");
        assertThat(rows.get(1).cells()).containsExactly("x, y", "nói \"to\"\nhai dòng");
        assertThat(rows.get(1).line()).isEqualTo(2);
    }

    @Test
    void skipsBlankLinesButKeepsLineNumbers() {
        List<CsvParser.Row> rows = CsvParser.parse("h\n\n\"a\nb\"\n,\nc");

        assertThat(rows).extracting(CsvParser.Row::line).containsExactly(1, 3, 6);
        assertThat(rows.get(2).cells()).containsExactly("c");
    }

    @Test
    void keepsEmptyTrailingCells() {
        assertThat(CsvParser.parse("a,,\n").get(0).cells()).containsExactly("a", "", "");
    }

    @Test
    void unclosedQuoteReportsTheLineWhereItStarted() {
        assertThatThrownBy(() -> CsvParser.parse("h\nok\n\"mở mà không đóng\n"))
                .isInstanceOf(CsvParser.CsvFormatException.class)
                .hasMessageContaining("Dòng 3");
    }
}
