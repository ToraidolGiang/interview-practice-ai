package com.example.interviewpractice.service;

import java.util.UUID;

import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.repository.UserRepository;

/**
 * Khoá (FOR UPDATE) hàng người thực hiện và hàng đích theo thứ tự id tăng dần trong cùng transaction, trước khi
 * ghi audit_logs (FK admin_id lấy FOR KEY SHARE trên hàng người thực hiện). Mọi giao dịch cùng khoá theo một
 * thứ tự nên không thể có chu trình chờ (deadlock) giữa các admin thao tác lên nhau.
 */
final class AdminRowLocks {

    private AdminRowLocks() {
    }

    /** Trả hàng đích đã khoá, hoặc null nếu không tồn tại. */
    static User lockActorAndTarget(UserRepository users, UUID actorId, UUID targetId) {
        if (actorId.equals(targetId)) {
            return users.findByIdForUpdate(targetId).orElse(null);
        }
        if (actorId.compareTo(targetId) < 0) {
            users.findByIdForUpdate(actorId);
            return users.findByIdForUpdate(targetId).orElse(null);
        }
        User target = users.findByIdForUpdate(targetId).orElse(null);
        users.findByIdForUpdate(actorId);
        return target;
    }
}
