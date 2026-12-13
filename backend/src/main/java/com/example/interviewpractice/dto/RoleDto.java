package com.example.interviewpractice.dto;

import java.util.List;

import com.example.interviewpractice.entity.Role;

/** Role cùng các permission của nó, khớp schema RoleDetail trong openapi.yaml. */
public record RoleDto(String code, String name, List<PermissionDto> permissions) {

    public record PermissionDto(String code, String description) {
    }

    public static RoleDto from(Role role) {
        return new RoleDto(role.getCode(), role.getName(), role.getPermissions().stream()
                .map(p -> new PermissionDto(p.getCode(), p.getDescription()))
                .sorted(java.util.Comparator.comparing(PermissionDto::code)).toList());
    }
}
