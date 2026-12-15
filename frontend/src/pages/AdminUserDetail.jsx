import { useEffect, useState } from 'react'
import { getUserActivity } from '../api/adminUsers'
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
 * reloadKey đổi (vd sau khi khoá/mở khoá) thì tải lại; onAsk(user, next) mở hộp xác nhận ở trang cha.
 */
export default function AdminUserDetail({ userId, isSelf, reloadKey, onAsk, onClose, onGone }) {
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

          <StatusAction user={u} isSelf={isSelf} onAsk={onAsk} />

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
