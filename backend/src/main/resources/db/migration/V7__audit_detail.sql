-- Chi tiết thao tác quản trị (vd role được gán/thu hồi, danh sách role trước và sau); NULL với thao tác không cần
ALTER TABLE audit_logs ADD COLUMN detail varchar(500);
