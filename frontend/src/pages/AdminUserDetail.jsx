import { useEffect, useState } from 'react'
import { getUserActivity, listRoles, sendUserPasswordReset, setUserRoles } from '../api/adminUsers'
import ConfirmDialog from '../components/ConfirmDialog'
import Icon from '../components/Icon'
import Modal from '../components/Modal'
import { apiErrorMessage } from '../constants/scoring'
import { questionTypeLabel } from '../constants/taxonomy'
import { formatRecentTime, initials } from '../utils/format'
import styles from './AdminUserDetail.module.css'

const dateFmt = new Intl.DateTimeFormat('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' })
const scoreFmt = new Intl.NumberFormat('vi-VN', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
// Phiên chưa có điểm: hiện trạng thái thay cho số
const SESSION_STATUS = {
  CREATED: 'Chưa nộp',
  UPLOADED: 'Chưa chấm',
  PROCESSING: 'Đang chấm',
  FAILED: 'Chấm lỗi',
}

/**
 * Ngăn "Chi tiết người dùng" (thiết kế pics/admin) mở từ trang Người dùng.
 * reloadKey đổi (vd sau khi khoá/mở khoá) thì tải lại; onAsk(user, next) mở hộp xác nhận ở trang cha;
 * onRolesSaved(message) báo trang cha sau khi đổi vai trò (để hiện thông báo và tải lại danh sách).
 */
export default function AdminUserDetail({ userId, isSelf, reloadKey, onAsk, onClose, onGone, onRolesSaved }) {
  const [state, setState] = useState({ key: null, data: null, error: null })
  const [retry, setRetry] = useState(0)
  const key = `${userId}|${reloadKey}|${retry}`

  useEffect(() => {
    let cancelled = false
    getUserActivity(userId)
      .then((data) => !cancelled && setState({ key, data, error: null }))
      .catch((error) => {
        if (cancelled) return
        if (error.status === 404) onGone()
        else setState({ key, data: null, error })
      })
    return () => {
      cancelled = true
    }
  }, [userId, key, onGone])

  const loading = state.key !== key
  const u = state.data

  return (
    <Modal title="Chi tiết người dùng" placement="right" onClose={onClose}>
      {state.error && !loading && (
        <div role="alert" className={`alert ${styles.error}`}>
          <span>Không tải được chi tiết: {apiErrorMessage(state.error)}</span>
          <button type="button" className="btn btn-outline" onClick={() => setRetry((r) => r + 1)}>
            Thử lại
          </button>
        </div>
      )}

      {!u && loading && (
        <p className={styles.muted} role="status">
          Đang tải...
        </p>
      )}

      {u && (
        <div className={loading ? styles.stale : undefined}>
          <Profile user={u} isSelf={isSelf} />

          <dl className={styles.stats}>
            <div className={styles.stat}>
              <dt>Số bài</dt>
              <dd>{u.totalSessions.toLocaleString('vi-VN')}</dd>
            </div>
            <div className={styles.stat}>
              <dt>Điểm TB</dt>
              <dd>{u.averageScore == null ? '—' : scoreFmt.format(u.averageScore)}</dd>
            </div>
            <div className={styles.stat}>
              <dt>Tham gia</dt>
              <dd>{dateFmt.format(new Date(u.createdAt))}</dd>
            </div>
          </dl>

          <p className={styles.lastActive}>
            Hoạt động gần nhất: {u.lastPracticeAt ? formatRecentTime(u.lastPracticeAt) : 'chưa luyện bài nào'}
          </p>

          <h3 className={styles.sectionTitle}>Phiên luyện gần đây</h3>
          {u.recentSessions.length === 0 ? (
            <p className={`${styles.muted} ${styles.emptySessions}`}>Người dùng chưa có phiên luyện tập nào.</p>
          ) : (
            <ul className={styles.sessions}>
              {u.recentSessions.map((s) => (
                <li key={s.id} className={styles.session}>
                  <div className={styles.sessionText}>
                    <span className={styles.question}>{s.questionContent}</span>
                    <span className={styles.meta}>
                      {s.industry} · {questionTypeLabel(s.questionType)} · {dateFmt.format(new Date(s.startedAt))}
                    </span>
                  </div>
                  {s.status === 'SCORED' && s.totalScore != null ? (
                    <span className={styles.score}>{scoreFmt.format(s.totalScore)}</span>
                  ) : (
                    <span className={`pill ${s.status === 'FAILED' ? 'pill-red' : 'pill-gray'}`}>
                      {SESSION_STATUS[s.status] ?? s.status}
                    </span>
                  )}
                </li>
              ))}
            </ul>
          )}

          <RolesEditor
            key={`${u.userId}|${(u.roleCodes ?? []).join(',')}`}
            user={u}
            isSelf={isSelf}
            onSaved={(message) => {
              setRetry((r) => r + 1)
              onRolesSaved?.(message)
            }}
          />

          <StatusAction user={u} isSelf={isSelf} onAsk={onAsk} />

          <PasswordResetAction user={u} />

          <p className={styles.note}>
            <Icon name="info" size={14} />
            Quản trị viên chỉ xem số liệu luyện tập; nhận xét AI và bản ghi âm của người dùng không hiển thị ở đây.
          </p>
        </div>
      )}
    </Modal>
  )
}

function Profile({ user: u, isSelf }) {
  return (
    <div className={styles.profile}>
      <span className={styles.avatar} aria-hidden="true">
        {initials(u.fullName)}
      </span>
      <div className={styles.identity}>
        <p className={styles.name}>
          {u.fullName}
          {isSelf && <span className={styles.self}> (bạn)</span>}
        </p>
        <p className={styles.email}>{u.email}</p>
        <div className={styles.pills}>
          {u.status === 'LOCKED' ? (
            <span className="pill pill-red pill-dot">Đã khoá</span>
          ) : (
            <span className="pill pill-green pill-dot">Hoạt động</span>
          )}
          <span className={`pill ${u.role === 'ADMIN' ? 'pill-indigo' : 'pill-gray'}`}>
            {u.role === 'ADMIN' ? 'Quản trị viên' : 'Thí sinh'}
          </span>
        </div>
      </div>
    </div>
  )
}

// Cùng quy tắc với bảng: không khoá admin hay chính mình (backend chặn 409); tài khoản đã khoá luôn mở được
function StatusAction({ user: u, isSelf, onAsk }) {
  // onAsk nhận dạng hàng của danh sách (id, fullName, email)
  const row = { id: u.userId, fullName: u.fullName, email: u.email }
  if (u.status === 'LOCKED') {
    return (
      <>
        <button type="button" className={`btn btn-outline ${styles.action}`} onClick={() => onAsk(row, 'ACTIVE')}>
          <Icon name="unlock" size={15} />
          Mở khoá tài khoản
        </button>
        <p className={styles.hint}>Tài khoản đang bị khoá: người dùng thấy “Tài khoản đã bị khoá” khi đăng nhập.</p>
      </>
    )
  }
  if (u.role === 'ADMIN' || isSelf) {
    return <p className={styles.hint}>Không khoá được tài khoản quản trị viên hay của chính bạn.</p>
  }
  return (
    <>
      <button
        type="button"
        className={`btn btn-outline ${styles.action} ${styles.danger}`}
        onClick={() => onAsk(row, 'LOCKED')}
      >
        <Icon name="lock" size={15} />
        Khoá tài khoản
      </button>
      <p className={styles.hint}>
        Tài khoản bị khoá sẽ thấy thông báo “Tài khoản đã bị khoá” khi đăng nhập. Lịch sử luyện tập vẫn được giữ.
      </p>
    </>
  )
}

/**
 * Chọn vai trò RBAC của người dùng (PUT /admin/users/{id}/roles thay toàn bộ tập role). Cấp hoặc thu hồi Quản trị
 * viên phải xác nhận vì đổi quyền vào khu quản trị; tự bỏ quyền Quản trị viên của mình bị khoá ở giao diện, backend
 * cũng chặn (409 CANNOT_REVOKE_OWN_ADMIN, LAST_ADMIN).
 */
function RolesEditor({ user: u, isSelf, onSaved }) {
  const current = u.roleCodes ?? []
  const [roles, setRoles] = useState(null)
  const [loadError, setLoadError] = useState(null)
  const [selected, setSelected] = useState(current)
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    let cancelled = false
    listRoles()
      .then((list) => !cancelled && setRoles(list))
      .catch((err) => !cancelled && setLoadError(err))
    return () => {
      cancelled = true
    }
  }, [])

  const changed = selected.length !== current.length || selected.some((c) => !current.includes(c))
  const adminChange = current.includes('ADMIN') !== selected.includes('ADMIN')
  const granting = selected.includes('ADMIN')

  function toggle(code) {
    setError(null)
    setSelected((s) => (s.includes(code) ? s.filter((c) => c !== code) : [...s, code]))
  }

  async function save() {
    setBusy(true)
    setError(null)
    try {
      await setUserRoles(u.userId, selected)
      setConfirming(false)
      onSaved(`Đã cập nhật vai trò của ${u.email}`)
    } catch (err) {
      setConfirming(false)
      setError(apiErrorMessage(err, 'Không lưu được vai trò. Vui lòng thử lại.'))
      setBusy(false)
    }
  }

  return (
    <section className={styles.roles} aria-labelledby="roles-title">
      <h3 id="roles-title" className={styles.sectionTitle}>
        Vai trò
      </h3>
      {loadError && <p className={styles.muted}>Không tải được danh sách vai trò: {apiErrorMessage(loadError)}</p>}
      {!roles && !loadError && <p className={styles.muted}>Đang tải...</p>}
      {roles && (
        <>
          <div className={styles.roleList}>
            {roles.map((r) => {
              const lockedSelf = isSelf && r.code === 'ADMIN' && current.includes('ADMIN')
              return (
                <label key={r.code} className={styles.roleOption}>
                  <input
                    type="checkbox"
                    checked={selected.includes(r.code)}
                    disabled={busy || lockedSelf}
                    onChange={() => toggle(r.code)}
                  />
                  <span>
                    <strong>{r.name}</strong>
                    <span className={styles.roleDesc}>
                      {r.permissions.length} quyền
                      {lockedSelf ? ' · không tự thu hồi được' : ''}
                    </span>
                  </span>
                </label>
              )
            })}
          </div>
          {selected.length === 0 && (
            <p className={styles.hint}>Cần chọn ít nhất một vai trò (thường là Thí sinh).</p>
          )}
          {error && (
            <p role="alert" className="alert">
              {error}
            </p>
          )}
          <button
            type="button"
            className={`btn btn-outline ${styles.action}`}
            disabled={!changed || busy || selected.length === 0}
            onClick={() => (adminChange ? setConfirming(true) : save())}
          >
            {busy && !confirming ? 'Đang lưu...' : 'Lưu vai trò'}
          </button>
        </>
      )}
      {confirming && (
        <ConfirmDialog
          icon={granting ? 'warn' : 'danger'}
          title={granting ? 'Cấp quyền Quản trị viên?' : 'Thu hồi quyền Quản trị viên?'}
          quote={`${u.fullName} · ${u.email}`}
          message={
            granting
              ? 'Tài khoản này sẽ vào được khu quản trị: sửa ngân hàng câu hỏi, khoá tài khoản, đổi vai trò người khác. Thao tác được ghi vào Nhật ký thao tác.'
              : 'Tài khoản này sẽ không vào được khu quản trị nữa từ lần thao tác kế tiếp. Thao tác được ghi vào Nhật ký thao tác.'
          }
          confirmLabel={granting ? 'Cấp quyền' : 'Thu hồi quyền'}
          confirmTone={granting ? 'primary' : 'danger'}
          busy={busy}
          onConfirm={save}
          onCancel={() => setConfirming(false)}
        />
      )}
    </section>
  )
}

/**
 * Gửi email đặt lại mật khẩu (cùng token, hạn 30 phút và khoảng chờ như khi người dùng tự bấm Quên mật khẩu).
 * Có xác nhận vì gửi email ra ngoài; tài khoản đang khoá thì không gửi (backend trả 409 USER_LOCKED).
 */
function PasswordResetAction({ user: u }) {
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState(null) // { tone, text }
  const locked = u.status === 'LOCKED'

  async function send() {
    setBusy(true)
    setMessage(null)
    try {
      const { result } = await sendUserPasswordReset(u.userId)
      setMessage(
        result === 'SENT'
          ? { tone: 'success', text: `Đã gửi email đặt lại mật khẩu tới ${u.email}. Liên kết có hạn 30 phút.` }
          : { tone: 'warn', text: 'Vừa gửi email trong ít phút trước nên chưa gửi thêm. Liên kết cũ vẫn dùng được.' },
      )
      setConfirming(false)
    } catch (err) {
      setMessage({ tone: 'error', text: apiErrorMessage(err, 'Không gửi được email. Vui lòng thử lại.') })
      setConfirming(false)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className={styles.resetBlock}>
      <button
        type="button"
        className={`btn btn-outline ${styles.action}`}
        disabled={locked || busy}
        onClick={() => setConfirming(true)}
      >
        <Icon name="mail" size={15} />
        Gửi email đặt lại mật khẩu
      </button>
      {locked && <p className={styles.hint}>Mở khoá tài khoản trước rồi mới gửi được email đặt lại mật khẩu.</p>}
      {message && (
        <p
          role={message.tone === 'error' ? 'alert' : 'status'}
          className={`alert ${message.tone === 'success' ? 'alert-success' : message.tone === 'warn' ? 'alert-warn' : ''}`}
        >
          {message.text}
        </p>
      )}
      {confirming && (
        <ConfirmDialog
          title="Gửi email đặt lại mật khẩu?"
          quote={`${u.fullName} · ${u.email}`}
          message="Người dùng nhận email có liên kết đặt mật khẩu mới (hạn 30 phút). Mật khẩu hiện tại vẫn dùng được cho đến khi họ đặt mật khẩu mới. Thao tác được ghi vào Nhật ký thao tác."
          confirmLabel="Gửi email"
          confirmTone="primary"
          busy={busy}
          onConfirm={send}
          onCancel={() => setConfirming(false)}
        />
      )}
    </div>
  )
}
