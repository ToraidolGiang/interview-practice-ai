package com.example.interviewpractice.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.contains;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.util.HashSet;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;

import com.example.interviewpractice.dto.UserRolesDto;
import com.example.interviewpractice.entity.Role;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.exception.ApiException;
import com.example.interviewpractice.repository.RoleRepository;
import com.example.interviewpractice.repository.UserRepository;
import com.example.interviewpractice.security.AuthUser;

class AdminRoleServiceTest {

    private final RoleRepository roles = mock(RoleRepository.class);
    private final UserRepository users = mock(UserRepository.class);
    private final AuditService audit = mock(AuditService.class);
    private final AuthUser admin = new AuthUser(UUID.randomUUID(), "admin@example.com", User.Role.ADMIN);
    private final Role candidateRole = roleOf(Role.CANDIDATE);
    private final Role adminRole = roleOf(Role.ADMIN);
    private final Role customRole = roleOf("REVIEWER");
    private AdminRoleService service;

    @BeforeEach
    void setUp() {
        service = new AdminRoleService(roles, users, audit);
        when(roles.findAll()).thenReturn(List.of(candidateRole, adminRole, customRole));
    }

    private static Role roleOf(String code) {
        Role r = mock(Role.class);
        when(r.getCode()).thenReturn(code);
        return r;
    }

    private User userWith(UUID id, User.Role legacy, Role... held) {
        User u = new User();
        u.setId(id);
        u.setRole(legacy);
        u.setRoles(new HashSet<>(Set.of(held)));
        when(users.findByIdForUpdate(id)).thenReturn(Optional.of(u));
        return u;
    }

    private ApiException failure(UUID id, List<String> codes, AuthUser actor) {
        return assertThrows(ApiException.class, () -> service.setRoles(id, codes, actor));
    }

    @Test
    void setRoles_promoteToAdmin_updatesRolesSyncsLegacyColumnAndAuditsAssign() {
        UUID id = UUID.randomUUID();
        User target = userWith(id, User.Role.CANDIDATE, candidateRole);

        UserRolesDto result = service.setRoles(id, List.of("CANDIDATE", "ADMIN"), admin);

        assertEquals(User.Role.ADMIN, target.getRole());
        assertEquals(List.of("ADMIN", "CANDIDATE"), result.roleCodes());
        verify(users).saveAndFlush(target);
        verify(audit).record(any(), anyString(), anyString(), any(), any(), anyString());
        verify(audit).record(org.mockito.ArgumentMatchers.eq(admin.id()), org.mockito.ArgumentMatchers.eq("ASSIGN_ROLE"),
                org.mockito.ArgumentMatchers.eq("ROLE_ASSIGNMENT"), org.mockito.ArgumentMatchers.eq(id), any(),
                contains("role=ADMIN"));
    }

    @Test
    void setRoles_replaceAdminWithCustomRole_auditsRevokeAndAssignAndSetsLegacyCandidate() {
        UUID id = UUID.randomUUID();
        User target = userWith(id, User.Role.ADMIN, adminRole);
        when(users.countActiveAdmins()).thenReturn(1L);

        service.setRoles(id, List.of("REVIEWER"), admin);

        assertEquals(User.Role.CANDIDATE, target.getRole());
        verify(audit).record(org.mockito.ArgumentMatchers.eq(admin.id()), org.mockito.ArgumentMatchers.eq("REVOKE_ROLE"),
                org.mockito.ArgumentMatchers.eq("ROLE_ASSIGNMENT"), org.mockito.ArgumentMatchers.eq(id), any(),
                contains("before=[ADMIN]; after=[REVIEWER]"));
        verify(audit).record(org.mockito.ArgumentMatchers.eq(admin.id()), org.mockito.ArgumentMatchers.eq("ASSIGN_ROLE"),
                org.mockito.ArgumentMatchers.eq("ROLE_ASSIGNMENT"), org.mockito.ArgumentMatchers.eq(id), any(),
                contains("role=REVIEWER"));
    }

    @Test
    void setRoles_sameSet_returnsWithoutSaveOrAudit() {
        UUID id = UUID.randomUUID();
        userWith(id, User.Role.CANDIDATE, candidateRole);

        UserRolesDto result = service.setRoles(id, List.of("CANDIDATE", "CANDIDATE"), admin);

        assertEquals(List.of("CANDIDATE"), result.roleCodes());
        verify(users, never()).saveAndFlush(any());
        verify(audit, never()).record(any(), any(), any(), any(), any(), any());
    }

    @Test
    void setRoles_unknownRoleCode_throws400WithoutLoadingUserOrAudit() {
        UUID id = UUID.randomUUID();

        ApiException e = failure(id, List.of("CANDIDATE", "NOPE"), admin);

        assertEquals(HttpStatus.BAD_REQUEST, e.getStatus());
        verify(users, never()).findByIdForUpdate(any());
        verify(audit, never()).record(any(), any(), any(), any(), any(), any());
    }

    @Test
    void setRoles_unknownUser_throws404WithoutAudit() {
        UUID id = UUID.randomUUID();
        when(users.findByIdForUpdate(id)).thenReturn(Optional.empty());

        assertEquals(HttpStatus.NOT_FOUND, failure(id, List.of("ADMIN"), admin).getStatus());
        verify(audit, never()).record(any(), any(), any(), any(), any(), any());
    }

    @Test
    void setRoles_systemAccount_throws404WithoutTouchingRepository() {
        assertEquals(HttpStatus.NOT_FOUND, failure(SystemAccount.ID, List.of("CANDIDATE"), admin).getStatus());
        verify(users, never()).findByIdForUpdate(any());
        verify(audit, never()).record(any(), any(), any(), any(), any(), any());
    }

    @Test
    void setRoles_adminRevokesOwnAdmin_throwsCannotRevokeOwnAdminWithoutAudit() {
        User self = userWith(admin.id(), User.Role.ADMIN, adminRole);

        ApiException e = failure(admin.id(), List.of("CANDIDATE"), admin);

        assertEquals("CANNOT_REVOKE_OWN_ADMIN", e.getCode());
        assertEquals(HttpStatus.CONFLICT, e.getStatus());
        assertEquals(User.Role.ADMIN, self.getRole());
        verify(users, never()).saveAndFlush(any());
        verify(audit, never()).record(any(), any(), any(), any(), any(), any());
    }

    @Test
    void setRoles_adminAddsRoleToSelfKeepingAdmin_isAllowed() {
        userWith(admin.id(), User.Role.ADMIN, adminRole);

        service.setRoles(admin.id(), List.of("ADMIN", "REVIEWER"), admin);

        verify(audit).record(org.mockito.ArgumentMatchers.eq(admin.id()), org.mockito.ArgumentMatchers.eq("ASSIGN_ROLE"),
                org.mockito.ArgumentMatchers.eq("ROLE_ASSIGNMENT"), org.mockito.ArgumentMatchers.eq(admin.id()), any(),
                contains("role=REVIEWER"));
    }

    @Test
    void setRoles_revokeAdminWouldLeaveNoActiveAdmin_throwsLastAdminWithoutAudit() {
        UUID id = UUID.randomUUID();
        userWith(id, User.Role.ADMIN, adminRole);
        when(users.countActiveAdmins()).thenReturn(0L);

        ApiException e = failure(id, List.of("REVIEWER"), admin);

        assertEquals("LAST_ADMIN", e.getCode());
        assertEquals(HttpStatus.CONFLICT, e.getStatus());
        verify(audit, never()).record(any(), any(), any(), any(), any(), any());
    }

    @Test
    void setRoles_locksActorAndTargetInAscendingIdOrder() {
        UUID low = new UUID(1, 1);
        UUID high = new UUID(1, 2);
        for (UUID[] pair : new UUID[][] {{low, high}, {high, low}}) {
            AuthUser actor = new AuthUser(pair[0], "a@example.com", User.Role.ADMIN);
            org.mockito.Mockito.clearInvocations(users);
            userWith(pair[1], User.Role.CANDIDATE, candidateRole);

            service.setRoles(pair[1], List.of("CANDIDATE"), actor);

            org.mockito.InOrder order = org.mockito.Mockito.inOrder(users);
            order.verify(users).findByIdForUpdate(low);
            order.verify(users).findByIdForUpdate(high);
        }
    }
}
