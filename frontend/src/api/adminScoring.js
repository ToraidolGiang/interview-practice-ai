import { request } from './client'

// Cấu hình chấm điểm đang chạy (chỉ xem): versions, weights, wpmBands, fillerBands, fillerTerms, notFillers, rules, models
export function getScoringConfig() {
  return request('/admin/scoring-config')
}
