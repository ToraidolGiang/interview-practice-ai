package com.example.interviewpractice.security;

import java.util.LinkedHashSet;
import java.util.Set;
import java.util.UUID;

import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.stereotype.Component;

import com.example.interviewpractice.repository.UserRepository;

/**
 * Nạp quyền của người dùng từ CSDL (user_roles, role_permissions): mỗi role thành ROLE_&lt;code&gt;, mỗi
 * permission thành một authority cùng mã. Gọi ở mỗi request nên một thay đổi quyền có hiệu lực ngay.
 */
@Component
public class AuthorityLoader {

    private static final String ROLE_PREFIX = "ROLE_";

    private final UserRepository users;

    public AuthorityLoader(UserRepository users) {
        this.users = users;
    }

    public Set<GrantedAuthority> load(UUID userId) {
        Set<GrantedAuthority> authorities = new LinkedHashSet<>();
        for (Object[] row : users.findRoleAndPermissionCodes(userId)) {
            authorities.add(new SimpleGrantedAuthority(ROLE_PREFIX + row[0]));
            if (row[1] != null) {
                authorities.add(new SimpleGrantedAuthority((String) row[1]));
            }
        }
        return authorities;
    }
}
