import { request } from './client'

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
