package com.example.interviewpractice.service;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;

import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.example.interviewpractice.dto.ErrorResponse;
import com.example.interviewpractice.dto.RoleDto;
import com.example.interviewpractice.dto.UserRolesDto;
import com.example.interviewpractice.entity.Role;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.exception.ApiException;
import com.example.interviewpractice.repository.RoleRepository;
import com.example.interviewpractice.repository.UserRepository;
import com.example.interviewpractice.security.AuthUser;

/**
 * Quản lý vai trò (RBAC): xem role cùng permission và đặt tập role của người dùng. Mỗi role được thêm/bớt ghi một
 * AuditLog (ASSIGN_ROLE/REVOKE_ROLE, entityType ROLE_ASSIGNMENT, entityId là người bị đổi) trong cùng transaction.
 */
@Service
public class AdminRoleService {

    static final String ENTITY_TYPE = "ROLE_ASSIGNMENT";

    private final RoleRepository roles;
    private final UserRepository users;
    private final AuditService auditService;

    public AdminRoleService(RoleRepository roles, UserRepository users, AuditService auditService) {
        this.roles = roles;
        this.users = users;
        this.auditService = auditService;
    }

    @Transactional(readOnly = true)
    public List<RoleDto> listRoles() {
        return roles.findAll().stream().sorted(Comparator.comparing(Role::getCode)).map(RoleDto::from).toList();
    }

    /**
     * Thay toàn bộ tập role của người dùng. Thứ tự kiểm: mã role không tồn tại (400), người dùng không tồn tại hoặc
     * là "Hệ thống" (404), admin tự bỏ role ADMIN của chính mình (409 CANNOT_REVOKE_OWN_ADMIN). Tập không đổi: 200,
     * không ghi log. Cột cũ users.role đồng bộ: ADMIN nếu có role ADMIN, ngược lại CANDIDATE.
     */
    @Transactional
    public UserRolesDto setRoles(UUID userId, List<String> roleCodes, AuthUser admin) {
        Set<String> requested = new LinkedHashSet<>(roleCodes);
        Map<String, Role> found = roles.findAll().stream().collect(Collectors.toMap(Role::getCode, Function.identity()));
        List<String> unknown = requested.stream().filter(code -> !found.containsKey(code)).toList();
        if (!unknown.isEmpty()) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu không hợp lệ",
                    List.of(new ErrorResponse.FieldError("roleCodes", "Role không tồn tại: " + String.join(", ", unknown))));
        }
        User user = SystemAccount.isSystem(userId) ? null : AdminRowLocks.lockActorAndTarget(users, admin.id(), userId);
        if (user == null) {
            throw new ApiException(HttpStatus.NOT_FOUND, "NOT_FOUND", "Không tìm thấy người dùng");
        }
        Set<String> before = user.getRoles().stream().map(Role::getCode)
                .collect(Collectors.toCollection(LinkedHashSet::new));
        if (admin.id().equals(userId) && before.contains(Role.ADMIN) && !requested.contains(Role.ADMIN)) {
            throw new ApiException(HttpStatus.CONFLICT, "CANNOT_REVOKE_OWN_ADMIN",
                    "Không thể tự thu hồi role ADMIN của chính mình");
        }
        if (!before.equals(requested)) {
            user.getRoles().clear();
            requested.forEach(code -> user.getRoles().add(found.get(code)));
            user.setRole(requested.contains(Role.ADMIN) ? User.Role.ADMIN : User.Role.CANDIDATE);
            users.saveAndFlush(user);
            if (before.contains(Role.ADMIN) && !requested.contains(Role.ADMIN) && users.countActiveAdmins() == 0) {
                throw new ApiException(HttpStatus.CONFLICT, "LAST_ADMIN",
                        "Không thể thu hồi role ADMIN của quản trị viên ACTIVE cuối cùng");
            }
            String detail = "before=" + sorted(before) + "; after=" + sorted(requested);
            requested.stream().filter(code -> !before.contains(code)).forEach(
                    code -> auditService.record(admin.id(), "ASSIGN_ROLE", ENTITY_TYPE, userId, user.getEmail(),
                            "role=" + code + "; " + detail));
            before.stream().filter(code -> !requested.contains(code)).forEach(
                    code -> auditService.record(admin.id(), "REVOKE_ROLE", ENTITY_TYPE, userId, user.getEmail(),
                            "role=" + code + "; " + detail));
        }
        return new UserRolesDto(userId, user.getRole(), sorted(requested));
    }

    private static List<String> sorted(Set<String> codes) {
        List<String> list = new ArrayList<>(codes);
        list.sort(Comparator.naturalOrder());
        return list;
    }
}
