-- Khu quản trị theo Figma InterviewAI-Prototype (trang admin)

-- Lần sửa gần nhất của câu hỏi (sửa nội dung, ẩn, hiện lại); NULL nếu chưa sửa lần nào
ALTER TABLE questions ADD COLUMN updated_at timestamptz;

-- Lần đăng nhập thành công gần nhất (trang Tài khoản quản trị); NULL nếu chưa đăng nhập từ khi có cột này
ALTER TABLE users ADD COLUMN last_login_at timestamptz;

-- Nhãn của đối tượng lúc thao tác (nội dung câu hỏi, email người dùng), để Nhật ký vẫn đọc được
-- khi câu hỏi đã bị xoá vĩnh viễn hoặc đã sửa nội dung
ALTER TABLE audit_logs ADD COLUMN entity_label varchar(255);

UPDATE audit_logs a SET entity_label = left(q.content, 255)
FROM questions q WHERE a.entity_type = 'QUESTION' AND a.entity_id = q.id;

UPDATE audit_logs a SET entity_label = u.email
FROM users u WHERE a.entity_type IN ('USER', 'ROLE_ASSIGNMENT') AND a.entity_id = u.id;

CREATE INDEX idx_audit_admin_created ON audit_logs (admin_id, created_at DESC);

INSERT INTO permissions (code, description) VALUES
    ('audit.read', 'Xem nhật ký thao tác quản trị'),
    ('scoring.read', 'Xem cấu hình chấm điểm');

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r JOIN permissions p ON p.code IN ('audit.read', 'scoring.read')
WHERE r.code = 'ADMIN';
