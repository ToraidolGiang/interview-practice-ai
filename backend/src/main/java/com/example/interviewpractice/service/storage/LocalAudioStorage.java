package com.example.interviewpractice.service.storage;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

/**
 * Lưu audio trên đĩa cục bộ, chỉ dùng khi phát triển local (app.audio.storage=local) để không cần AWS.
 * Khóa có cùng dạng với bản S3: audio/{userId}/{sessionId}/{uuid}.{ext}.
 */
@Component
@ConditionalOnProperty(name = "app.audio.storage", havingValue = "local")
public class LocalAudioStorage implements AudioStorage {

    private static final Map<String, String> EXTENSIONS = Map.of(
            "audio/webm", "webm",
            "audio/ogg", "ogg",
            "audio/mpeg", "mp3",
            "audio/wav", "wav",
            "audio/mp4", "m4a");

    private static final Logger log = LoggerFactory.getLogger(LocalAudioStorage.class);

    private final Path root;

    public LocalAudioStorage(@Value("${app.audio.local-dir:./data/audio}") String dir) {
        this.root = Path.of(dir).toAbsolutePath().normalize();
        log.warn("Đang lưu audio cục bộ tại {} (chỉ dùng cho môi trường dev)", root);
    }

    @Override
    public String put(UUID userId, UUID sessionId, byte[] data, String contentType) {
        String key = "audio/" + userId + "/" + sessionId + "/" + UUID.randomUUID() + "."
                + EXTENSIONS.getOrDefault(contentType, "bin");
        try {
            Path file = resolve(key);
            Files.createDirectories(file.getParent());
            Files.write(file, data);
        } catch (IOException e) {
            throw new AudioStorageException("Không lưu được audio vào đĩa cục bộ", e);
        }
        return key;
    }

    @Override
    public byte[] get(String key) {
        try {
            return Files.readAllBytes(resolve(key));
        } catch (IOException e) {
            throw new AudioStorageException("Không đọc được audio từ đĩa cục bộ", e);
        }
    }

    @Override
    public void delete(String key) {
        try {
            Files.deleteIfExists(resolve(key));
        } catch (IOException e) {
            log.warn("Không xóa được audio mồ côi key={}", key, e);
        }
    }

    /** Chặn khóa thoát khỏi thư mục gốc (path traversal). */
    private Path resolve(String key) throws IOException {
        Path file = root.resolve(key).normalize();
        if (!file.startsWith(root)) {
            throw new IOException("Khóa audio không hợp lệ: " + key);
        }
        return file;
    }
}
