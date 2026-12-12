package com.example.interviewpractice.controller;

import static org.assertj.core.api.Assertions.assertThat;
import static org.junit.jupiter.api.Assumptions.assumeTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;

import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.security.JwtService;

/**
 * Issue #91: các admin hạ vai trò nhau đồng thời (hai chiều và chu trình 3 admin) không được deadlock (500)
 * và hệ thống luôn còn ít nhất một admin ACTIVE; không còn admin nào khác thì từ chối 409 LAST_ADMIN.
 */
class AdminConcurrencyIntegrationTest extends AbstractSessionApiTest {

    private static final int ROUNDS = 20;

    @Autowired
    private JwtService jwt;

    private final List<User> created = new ArrayList<>();

    @AfterEach
    void removeAdmins() {
        for (User u : created) {
            jdbc.update("delete from audit_logs where admin_id = ?", u.getId());
        }
        for (User u : created) {
            jdbc.update("delete from users where id = ?", u.getId());
        }
        jdbc.update("delete from roles where code like 'TEST_%'");
    }

    private User newAdmin() {
        User u = newUser();
        u.setRole(User.Role.ADMIN);
        u = users.save(u);
        grantRole(u, "ADMIN");
        created.add(u);
        return u;
    }

    private void resetToAdmin(List<User> admins) {
        for (User u : admins) {
            jdbc.update("delete from user_roles where user_id = ?", u.getId());
            grantRole(u, "ADMIN");
            jdbc.update("update users set role = 'ADMIN' where id = ?", u.getId());
        }
    }

    private int demote(User actor, User target) throws Exception {
        return mvc.perform(put("/admin/users/" + target.getId() + "/roles").contentType(MediaType.APPLICATION_JSON)
                .content("{\"roleCodes\":[\"CANDIDATE\"]}")
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + jwt.generate(actor)))
                .andReturn().getResponse().getStatus();
    }

    private long activeAdminsAmong(List<User> admins) {
        return admins.stream().filter(u -> Boolean.TRUE.equals(jdbc.queryForObject(
                "select exists (select 1 from user_roles ur join roles r on r.id = ur.role_id "
                        + "where ur.user_id = u.id and r.code = 'ADMIN') and u.status = 'ACTIVE' from users u where u.id = ?",
                Boolean.class, u.getId()))).count();
    }

    /** Mỗi vòng: các cặp (actor, target) chạy cùng lúc, bắt đầu cùng một lúc nhờ latch. */
    private void runRounds(List<User> admins, int[][] pairs) throws Exception {
        ExecutorService pool = Executors.newFixedThreadPool(pairs.length);
        try {
            for (int round = 0; round < ROUNDS; round++) {
                resetToAdmin(admins);
                CountDownLatch ready = new CountDownLatch(pairs.length);
                CountDownLatch go = new CountDownLatch(1);
                List<Future<Integer>> results = new ArrayList<>();
                for (int[] pair : pairs) {
                    Callable<Integer> call = () -> {
                        ready.countDown();
                        go.await(10, TimeUnit.SECONDS);
                        return demote(admins.get(pair[0]), admins.get(pair[1]));
                    };
                    results.add(pool.submit(call));
                }
                assertThat(ready.await(10, TimeUnit.SECONDS)).isTrue();
                go.countDown();
                for (Future<Integer> f : results) {
                    int status = f.get(30, TimeUnit.SECONDS);
                    assertThat(status).as("vòng %d", round).isIn(200, 403, 409);
                }
                assertThat(activeAdminsAmong(admins)).as("vòng %d: số admin ACTIVE", round).isGreaterThanOrEqualTo(1);
            }
        } finally {
            pool.shutdownNow();
        }
    }

    @Test
    void twoAdminsDemotingEachOtherConcurrently_neverFailsWith500AndKeepsAnAdmin() throws Exception {
        runRounds(List.of(newAdmin(), newAdmin()), new int[][] {{0, 1}, {1, 0}});
    }

    @Test
    void threeAdminsDemotingInACycleConcurrently_neverFailsWith500AndKeepsAnAdmin() throws Exception {
        runRounds(List.of(newAdmin(), newAdmin(), newAdmin()), new int[][] {{0, 1}, {1, 2}, {2, 0}});
    }

    @Test
    void revokingAdminOfTheOnlyActiveAdmin_isRejectedWithLastAdmin() throws Exception {
        User onlyAdmin = newAdmin();
        assumeTrue(activeAdminsAmong(List.of(onlyAdmin)) == 1
                && jdbc.queryForObject("select count(*) from users u join user_roles ur on ur.user_id = u.id "
                        + "join roles r on r.id = ur.role_id where r.code = 'ADMIN' and u.status = 'ACTIVE'",
                        Long.class) == 1, "DB còn admin khác, không dựng được tình huống admin cuối cùng");
        String code = "TEST_" + UUID.randomUUID().toString().substring(0, 8);
        jdbc.update("insert into roles (code, name) values (?, ?)", code, "Role kiểm thử");
        jdbc.update("insert into role_permissions (role_id, permission_id) select r.id, p.id from roles r, "
                + "permissions p where r.code = ? and p.code = 'roles.manage'", code);
        User manager = newUser();
        created.add(manager);
        grantRole(manager, code);

        int status = demote(manager, onlyAdmin);

        assertThat(status).isEqualTo(409);
        assertThat(activeAdminsAmong(List.of(onlyAdmin))).isEqualTo(1);
    }
}
