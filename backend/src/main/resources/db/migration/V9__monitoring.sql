-- Trang Giám sát của khu quản trị: xem chất lượng chấm, hiệu năng AI, hàng đợi; chấm lại hàng loạt phiên lỗi
INSERT INTO permissions (code, description) VALUES
    ('monitoring.read', 'Xem giám sát chấm điểm và hệ thống'),
    ('scoring.retry', 'Chấm lại hàng loạt các phiên chấm lỗi');

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r JOIN permissions p ON p.code IN ('monitoring.read', 'scoring.retry')
WHERE r.code = 'ADMIN';

-- Đếm và tìm phiên FAILED theo thời điểm (thẻ phiên lỗi, chấm lại hàng loạt)
CREATE INDEX idx_sessions_failed ON practice_sessions (started_at DESC) WHERE status = 'FAILED';
