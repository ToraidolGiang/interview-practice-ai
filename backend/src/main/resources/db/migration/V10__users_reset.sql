-- Quản trị viên gửi email đặt lại mật khẩu cho người dùng (trang Người dùng)
INSERT INTO permissions (code, description) VALUES
    ('users.reset', 'Gửi email đặt lại mật khẩu cho người dùng');

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r JOIN permissions p ON p.code = 'users.reset'
WHERE r.code = 'ADMIN';
