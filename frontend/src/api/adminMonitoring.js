import { request } from './client'

// { quality, providers, dailyCost, queue }; from, to (yyyy-MM-dd) bắt buộc, tối đa 366 ngày
export function getMonitoringReport({ from, to }) {
  const query = new URLSearchParams({ from, to }).toString()
  return request(`/admin/monitoring?${query}`)
}

// Đưa tối đa limit (1-20) phiên lỗi có thể chấm lại vào hàng đợi; trả { queued, stoppedQueueFull, remaining }
export function retryFailedSessions(limit) {
  return request('/admin/monitoring/retry-failed', { method: 'POST', body: { limit } })
}
