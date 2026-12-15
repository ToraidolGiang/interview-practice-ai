import { request } from './client'

function toQuery(params) {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') search.set(key, value)
  }
  const query = search.toString()
  return query ? `?${query}` : ''
}

// params: { q (nội dung câu hỏi / email), action, adminId, from, to (yyyy-MM-dd), page, size }
export function listAuditLogs(params) {
  return request(`/admin/audit-logs${toQuery(params)}`)
}

// [{ id, fullName }]: quản trị viên đã có thao tác trong nhật ký
export function listAuditAdmins() {
  return request('/admin/audit-logs/admins')
}
