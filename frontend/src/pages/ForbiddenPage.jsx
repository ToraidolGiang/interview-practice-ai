import { Link } from 'react-router'
import Logo from '../components/Logo'

// 403: đã đăng nhập nhưng không có quyền vào khu quản trị. Backend vẫn là nơi chặn thật (403 ở API)
export default function ForbiddenPage() {
  return (
    <main style={{ minHeight: '100vh', display: 'grid', placeItems: 'center', padding: 24, textAlign: 'center' }}>
      <div>
        <Logo />
        <p className="eyebrow" style={{ marginTop: 32 }}>
          Lỗi 403
        </p>
        <h1 className="page-title" style={{ marginTop: 8 }}>
          Bạn không có quyền truy cập trang này
        </h1>
        <p className="page-sub">Trang quản trị chỉ dành cho tài khoản Quản trị viên.</p>
        <Link to="/dashboard" className="btn btn-primary" style={{ marginTop: 20 }}>
          Về trang ứng viên
        </Link>
      </div>
    </main>
  )
}
