package com.example.interviewpractice.demo;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

/** Test cố ý đỏ để minh chứng Branch Protection chặn merge. PR này sẽ đóng, không merge. */
class MinhChungCiDoTest {

    @Test
    void CongHaiSo_CoYSai_DeLamCiDo() {
        assertEquals(5, 2 + 2);
    }
}
