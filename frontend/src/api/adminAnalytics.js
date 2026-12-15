import { downloadBlob, request } from './client'

// from/to (yyyy-MM-dd), industry (đúng giá trị taxonomy) bỏ trống thì không gửi query
function rangeQuery({ from, to, industry } = {}) {
  const params = {}
  if (from) params.from = from
  if (to) params.to = to
  if (industry) params.industry = industry
  return params
}

export function getAnalyticsOverview(range) {
  const query = new URLSearchParams(rangeQuery(range)).toString()
  return request(`/admin/analytics/overview${query ? `?${query}` : ''}`)
}

// Chỉ hỗ trợ CSV (xlsx backend trả 400)
export function exportAnalyticsCsv(range) {
  return downloadBlob('/admin/analytics/export', {
    params: { format: 'csv', ...rangeQuery(range) },
    filename: 'analytics.csv',
  })
}

// { daily: [{date, sessions}], criteria: [{code, average, count}], errors: [{code, count}] }; bắt buộc from và to
export function getAnalyticsBreakdown(range) {
  const query = new URLSearchParams(rangeQuery(range)).toString()
  return request(`/admin/analytics/breakdown${query ? `?${query}` : ''}`)
}
