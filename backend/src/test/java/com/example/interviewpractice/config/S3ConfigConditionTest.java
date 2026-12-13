package com.example.interviewpractice.config;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.runner.ApplicationContextRunner;

import software.amazon.awssdk.services.s3.S3Client;

/** Kiểm bean S3Client chỉ dựng khi lưu audio bằng S3 (mặc định); chế độ local không cần khóa AWS. */
class S3ConfigConditionTest {

    private final ApplicationContextRunner runner = new ApplicationContextRunner()
            .withUserConfiguration(S3Config.class)
            .withPropertyValues(
                    "aws.access-key-id=test-key",
                    "aws.secret-access-key=test-secret",
                    "aws.region=ap-southeast-1",
                    "aws.s3.bucket=test-bucket");

    @Test
    void mac_dinh_dung_s3_client() {
        runner.run(ctx -> assertThat(ctx).hasSingleBean(S3Client.class));
    }

    @Test
    void storage_s3_dung_s3_client() {
        runner.withPropertyValues("app.audio.storage=s3")
                .run(ctx -> assertThat(ctx).hasSingleBean(S3Client.class));
    }

    @Test
    void storage_local_khong_dung_s3_client_va_khong_can_khoa_aws() {
        new ApplicationContextRunner()
                .withUserConfiguration(S3Config.class)
                .withPropertyValues("app.audio.storage=local")
                .run(ctx -> assertThat(ctx).doesNotHaveBean(S3Client.class));
    }
}
