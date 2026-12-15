import { request } from './client'

// Hồ sơ của chính mình: { id, fullName, email, role, status, createdAt, lastLoginAt }
export function getAccount() {
  return request('/account')
}

export function updateProfile(fullName) {
  return request('/account/profile', { method: 'PUT', body: { fullName } })
}

// 204; 400 fieldErrors currentPassword / newPassword / confirmPassword; 429 ACCOUNT_LOCKED khi nhập sai quá nhiều lần
export function changePassword(body) {
  return request('/account/password', { method: 'PUT', body })
}
