package com.example.interviewpractice.service.storage;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.UUID;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class LocalAudioStorageTest {

    @TempDir
    Path dir;

    private LocalAudioStorage storage;
    private final UUID userId = UUID.randomUUID();
    private final UUID sessionId = UUID.randomUUID();

    @BeforeEach
    void setUp() {
        storage = new LocalAudioStorage(dir.toString());
    }

    @Test
    void putRoiGetTraVeDungByteVoiKhoaCungDangS3() {
        byte[] data = {1, 2, 3, 4};

        String key = storage.put(userId, sessionId, data, "audio/webm");

        assertTrue(key.startsWith("audio/" + userId + "/" + sessionId + "/"));
        assertTrue(key.endsWith(".webm"));
        assertArrayEquals(data, storage.get(key));
    }

    @Test
    void deleteXoaFileVaKhongNemKhiFileKhongTonTai() {
        String key = storage.put(userId, sessionId, new byte[] {9}, "audio/ogg");

        storage.delete(key);

        assertFalse(Files.exists(dir.resolve(key)));
        assertDoesNotThrow(() -> storage.delete(key));
    }

    @Test
    void getFileKhongTonTaiNemAudioStorageException() {
        assertThrows(AudioStorageException.class, () -> storage.get("audio/none/none/none.webm"));
    }

    @Test
    void khoaThoatKhoiThuMucGocBiTuChoi() {
        assertThrows(AudioStorageException.class, () -> storage.get("../ngoai.txt"));
        assertDoesNotThrow(() -> storage.delete("../ngoai.txt"));
    }
}
