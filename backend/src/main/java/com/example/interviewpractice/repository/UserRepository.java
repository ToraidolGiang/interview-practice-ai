package com.example.interviewpractice.repository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.example.interviewpractice.entity.User;

import jakarta.persistence.LockModeType;

/**
 * Các hàm theo email nhận email đã chuẩn hóa chữ thường. Dùng lower(email) thay vì IgnoreCase
 * (sinh upper(email)) để khớp chỉ mục uq_users_email trên lower(email).
 */
public interface UserRepository extends JpaRepository<User, UUID> {

    @Query("select u from User u where lower(u.email) = :email")
    Optional<User> findByEmail(@Param("email") String email);

    @Query("select count(u) > 0 from User u where lower(u.email) = :email")
    boolean existsByEmail(@Param("email") String email);

    // Một truy vấn nạp mọi role và permission của user: mỗi dòng là {mã role, mã permission}; permission
    // null khi role chưa có quyền nào (left join)
    @Query("select r.code, p.code from User u join u.roles r left join r.permissions p where u.id = :id")
    List<Object[]> findRoleAndPermissionCodes(@Param("id") UUID id);

    // SELECT ... FOR UPDATE: các lần đăng nhập cùng một tài khoản xếp hàng, nên bộ đếm sai không bị ghi đè
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select u from User u where lower(u.email) = :email")
    Optional<User> findByEmailForUpdate(@Param("email") String email);

    // Khoá dòng theo id để đổi trạng thái/role không ghi đè nhau và không đua với đăng nhập
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select u from User u where u.id = :id")
    Optional<User> findByIdForUpdate(@Param("id") UUID id);

    // Số admin ACTIVE (có role ADMIN trong user_roles); dùng để không để hệ thống hết admin
    @Query("select count(distinct u) from User u join u.roles r where r.code = 'ADMIN' and u.status = com.example.interviewpractice.entity.User.Status.ACTIVE")
    long countActiveAdmins();
}
