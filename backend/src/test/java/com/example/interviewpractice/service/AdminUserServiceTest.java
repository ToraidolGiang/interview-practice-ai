package com.example.interviewpractice.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.time.Instant;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;

import com.example.interviewpractice.dto.UserDto;
import com.example.interviewpractice.entity.Role;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.exception.ApiException;
import com.example.interviewpractice.repository.UserRepository;
import com.example.interviewpractice.security.AuthUser;

class AdminUserServiceTest {

    private final UserRepository users = mock(UserRepository.class);
    private final AuditService audit = mock(AuditService.class);
    private final AuthUser admin = new AuthUser(UUID.randomUUID(), "admin@example.com", User.Role.ADMIN);
    private AdminUserService service;

    @BeforeEach
    void setUp() {
        service = new AdminUserService(users, audit, mock(NamedParameterJdbcTemplate.class),
                mock(PasswordResetService.class), new org.springframework.transaction.support.TransactionTemplate(
                        mock(org.springframework.transaction.PlatformTransactionManager.class)), "Asia/Ho_Chi_Minh");
    }

    private User candidate(User.Status status) {
        User u = new User();
        u.setId(UUID.randomUUID());
        u.setStatus(status);
        u.setRoles(Set.of(roleOf(Role.CANDIDATE)));
        when(users.findByIdForUpdate(u.getId())).thenReturn(Optional.of(u));
        return u;
    }

    private static Role roleOf(String code) {
        Role r = mock(Role.class);
        when(r.getCode()).thenReturn(code);
        return r;
    }

    private static ApiException thrown(Runnable action) {
        return assertThrows(ApiException.class, action::run);
    }

    @Test
    void changeStatus_lockActiveUser_savesLockedAndWritesLockAudit() {
        User target = candidate(User.Status.ACTIVE);

        UserDto result = service.changeStatus(target.getId(), User.Status.LOCKED, admin);

        assertEquals(User.Status.LOCKED, result.status());
        verify(users).saveAndFlush(target);
        verify(audit).record(admin.id(), "LOCK", "USER", target.getId(), target.getEmail(), "Hoạt động → Đã khoá");
    }

    @Test
    void changeStatus_unlockLockedUser_clearsTemporaryLockAndWritesUnlockAudit() {
        User target = candidate(User.Status.LOCKED);
        target.setLockedUntil(Instant.now().plusSeconds(600));
        target.setFailedLoginCount(5);

        service.changeStatus(target.getId(), User.Status.ACTIVE, admin);

        assertEquals(User.Status.ACTIVE, target.getStatus());
        assertNull(target.getLockedUntil());
        assertEquals(0, target.getFailedLoginCount());
        verify(audit).record(admin.id(), "UNLOCK", "USER", target.getId(), target.getEmail(), "Đã khoá → Hoạt động");
    }

    @Test
    void changeStatus_sameStatus_returnsWithoutAudit() {
        User target = candidate(User.Status.LOCKED);

        UserDto result = service.changeStatus(target.getId(), User.Status.LOCKED, admin);

        assertEquals(User.Status.LOCKED, result.status());
        verify(audit, never()).record(any(), any(), any(), any(), any(), any());
    }

    @Test
    void changeStatus_lockSelf_throwsCannotLockSelfWithoutAudit() {
        User self = candidate(User.Status.ACTIVE);
        AuthUser actor = new AuthUser(self.getId(), "a@example.com", User.Role.ADMIN);

        ApiException e = thrown(() -> service.changeStatus(self.getId(), User.Status.LOCKED, actor));

        assertEquals("CANNOT_LOCK_SELF", e.getCode());
        assertEquals(HttpStatus.CONFLICT, e.getStatus());
        verify(users, never()).saveAndFlush(any());
        verify(audit, never()).record(any(), any(), any(), any(), any(), any());
    }

    @Test
    void changeStatus_lockOtherAdmin_throwsCannotLockAdminWithoutAudit() {
        User other = candidate(User.Status.ACTIVE);
        other.setRoles(Set.of(roleOf(Role.ADMIN)));

        ApiException e = thrown(() -> service.changeStatus(other.getId(), User.Status.LOCKED, admin));

        assertEquals("CANNOT_LOCK_ADMIN", e.getCode());
        verify(users, never()).saveAndFlush(any());
        verify(audit, never()).record(any(), any(), any(), any(), any(), any());
    }

    @Test
    void changeStatus_unlockOtherAdmin_isAllowed() {
        User other = candidate(User.Status.LOCKED);
        other.setRoles(Set.of(roleOf(Role.ADMIN)));

        service.changeStatus(other.getId(), User.Status.ACTIVE, admin);

        verify(audit).record(admin.id(), "UNLOCK", "USER", other.getId(), other.getEmail(), "Đã khoá → Hoạt động");
    }

    @Test
    void changeStatus_unknownUser_throwsNotFoundWithoutAudit() {
        UUID id = UUID.randomUUID();
        when(users.findByIdForUpdate(id)).thenReturn(Optional.empty());

        ApiException e = thrown(() -> service.changeStatus(id, User.Status.LOCKED, admin));

        assertEquals(HttpStatus.NOT_FOUND, e.getStatus());
        verify(audit, never()).record(any(), any(), any(), any(), any(), any());
    }

    @Test
    void changeStatus_systemAccount_throwsNotFoundWithoutTouchingRepository() {
        ApiException e = thrown(() -> service.changeStatus(SystemAccount.ID, User.Status.ACTIVE, admin));

        assertEquals(HttpStatus.NOT_FOUND, e.getStatus());
        verify(users, never()).findByIdForUpdate(any());
        verify(audit, never()).record(any(), any(), any(), any(), any(), any());
    }

    @Test
    void changeStatus_locksActorAndTargetInAscendingIdOrder() {
        UUID low = new UUID(1, 1);
        UUID high = new UUID(1, 2);
        for (UUID[] pair : new UUID[][] {{low, high}, {high, low}}) {
            AuthUser actor = new AuthUser(pair[0], "a@example.com", User.Role.ADMIN);
            org.mockito.Mockito.clearInvocations(users);
            User target = candidate(User.Status.ACTIVE);
            when(users.findByIdForUpdate(pair[1])).thenReturn(Optional.of(target));

            service.changeStatus(pair[1], User.Status.LOCKED, actor);

            org.mockito.InOrder order = org.mockito.Mockito.inOrder(users);
            order.verify(users).findByIdForUpdate(low);
            order.verify(users).findByIdForUpdate(high);
        }
    }
}
