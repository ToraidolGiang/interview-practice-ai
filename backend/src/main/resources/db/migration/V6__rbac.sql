-- RBAC: User - Role - Permission nhiều-nhiều. Nguồn sự thật về quyền là user_roles/role_permissions;
-- cột users.role (V1) được giữ để tương thích, không còn dùng để phân quyền.
CREATE TABLE roles (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    code varchar(50) NOT NULL,
    name varchar(100) NOT NULL,
    CONSTRAINT uq_roles_code UNIQUE (code)
);

CREATE TABLE permissions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    code varchar(100) NOT NULL,
    description varchar(255) NOT NULL,
    CONSTRAINT uq_permissions_code UNIQUE (code)
);

CREATE TABLE user_roles (
    user_id uuid NOT NULL,
    role_id uuid NOT NULL,
    PRIMARY KEY (user_id, role_id),
    CONSTRAINT fk_user_roles_user_id FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_user_roles_role_id FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE
);
CREATE INDEX ix_user_roles_role_id ON user_roles (role_id);

CREATE TABLE role_permissions (
    role_id uuid NOT NULL,
    permission_id uuid NOT NULL,
    PRIMARY KEY (role_id, permission_id),
    CONSTRAINT fk_role_permissions_role_id FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
    CONSTRAINT fk_role_permissions_permission_id FOREIGN KEY (permission_id) REFERENCES permissions(id) ON DELETE CASCADE
);
CREATE INDEX ix_role_permissions_permission_id ON role_permissions (permission_id);

INSERT INTO roles (code, name) VALUES
    ('CANDIDATE', 'Thí sinh'),
    ('ADMIN', 'Quản trị viên');

INSERT INTO permissions (code, description) VALUES
    ('questions.read', 'Xem và chọn câu hỏi luyện tập'),
    ('sessions.own', 'Luyện tập, nộp bài và xem lịch sử của chính mình'),
    ('questions.write', 'Tạo, sửa, xóa câu hỏi'),
    ('questions.restore', 'Khôi phục câu hỏi đã ẩn'),
    ('analytics.read', 'Xem thống kê và xuất báo cáo'),
    ('users.read', 'Xem danh sách người dùng'),
    ('users.lock', 'Khóa và mở khóa tài khoản'),
    ('roles.manage', 'Gán và thu hồi role của người dùng');

-- CANDIDATE (mặc định, ít quyền nhất): chỉ quyền của thí sinh
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r JOIN permissions p ON p.code IN ('questions.read', 'sessions.own')
WHERE r.code = 'CANDIDATE';

-- ADMIN: toàn bộ permission
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r CROSS JOIN permissions p WHERE r.code = 'ADMIN';

-- Chuyển dữ liệu cũ: mỗi người dùng đúng một dòng user_roles theo users.role
INSERT INTO user_roles (user_id, role_id)
SELECT u.id, r.id FROM users u JOIN roles r ON r.code = u.role;
