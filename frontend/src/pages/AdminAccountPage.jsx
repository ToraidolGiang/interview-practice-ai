import { useCallback, useEffect, useState } from 'react'
import { getAccount, updateProfile } from '../api/account'
import { useAuth } from '../auth/AuthContext'
import Breadcrumb from '../components/Breadcrumb'
import ChangePasswordCard from '../components/ChangePasswordCard'
import Icon from '../components/Icon'
import Toast, { makeToast } from '../components/Toast'
import { apiErrorMessage } from '../constants/scoring'
import { formatActivity } from '../utils/format'
import styles from './AdminAccountPage.module.css'

const NAME_MAX = 100

/** Tài khoản quản trị (Figma "Admin - Tài khoản quản trị"): hồ sơ, đổi mật khẩu. Email là định danh nên không sửa. */
export default function AdminAccountPage() {
  const { updateUser } = useAuth()
  const [account, setAccount] = useState(null)
  const [loadError, setLoadError] = useState(null)
  const [retry, setRetry] = useState(0)
  const [name, setName] = useState('')
  const [nameError, setNameError] = useState(null)
  const [saveError, setSaveError] = useState(null)
  const [saving, setSaving] = useState(false)
  const [toast, setToast] = useState(null)
  // Ổn định: Toast hẹn giờ lại mỗi khi onDone đổi, hàm mới mỗi lần gõ phím làm thông báo không bao giờ tự ẩn
  const hideToast = useCallback(() => setToast(null), [])

  useEffect(() => {
    let cancelled = false
    getAccount()
      .then((a) => {
        if (cancelled) return
        setAccount(a)
        setName(a.fullName)
        setLoadError(null)
      })
      .catch((err) => !cancelled && setLoadError(err))
    return () => {
      cancelled = true
    }
  }, [retry])

  async function saveProfile(e) {
    e.preventDefault()
    if (saving) return
    const trimmed = name.trim()
    if (!trimmed) {
      setNameError('Họ và tên không được để trống')
      return
    }
    setSaving(true)
    setSaveError(null)
    try {
      const next = await updateProfile(trimmed)
      setAccount(next)
      setName(next.fullName)
      updateUser({ fullName: next.fullName })
      setToast(makeToast('Đã lưu hồ sơ', 'Tên mới hiển thị ở đầu trang và trong Nhật ký thao tác.'))
    } catch (err) {
      const field = err.fieldErrors?.find((f) => f.field === 'fullName')
      if (field) setNameError(field.message)
      else setSaveError(apiErrorMessage(err, 'Không lưu được hồ sơ. Vui lòng thử lại.'))
    } finally {
      setSaving(false)
    }
  }

  const dirty = account && name.trim() !== account.fullName

  return (
    <div className="container page">
      <Breadcrumb items={[{ label: 'Tổng quan', to: '/admin' }]} current="Tài khoản quản trị" />
      <h1 className={`page-title ${styles.title}`}>Tài khoản quản trị</h1>
      <p className="page-sub">Thông tin đăng nhập và bảo mật của tài khoản quản trị viên.</p>

      {loadError && (
        <div role="alert" className={`alert ${styles.errorRow}`}>
          <span>Không tải được tài khoản: {apiErrorMessage(loadError)}</span>
          <button type="button" className="btn btn-outline" onClick={() => setRetry((r) => r + 1)}>
            Thử lại
          </button>
        </div>
      )}

      <div className={styles.grid}>
        <div className={styles.column}>
          <section className="card" aria-labelledby="lang-title">
            <h2 id="lang-title" className={styles.cardTitle}>
              Ngôn ngữ giao diện
            </h2>
            <p className={styles.row}>
              <span>Tiếng Việt</span>
              <span className="pill pill-gray">Mặc định</span>
            </p>
            <p className={styles.hint}>Giao diện quản trị hiện chỉ có tiếng Việt.</p>
          </section>

          <form className="card" onSubmit={saveProfile} noValidate aria-labelledby="profile-title">
            <h2 id="profile-title" className={styles.cardTitle}>
              Hồ sơ
            </h2>
            {!account && !loadError && <p className={styles.hint}>Đang tải...</p>}
            {account && (
              <div className={styles.fields}>
                <label className="field">
                  <span className="label">Họ và tên *</span>
                  <input
                    className={`input ${nameError ? 'input-error' : ''}`}
                    value={name}
                    maxLength={NAME_MAX}
                    aria-invalid={nameError ? true : undefined}
                    onChange={(e) => {
                      setName(e.target.value)
                      setNameError(null)
                      setSaveError(null)
                    }}
                  />
                  {nameError && <span className="field-error">{nameError}</span>}
                </label>
                <label className="field">
                  <span className="label">Email</span>
                  <span className={styles.locked}>
                    <input className="input" value={account.email} readOnly />
                    <Icon name="lock" size={14} />
                  </span>
                  <span className="hint">Email là định danh đăng nhập, không đổi được ở đây.</span>
                </label>
                <p className={styles.row}>
                  <span className={styles.hint}>Đăng nhập gần nhất</span>
                  <span>{account.lastLoginAt ? formatActivity(account.lastLoginAt) : 'Chưa ghi nhận'}</span>
                </p>
                {saveError && (
                  <p role="alert" className="alert">
                    {saveError}
                  </p>
                )}
                <div className={styles.actions}>
                  <button type="submit" className="btn btn-primary" disabled={saving || !dirty}>
                    {saving ? 'Đang lưu...' : 'Lưu thay đổi'}
                  </button>
                </div>
              </div>
            )}
          </form>
        </div>

        <div className={styles.column}>
          <ChangePasswordCard />
          <p className={styles.note}>
            <Icon name="info" size={14} />
            Tài khoản quản trị do nhóm vận hành cấp. Quên mật khẩu thì dùng “Quên mật khẩu” ở trang đăng nhập hoặc liên
            hệ nhóm vận hành.
          </p>
        </div>
      </div>

      <Toast toast={toast} onDone={hideToast} />
    </div>
  )
}
