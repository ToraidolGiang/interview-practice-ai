import { downloadBlob, request } from './client'

function toQuery(params) {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') search.set(key, value)
  }
  const query = search.toString()
  return query ? `?${query}` : ''
}

// params: { q (họ tên hoặc email), status (ACTIVE|LOCKED), page, size }. Backend không trả tài khoản "Hệ thống"
export function listAdminUsers(params) {
  return request(`/admin/users${toQuery(params)}`)
}

// status: ACTIVE | LOCKED. Trả User sau khi đổi; 409 CANNOT_LOCK_SELF / CANNOT_LOCK_ADMIN / CONCURRENT_UPDATE
export function updateUserStatus(userId, status) {
  return request(`/admin/users/${encodeURIComponent(userId)}/status`, { method: 'PATCH', body: { status } })
}

// Chi tiết hoạt động (UC9): số liệu + tối đa 10 phiên gần nhất, không có feedback/audioUrl. 404 nếu là tài khoản "Hệ thống"
export function getUserActivity(userId) {
  return request(`/admin/analytics/users/${encodeURIComponent(userId)}`)
}

// [{ code, name, permissions: [{ code, description }] }]
export function listRoles() {
  return request('/admin/roles')
}

// Thay toàn bộ tập role; 409 CANNOT_REVOKE_OWN_ADMIN / LAST_ADMIN / CONCURRENT_UPDATE
export function setUserRoles(userId, roleCodes) {
  return request(`/admin/users/${encodeURIComponent(userId)}/roles`, { method: 'PUT', body: { roleCodes } })
}

// CSV danh sách người dùng theo cùng bộ lọc và thứ tự với listAdminUsers
export function exportUsersCsv(params) {
  const clean = Object.fromEntries(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== ''))
  return downloadBlob('/admin/users/export', { params: clean, filename: 'nguoi-dung.csv' })
}

// status: LOCKED | ACTIVE; ids tối đa 200. Trả { changed, unchanged, notFound, skipped: [{ email, reason }] }
export function bulkUserStatus(status, ids) {
  return request('/admin/users/bulk-status', { method: 'POST', body: { status, ids } })
}

// { result: 'SENT' | 'RECENTLY_SENT' }; 409 USER_LOCKED nếu tài khoản đang bị khoá
export function sendUserPasswordReset(userId) {
  return request(`/admin/users/${encodeURIComponent(userId)}/password-reset`, { method: 'POST' })
}
