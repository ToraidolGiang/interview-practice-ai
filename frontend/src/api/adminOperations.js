import { request } from './client'

// [{ id, message, level, active, startsAt, endsAt, createdByName, createdAt, updatedAt, showingNow }]
export function listAnnouncements() {
  return request('/admin/announcements')
}

// body: { message, level: 'INFO' | 'WARNING', active, startsAt?, endsAt? } (ISO 8601)
export function createAnnouncement(body) {
  return request('/admin/announcements', { method: 'POST', body })
}

export function updateAnnouncement(id, body) {
  return request(`/admin/announcements/${encodeURIComponent(id)}`, { method: 'PUT', body })
}

export function deleteAnnouncement(id) {
  return request(`/admin/announcements/${encodeURIComponent(id)}`, { method: 'DELETE' })
}

// { maxEvaluationsPerDay, maxProcessingPerUser, defaultMax..., updatedAt, updatedByName }
export function getLimits() {
  return request('/admin/limits')
}

// body có thể chỉ một trường; 400 fieldErrors maxEvaluationsPerDay (1-500) / maxProcessingPerUser (1-20)
export function updateLimits(body) {
  return request('/admin/limits', { method: 'PUT', body })
}

// Trang { content: [{ at, fullName, email, outcome, ip, userAgent }], ... }
export function listLoginEvents({ page = 0, size = 10 } = {}) {
  return request(`/admin/login-events?page=${page}&size=${size}`)
}

// Thông báo ứng viên đang thấy (mọi người dùng đã đăng nhập): [{ id, message, level }]
export function getActiveAnnouncements() {
  return request('/announcements/active')
}
