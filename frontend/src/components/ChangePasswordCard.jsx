import { useState } from 'react'
import { changePassword } from '../api/account'
import { PASSWORD_MIN_LENGTH } from '../auth/validation'
import { apiErrorMessage } from '../constants/scoring'
import styles from './ChangePasswordCard.module.css'

// Tên trường của API -> tên trường của form
const FIELD = { currentPassword: 'current', newPassword: 'next', confirmPassword: 'confirm' }

/**
 * Thẻ "Đổi mật khẩu" (PUT /account/password) dùng chung cho Cài đặt ứng viên và Tài khoản quản trị.
 * Lỗi 400 hiện dưới đúng ô; 429 (nhập sai quá nhiều lần) hiện thông báo chung, không xoá nội dung đã nhập.
 */
export default function ChangePasswordCard() {
  const [form, setForm] = useState({ current: '', next: '', confirm: '' })
  const [errors, setErrors] = useState({})
  const [status, setStatus] = useState(null) // { tone: 'success' | 'error', text }
  const [busy, setBusy] = useState(false)

  const update = (field) => (e) => {
    setForm((f) => ({ ...f, [field]: e.target.value }))
    setErrors((errs) => ({ ...errs, [field]: undefined }))
    setStatus(null)
  }

  async function submit(e) {
    e.preventDefault()
    if (busy) return
    const next = {}
    if (!form.current) next.current = 'Vui lòng nhập mật khẩu hiện tại'
    if (form.next.length < PASSWORD_MIN_LENGTH) next.next = `Mật khẩu tối thiểu ${PASSWORD_MIN_LENGTH} ký tự`
    if (form.confirm !== form.next) next.confirm = 'Mật khẩu xác nhận không khớp'
    setErrors(next)
    if (Object.keys(next).length) return
    setBusy(true)
    setStatus(null)
    try {
      await changePassword({ currentPassword: form.current, newPassword: form.next, confirmPassword: form.confirm })
      setForm({ current: '', next: '', confirm: '' })
      setStatus({ tone: 'success', text: 'Đã đổi mật khẩu. Lần đăng nhập sau hãy dùng mật khẩu mới.' })
    } catch (err) {
      const fieldErrors = Object.fromEntries(
        (err.fieldErrors ?? []).filter((f) => FIELD[f.field]).map((f) => [FIELD[f.field], f.message]),
      )
      if (Object.keys(fieldErrors).length) setErrors(fieldErrors)
      else setStatus({ tone: 'error', text: apiErrorMessage(err, 'Không đổi được mật khẩu. Vui lòng thử lại.') })
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="card" onSubmit={submit} noValidate>
      <h2 className={styles.title}>Đổi mật khẩu</h2>
      <div className={styles.fields}>
        <PasswordField
          label="Mật khẩu hiện tại *"
          autoComplete="current-password"
          value={form.current}
          error={errors.current}
          onChange={update('current')}
        />
        <PasswordField
          label="Mật khẩu mới *"
          autoComplete="new-password"
          value={form.next}
          error={errors.next}
          hint={`Tối thiểu ${PASSWORD_MIN_LENGTH} ký tự, nên có chữ hoa, chữ thường và chữ số.`}
          onChange={update('next')}
        />
        <PasswordField
          label="Xác nhận mật khẩu mới *"
          autoComplete="new-password"
          value={form.confirm}
          error={errors.confirm}
          onChange={update('confirm')}
        />
      </div>
      {status && (
        <p role={status.tone === 'error' ? 'alert' : 'status'} className={`alert ${status.tone === 'success' ? 'alert-success' : ''} ${styles.status}`}>
          {status.text}
        </p>
      )}
      <div className={styles.actions}>
        <button type="submit" className="btn btn-primary" disabled={busy}>
          {busy ? 'Đang cập nhật...' : 'Cập nhật mật khẩu'}
        </button>
      </div>
    </form>
  )
}

function PasswordField({ label, error, hint, ...input }) {
  return (
    <label className="field">
      <span className="label">{label}</span>
      <input className={`input ${error ? 'input-error' : ''}`} type="password" aria-invalid={error ? true : undefined} {...input} />
      {error ? <span className="field-error">{error}</span> : hint && <span className="hint">{hint}</span>}
    </label>
  )
}
