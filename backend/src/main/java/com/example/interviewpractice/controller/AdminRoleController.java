package com.example.interviewpractice.controller;

import java.util.List;
import java.util.UUID;

import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.example.interviewpractice.dto.RoleDto;
import com.example.interviewpractice.dto.UpdateUserRolesRequest;
import com.example.interviewpractice.dto.UserRolesDto;
import com.example.interviewpractice.security.AuthUser;
import com.example.interviewpractice.service.AdminRoleService;

import jakarta.validation.Valid;

/** Quản lý vai trò (RBAC); SecurityConfig yêu cầu permission roles.manage cho cả hai endpoint. */
@RestController
@RequestMapping("/admin")
public class AdminRoleController {

    private final AdminRoleService adminRoleService;

    public AdminRoleController(AdminRoleService adminRoleService) {
        this.adminRoleService = adminRoleService;
    }

    @GetMapping("/roles")
    public List<RoleDto> list() {
        return adminRoleService.listRoles();
    }

    @PutMapping("/users/{userId}/roles")
    public UserRolesDto setRoles(@PathVariable UUID userId, @Valid @RequestBody UpdateUserRolesRequest request,
            @AuthenticationPrincipal AuthUser admin) {
        return adminRoleService.setRoles(userId, request.roleCodes(), admin);
    }
}
