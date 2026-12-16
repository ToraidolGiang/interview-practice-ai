-- Trang Vận hành của khu quản trị

-- Thông báo hiện cho ứng viên trong app (băng trên đầu trang) khi đang bật và trong khoảng thời gian
CREATE TABLE announcements (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    message varchar(500) NOT NULL,
    level varchar(10) NOT NULL DEFAULT 'INFO',
    active boolean NOT NULL DEFAULT true,
    starts_at timestamptz,
    ends_at timestamptz,
    created_by uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz,
    CONSTRAINT ck_announcements_level CHECK (level IN ('INFO', 'WARNING')),
    CONSTRAINT ck_announcements_range CHECK (starts_at IS NULL OR ends_at IS NULL OR starts_at < ends_at),
    CONSTRAINT fk_announcements_created_by FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE RESTRICT
);

-- Cấu hình vận hành sửa được trên giao diện; không có dòng thì dùng giá trị trong application.yml
CREATE TABLE app_settings (
    key varchar(100) PRIMARY KEY,
    value varchar(200) NOT NULL,
    updated_by uuid,
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT fk_app_settings_updated_by FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE SET NULL
);

-- Lịch sử đăng nhập của tài khoản quản trị (thành công và thất bại); giữ 90 ngày, dòng cũ hơn bị xoá khi ghi dòng mới
CREATE TABLE login_events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL,
    at timestamptz NOT NULL DEFAULT now(),
    outcome varchar(20) NOT NULL,
    ip varchar(45),
    user_agent varchar(255),
    CONSTRAINT ck_login_events_outcome CHECK (outcome IN ('SUCCESS', 'BAD_PASSWORD', 'TEMP_LOCKED', 'DISABLED')),
    CONSTRAINT fk_login_events_user_id FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX idx_login_events_at ON login_events (at DESC);

INSERT INTO permissions (code, description) VALUES
    ('operations.manage', 'Quản lý thông báo cho ứng viên và giới hạn chấm điểm');

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r JOIN permissions p ON p.code = 'operations.manage'
WHERE r.code = 'ADMIN';
