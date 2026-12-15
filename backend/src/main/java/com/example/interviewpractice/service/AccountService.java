package com.example.interviewpractice.service;

import java.time.Clock;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.example.interviewpractice.dto.AccountDto;
import com.example.interviewpractice.dto.ChangePasswordRequest;
import com.example.interviewpractice.dto.ErrorResponse;
import com.example.interviewpractice.dto.UpdateProfileRequest;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.exception.ApiException;
import com.example.interviewpractice.repository.UserRepository;

/**
 * Tài khoản của chính người đang đăng nhập (trang Tài khoản quản trị, dùng được cho cả ứng viên): xem hồ sơ,
 * sửa họ tên, đổi mật khẩu. Nhập sai mật khẩu hiện tại được đếm chung với đăng nhập sai và khoá tạm như đăng nhập,
 * để phiên bị chiếm không dò được mật khẩu.
 */
@Service
public class AccountService {

    private final UserRepository users;
    private final PasswordEncoder passwordEncoder;
    private final Clock clock;

    public AccountService(UserRepository users, PasswordEncoder passwordEncoder, Clock clock) {
        this.users = users;
        this.passwordEncoder = passwordEncoder;
        this.clock = clock;
    }

    @Transactional(readOnly = true)
    public AccountDto me(UUID userId) {
        return AccountDto.from(users.findById(userId).orElseThrow(AccountService::notFound));
    }

    @Transactional
    public AccountDto updateProfile(UUID userId, UpdateProfileRequest request) {
        User user = users.findByIdForUpdate(userId).orElseThrow(AccountService::notFound);
        user.setFullName(request.fullName().trim());
        users.saveAndFlush(user);
        return AccountDto.from(user);
    }

    // Lần nhập sai phải được lưu dù trả lỗi, nên không rollback khi ném ApiException
    @Transactional(noRollbackFor = ApiException.class)
    public void changePassword(UUID userId, ChangePasswordRequest request) {
        if (!request.newPassword().equals(request.confirmPassword())) {
            throw invalid("confirmPassword", "Mật khẩu nhập lại không khớp");
        }
        Instant now = clock.instant();
        User user = users.findByIdForUpdate(userId).orElseThrow(AccountService::notFound);
        if (user.getLockedUntil() != null && user.getLockedUntil().isAfter(now)) {
            throw new ApiException(HttpStatus.TOO_MANY_REQUESTS, "ACCOUNT_LOCKED",
                    "Nhập sai mật khẩu quá nhiều lần, vui lòng thử lại sau ít phút");
        }
        if (!passwordEncoder.matches(request.currentPassword(), user.getPasswordHash())) {
            int failures = user.getFailedLoginCount() + 1;
            if (failures >= AuthService.MAX_FAILED_LOGINS) {
                user.setLockedUntil(now.plus(AuthService.LOCK_DURATION));
                failures = 0;
            }
            user.setFailedLoginCount(failures);
            throw invalid("currentPassword", "Mật khẩu hiện tại không đúng");
        }
        if (passwordEncoder.matches(request.newPassword(), user.getPasswordHash())) {
            throw invalid("newPassword", "Mật khẩu mới phải khác mật khẩu hiện tại");
        }
        user.setPasswordHash(passwordEncoder.encode(request.newPassword()));
        user.setFailedLoginCount(0);
        user.setLockedUntil(null);
    }

    private static ApiException invalid(String field, String message) {
        return new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu không hợp lệ",
                List.of(new ErrorResponse.FieldError(field, message)));
    }

    private static ApiException notFound() {
        return new ApiException(HttpStatus.NOT_FOUND, "NOT_FOUND", "Không tìm thấy tài khoản");
    }
}
