import { useCallback, useState } from 'react'
import Breadcrumb from '../components/Breadcrumb'
import Toast, { makeToast } from '../components/Toast'
import AdminUserActivity from './AdminUserActivity'

/** Trang Người dùng: danh sách đầy đủ có lọc, sắp xếp, khoá/mở khoá hàng loạt, xuất CSV và chi tiết từng người. */
export default function AdminUsersPage() {
  const [toast, setToast] = useState(null)
  const hideToast = useCallback(() => setToast(null), [])
  const showToast = useCallback((title, text) => setToast(makeToast(title, text)), [])

  return (
    <div className="container page">
      <Breadcrumb items={[{ label: 'Tổng quan', to: '/admin' }]} current="Người dùng" />
      <h1 className="page-title" style={{ marginTop: 26 }}>
        Người dùng
      </h1>
      <p className="page-sub" style={{ marginBottom: 20 }}>
        Tìm, lọc và quản lý tài khoản: khoá hoặc mở khoá, đổi vai trò, gửi email đặt lại mật khẩu.
      </p>
      <AdminUserActivity variant="page" onToast={showToast} />
      <Toast toast={toast} onDone={hideToast} />
    </div>
  )
}
