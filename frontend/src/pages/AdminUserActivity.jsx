import { useCallback, useEffect, useState } from 'react'
import { listAdminUsers, updateUserStatus } from '../api/adminUsers'
import { useAuth } from '../auth/AuthContext'
import ConfirmDialog from '../components/ConfirmDialog'
import Icon from '../components/Icon'
import Pagination from '../components/Pagination'
import AdminUserDetail from './AdminUserDetail'
import { apiErrorMessage } from '../constants/scoring'
import { formatActivity, initials } from '../utils/format'
// Dùng chung bố cục bảng và thẻ di động với trang Quản lý câu hỏi; file riêng chỉ chứa phần khác
import base from './AdminQuestionsPage.module.css'
import styles from './AdminUserActivity.module.css'

const PAGE_SIZE = 10
const DEBOUNCE_MS = 400
const STATUS_OPTIONS = [
  { value: '', label: 'Trạng thái: Tất cả' },
  { value: 'ACTIVE', label: 'Trạng thái: Hoạt động' },
  { value: 'LOCKED', label: 'Trạng thái: Đã khoá' },
]
const nf = new Intl.NumberFormat('en-US')
const scoreFmt = new Intl.NumberFormat('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 })

// 404 ở thao tác khoá: người dùng không còn (hoặc là tài khoản Hệ thống) -> tải lại danh sách
function statusErrorMessage(err) {
  if (err.status === 404) return 'Không tìm thấy người dùng này nữa. Danh sách sẽ được tải lại.'
  return apiErrorMessage(err, 'Không đổi được trạng thái tài khoản. Vui lòng thử lại.')
}

/**
 * Khối "Hoạt động người dùng" trên trang Tổng quan (Figma admin): tìm theo tên/email, lọc trạng thái, xem chi tiết
 * trong ngăn phải, khoá/mở khoá có xác nhận. onToast(title, text) báo thành công; cảnh báo (người dùng không còn)
 * hiện ngay trên bảng và mất khi có thao tác tiếp theo.
 */
export default function AdminUserActivity({ onToast }) {
  const { user: me } = useAuth()
  const [status, setStatus] = useState('')
  const [queryInput, setQueryInput] = useState('')
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(0)
  const [reloadKey, setReloadKey] = useState(0)
  const [result, setResult] = useState({ key: null, data: null, error: null })
  const [target, setTarget] = useState(null) // { user, next: 'LOCKED' | 'ACTIVE' }
  const [detailId, setDetailId] = useState(null)
  const [warning, setWarning] = useState(null)
  // Ổn định để effect tải chi tiết không chạy lại mỗi lần trang render
  const closeDetail = useCallback(() => setDetailId(null), [])
  const detailGone = useCallback(() => {
    setDetailId(null)
    setWarning('Không tìm thấy người dùng này nữa. Danh sách đã được tải lại.')
    setReloadKey((k) => k + 1)
  }, [])

  const rolesSaved = useCallback(
    (message) => {
      onToast(message, 'Thao tác đã được ghi vào Nhật ký thao tác.')
      setReloadKey((k) => k + 1)
    },
    [onToast],
  )

  const key = `${status}|${query}|${page}|${reloadKey}`

  useEffect(() => {
    const timer = setTimeout(() => {
      // Không gọi setPage trong updater của setQuery: updater phải thuần (StrictMode gọi hai lần)
      const next = queryInput.trim()
      if (next === query) return
      setQuery(next)
      setPage(0)
    }, DEBOUNCE_MS)
    return () => clearTimeout(timer)
  }, [queryInput, query])

  useEffect(() => {
    let cancelled = false
    listAdminUsers({ q: query, status, page, size: PAGE_SIZE })
      .then((data) => {
        if (cancelled) return
        // Lọc "Đã khoá" rồi mở khoá hết trang cuối: lùi một trang
        if (data.content.length === 0 && page > 0) setPage(page - 1)
        else setResult({ key, data, error: null })
      })
      .catch((error) => !cancelled && setResult({ key, data: null, error }))
    return () => {
      cancelled = true
    }
  }, [status, query, page, key])

  const loading = result.key !== key
  const data = result.data
  const total = data?.totalElements ?? 0

  return (
    <section className={`card ${styles.section}`} aria-labelledby="user-activity-title">
      <div className={styles.head}>
        <div>
          <h2 id="user-activity-title" className="section-title">
            Hoạt động người dùng
          </h2>
          <p className={styles.sub}>Số bài đã luyện và lần hoạt động gần nhất của từng tài khoản.</p>
        </div>
        <div className={styles.tools}>
          <label className={styles.search}>
            <span className="visually-hidden">Tìm theo tên hoặc email</span>
            <Icon name="search" size={14} />
            <input
              type="search"
              className="input"
              maxLength={200}
              value={queryInput}
              onChange={(e) => setQueryInput(e.target.value)}
              placeholder="Tìm theo tên hoặc email"
            />
          </label>
          <label>
            <span className="visually-hidden">Lọc trạng thái</span>
            <select
              className="select"
              value={status}
              onChange={(e) => {
                setStatus(e.target.value)
                setPage(0)
              }}
            >
              {STATUS_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      {warning && (
        <p className={`alert alert-warn ${base.alert}`} role="status">
          {warning}
        </p>
      )}

      {result.error && !loading && (
        <div role="alert" className={`alert ${base.alert} ${styles.errorRow}`}>
          <span>Không tải được danh sách người dùng: {apiErrorMessage(result.error)}</span>
          <button type="button" className="btn btn-outline" onClick={() => setReloadKey((k) => k + 1)}>
            Thử lại
          </button>
        </div>
      )}

      {loading && !data && (
        <p className={base.state} role="status">
          Đang tải...
        </p>
      )}

      {data && data.content.length === 0 && (
        <p className={`${base.state} ${styles.empty}`}>
          {query || status ? 'Không có người dùng nào khớp bộ lọc.' : 'Chưa có tài khoản nào đăng ký.'}
        </p>
      )}

      {data && data.content.length > 0 && (
        <>
          <div className={`${base.tableWrap} ${styles.tableWrap} ${loading ? base.loading : ''}`}>
            <table className={base.table}>
              <thead>
                <tr>
                  <th scope="col">Người dùng</th>
                  <th scope="col">Số bài</th>
                  <th scope="col">Điểm TB</th>
                  <th scope="col">Hoạt động gần nhất</th>
                  <th scope="col">Trạng thái</th>
                  <th scope="col" className={base.actionsHead}>
                    Thao tác
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.content.map((u) => (
                  <UserRow
                    key={u.id}
                    user={u}
                    isSelf={u.id === me?.id}
                    onAsk={(user, next) => {
                      setWarning(null)
                      setTarget({ user, next })
                    }}
                    onOpen={() => {
                      setWarning(null)
                      setDetailId(u.id)
                    }}
                  />
                ))}
              </tbody>
            </table>
          </div>
          <div className={base.pagination}>
            <Pagination
              page={data.page ?? page}
              totalPages={data.totalPages ?? 0}
              onChange={setPage}
              summary={`Hiển thị ${(data.page ?? 0) * PAGE_SIZE + 1}–${Math.min(total, ((data.page ?? 0) + 1) * PAGE_SIZE)} trên ${nf.format(total)} người dùng`}
            />
          </div>
        </>
      )}

      {detailId && (
        <AdminUserDetail
          userId={detailId}
          isSelf={detailId === me?.id}
          reloadKey={reloadKey}
          onAsk={(user, next) => setTarget({ user, next })}
          onClose={closeDetail}
          onGone={detailGone}
          onRolesSaved={rolesSaved}
        />
      )}

      {/* Sau ngăn chi tiết trong DOM để hộp xác nhận nằm trên ngăn khi mở từ đó */}
      {target && (
        <StatusDialog
          target={target}
          onCancel={() => setTarget(null)}
          onDone={(title) => {
            setTarget(null)
            onToast(title, 'Thao tác đã được ghi vào Nhật ký thao tác.')
            setReloadKey((k) => k + 1)
          }}
          onGone={(message) => {
            setTarget(null)
            // Báo lý do trước khi tải lại, để dòng biến mất không gây khó hiểu
            setWarning(message)
            setReloadKey((k) => k + 1)
          }}
        />
      )}
    </section>
  )
}

function UserRow({ user: u, isSelf, onAsk, onOpen }) {
  const locked = u.status === 'LOCKED'
  // Backend chặn khoá admin và tự khoá (409); ẩn nút cho đỡ bấm nhầm, nhưng admin bị khoá vẫn mở được
  const canLock = !locked && u.role !== 'ADMIN' && !isSelf
  return (
    <tr>
      <td data-label="Người dùng" className={styles.userCell}>
        <span className={styles.user}>
          <span className={styles.avatar} aria-hidden>
            {initials(u.fullName)}
          </span>
          <span className={styles.identity}>
            <span className={styles.name}>
              {u.fullName}
              {isSelf && <span className={styles.self}> (bạn)</span>}
              {u.role === 'ADMIN' && <span className={`pill pill-indigo ${styles.rolePill}`}>Quản trị viên</span>}
            </span>
            <span className={`${base.meta} ${styles.email}`}>{u.email}</span>
          </span>
        </span>
      </td>
      <td data-label="Số bài" className={styles.num}>
        {nf.format(u.totalSessions)}
      </td>
      <td data-label="Điểm TB" className={styles.num}>
        {u.averageScore == null ? '—' : scoreFmt.format(u.averageScore)}
      </td>
      <td data-label="Hoạt động gần nhất">
        {u.lastPracticeAt ? formatActivity(u.lastPracticeAt) : <span className={base.meta}>Chưa luyện</span>}
      </td>
      <td data-label="Trạng thái">
        {locked ? (
          <span className="pill pill-red pill-dot">Đã khoá</span>
        ) : (
          <span className="pill pill-green pill-dot">Hoạt động</span>
        )}
      </td>
      <td className={`${base.actions} ${styles.actionCell}`}>
        <button type="button" className={base.link} onClick={onOpen} aria-label={`Xem chi tiết ${u.fullName}`}>
          Xem chi tiết
        </button>
        {locked && (
          <button type="button" className={`${base.link} ${base.linkGreen}`} onClick={() => onAsk(u, 'ACTIVE')}>
            Mở khoá
          </button>
        )}
        {canLock && (
          <button type="button" className={`${base.link} ${base.linkDanger}`} onClick={() => onAsk(u, 'LOCKED')}>
            Khoá
          </button>
        )}
      </td>
    </tr>
  )
}

function StatusDialog({ target, onCancel, onDone, onGone }) {
  const { user, next } = target
  const locking = next === 'LOCKED'
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  async function confirm() {
    if (busy) return
    setBusy(true)
    setError(null)
    try {
      await updateUserStatus(user.id, next)
      onDone(locking ? `Đã khoá tài khoản ${user.email}` : `Đã mở khoá tài khoản ${user.email}`)
    } catch (err) {
      if (err.status === 404) onGone(statusErrorMessage(err))
      else {
        setError(statusErrorMessage(err))
        setBusy(false)
      }
    }
  }

  return (
    <ConfirmDialog
      icon={locking ? 'danger' : undefined}
      title={locking ? 'Khoá tài khoản này?' : 'Mở khoá tài khoản?'}
      quote={`${user.fullName} · ${user.email}`}
      message={
        locking
          ? 'Người dùng sẽ không đăng nhập được và bị đăng xuất ở lần thao tác kế tiếp, khi đăng nhập sẽ thấy “Tài khoản đã bị khoá”. Lịch sử luyện tập vẫn được giữ, có thể mở khoá lại bất cứ lúc nào.'
          : 'Người dùng sẽ đăng nhập lại được. Khoá tạm do nhập sai mật khẩu (nếu có) cũng được xoá.'
      }
      confirmLabel={locking ? 'Khoá tài khoản' : 'Mở khoá'}
      confirmTone={locking ? 'danger' : 'primary'}
      busy={busy}
      error={error}
      onConfirm={confirm}
      onCancel={onCancel}
    />
  )
}
