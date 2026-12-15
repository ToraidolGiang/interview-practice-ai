import { Navigate, Outlet, useLocation } from 'react-router'
import ForbiddenPage from '../pages/ForbiddenPage'
import { useAuth } from './AuthContext'

export function RequireAuth() {
  const { isAuthenticated } = useAuth()
  const location = useLocation()
  if (!isAuthenticated) return <Navigate to="/login" replace state={{ from: location }} />
  return <Outlet />
}

// Bọc trong RequireAuth: không phải ADMIN thì hiện trang 403 (Figma "Admin - 403"), không có header quản trị
export function RequireAdmin() {
  const { isAdmin } = useAuth()
  if (!isAdmin) return <ForbiddenPage />
  return <Outlet />
}

// Trang đăng nhập/đăng ký: đã đăng nhập thì chuyển vào app
export function GuestOnly() {
  const { isAuthenticated } = useAuth()
  if (isAuthenticated) return <Navigate to="/dashboard" replace />
  return <Outlet />
}
