package com.example.interviewpractice.security;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Collectors;

import org.junit.jupiter.api.Test;
import org.springframework.security.core.GrantedAuthority;

import com.example.interviewpractice.repository.UserRepository;

class AuthorityLoaderTest {

    private final UserRepository users = mock(UserRepository.class);
    private final AuthorityLoader loader = new AuthorityLoader(users);
    private final UUID userId = UUID.randomUUID();

    private Set<String> codes() {
        return loader.load(userId).stream().map(GrantedAuthority::getAuthority).collect(Collectors.toSet());
    }

    @Test
    void Load_RoleWithPermissions_ReturnsRoleAndEachPermission() {
        when(users.findRoleAndPermissionCodes(userId)).thenReturn(List.of(
                new Object[] {"CANDIDATE", "questions.read"}, new Object[] {"CANDIDATE", "sessions.own"}));

        Set<String> result = codes();

        assertEquals(Set.of("ROLE_CANDIDATE", "questions.read", "sessions.own"), result);
        verify(users).findRoleAndPermissionCodes(userId);
    }

    @Test
    void Load_RoleWithoutPermissions_ReturnsOnlyRoleAuthority() {
        when(users.findRoleAndPermissionCodes(userId)).thenReturn(List.<Object[]>of(new Object[] {"EMPTY", null}));

        assertEquals(Set.of("ROLE_EMPTY"), codes());
    }

    @Test
    void Load_MultipleRolesWithSharedPermission_MergesWithoutDuplicates() {
        when(users.findRoleAndPermissionCodes(userId)).thenReturn(List.of(
                new Object[] {"CANDIDATE", "questions.read"}, new Object[] {"ADMIN", "questions.read"},
                new Object[] {"ADMIN", "analytics.read"}));

        Set<GrantedAuthority> result = loader.load(userId);

        assertEquals(4, result.size());
    }

    @Test
    void Load_UserWithoutRoles_ReturnsNoAuthority() {
        when(users.findRoleAndPermissionCodes(userId)).thenReturn(List.of());

        assertTrue(loader.load(userId).isEmpty());
    }
}
