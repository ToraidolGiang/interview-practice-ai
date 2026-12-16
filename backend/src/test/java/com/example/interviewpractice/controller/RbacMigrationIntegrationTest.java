package com.example.interviewpractice.controller;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

import org.junit.jupiter.api.Test;

/** V6__rbac.sql: dữ liệu seed role/permission và dữ liệu cũ được chuyển sang user_roles. */
class RbacMigrationIntegrationTest extends AbstractSessionApiTest {

    private List<String> permissionsOf(String role) {
        return jdbc.queryForList("select p.code from role_permissions rp join roles r on r.id = rp.role_id "
                + "join permissions p on p.id = rp.permission_id where r.code = ? order by p.code", String.class, role);
    }

    @Test
    void migrationSeedsRolesAndPermissions() {
        assertThat(jdbc.queryForList("select code from roles", String.class))
                .containsExactlyInAnyOrder("CANDIDATE", "ADMIN");
        assertThat(jdbc.queryForList("select code from permissions", String.class)).containsExactlyInAnyOrder(
                "questions.read", "questions.write", "questions.restore", "analytics.read", "users.read",
                "users.lock", "roles.manage", "sessions.own", "audit.read", "scoring.read", "monitoring.read", "scoring.retry", "users.reset", "operations.manage");
    }

    @Test
    void candidateHasOnlyCandidatePermissionsAndAdminHasAll() {
        assertThat(permissionsOf("CANDIDATE")).containsExactly("questions.read", "sessions.own");
        assertThat(permissionsOf("ADMIN")).hasSize(
                jdbc.queryForObject("select count(*) from permissions", Integer.class));
    }

    @Test
    void everyUserHasExactlyOneRoleMatchingLegacyColumn() {
        // Người dùng tạo bằng repository (test) chưa có user_roles nên chỉ xét người có dòng, và
        // người dùng có sẵn khi migrate (dữ liệu cũ) phải khớp users.role
        Map<String, Long> mismatch = jdbc.queryForList("select u.id::text as id, count(ur.role_id) as n from users u "
                + "left join user_roles ur on ur.user_id = u.id left join roles r on r.id = ur.role_id "
                + "where ur.role_id is not null group by u.id having count(ur.role_id) <> 1 "
                + "or bool_or(r.code <> u.role)").stream()
                .collect(Collectors.toMap(m -> (String) m.get("id"), m -> ((Number) m.get("n")).longValue()));
        assertThat(mismatch).isEmpty();
    }
}
