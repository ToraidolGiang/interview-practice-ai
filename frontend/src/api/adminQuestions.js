import { downloadBlob, request } from './client'

function toQuery(params) {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') search.set(key, value)
  }
  const query = search.toString()
  return query ? `?${query}` : ''
}

// params: { status (ACTIVE|HIDDEN), keyword, industry, position, level, questionType, page, size }.
// Mỗi câu có practiceCount (số phiên đã dùng) và updatedAt (null nếu chưa sửa)
export function listAdminQuestions(params) {
  return request(`/admin/questions${toQuery(params)}`)
}

// { total, active, hidden }: không phụ thuộc bộ lọc
export function getAdminQuestionStats() {
  return request('/admin/questions/stats')
}

// body: { content, industry, position, level, questionType, answerHint?, referenceAnswer?, status? }
export function createAdminQuestion(body) {
  return request('/admin/questions', { method: 'POST', body })
}

// status (tuỳ chọn) đổi trạng thái luôn; hiện lại câu đã ẩn cần quyền questions.restore
export function updateAdminQuestion(id, body) {
  return request(`/admin/questions/${encodeURIComponent(id)}`, { method: 'PUT', body })
}

// 204; backend tự quyết xoá mềm (đã có người luyện) hay xoá cứng
export function deleteAdminQuestion(id) {
  return request(`/admin/questions/${encodeURIComponent(id)}`, { method: 'DELETE' })
}

// 200 trả câu hỏi đã bật lại (HIDDEN -> ACTIVE); backend ghi audit
export function restoreAdminQuestion(id) {
  return request(`/admin/questions/${encodeURIComponent(id)}/restore`, { method: 'POST' })
}

// { mostPracticed, lowestScore, mostFailed: AdminQuestion[], minScoredForLowest }
// industry/position (tuỳ chọn) giới hạn ba danh sách theo bộ lọc đang chọn ở bảng
export function getQuestionInsights(limit = 5, { industry, position } = {}) {
  return request(`/admin/questions/insights${toQuery({ limit, industry, position })}`)
}

// dryRun=true chỉ kiểm tra; false thì lưu các dòng hợp lệ. 400 INVALID_IMPORT_FILE có message tiếng Việt dành cho người dùng
export function importQuestionsCsv(file, dryRun) {
  const body = new FormData()
  body.append('file', file)
  return request(`/admin/questions/import?dryRun=${dryRun ? 'true' : 'false'}`, { method: 'POST', body })
}

// action: HIDE | RESTORE | DELETE; ids tối đa 200. Trả { hidden, deleted, restored, unchanged, notFound }
export function bulkQuestions(action, ids) {
  return request('/admin/questions/bulk', { method: 'POST', body: { action, ids } })
}

// CSV ngân hàng theo bộ lọc (cùng định dạng file nhập)
export function exportQuestionsCsv(params) {
  const clean = Object.fromEntries(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== ''))
  return downloadBlob('/admin/questions/export', { params: clean, filename: 'ngan-hang-cau-hoi.csv' })
}
