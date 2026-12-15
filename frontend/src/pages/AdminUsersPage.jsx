import { useCallback, useEffect, useState } from 'react'
import { listAdminUsers, updateUserStatus } from '../api/adminUsers'
import { useAuth } from '../auth/AuthContext'
import Breadcrumb from '../components/Breadcrumb'
import ConfirmDialog from '../components/ConfirmDialog'
import Icon from '../components/Icon'
import Pagination from '../components/Pagination'
import AdminUserDetail from './AdminUserDetail'
import { apiErrorMessage } from '../constants/scoring'
// Dùng chung bố cục bảng, bộ lọc, thẻ di động với trang Quản lý câu hỏi; file riêng chỉ chứa phần khác
import base from './AdminQuestionsPage.module.css'
import styles from './AdminUsersPage.module.css'

const PAGE_SIZE = 10
const DEBOUNCE_MS = 400
const STATUS_OPTIONS = [
  { value: '', label: 'Tất cả' },
  { value: 'ACTIVE', label: 'Đang hoạt động' },
  { value: 'LOCKED', label: 'Đã khoá' },
]
const dateFmt = new Intl.DateTimeFormat('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' })
const scoreFmt = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 1 })

// 404 ở thao tác khoá: người dùng không còn (hoặc là tài khoản Hệ thống) -> tải lại danh sách
function statusErrorMessage(err) {
  if (err.status === 404) return 'Không tìm thấy người dùng này nữa. Danh sách sẽ được tải lại.'
  return apiErrorMessage(err, 'Không đổi được trạng thái tài khoản. Vui lòng thử lại.')
}

export default function AdminUsersPage() {
  const { user: me } = useAuth()
  const [status, setStatus] = useState('')
  const [queryInput, setQueryInput] = useState('')
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(0)
  const [reloadKey, setReloadKey] = useState(0)
  const [result, setResult] = useState({ key: null, data: null, error: null })
  const [target, setTarget] = useState(null) // { user, next: 'LOCKED' | 'ACTIVE' }
  const [notice, setNotice] = useState(null)
  const [detailId, setDetailId] = useState(null)
  // Ổn định để effect tải chi tiết không chạy lại mỗi lần trang render
  const closeDetail = useCallback(() => setDetailId(null), [])
  const detailGone = useCallback(() => {
    setDetailId(null)
    setNotice({ tone: 'warn', text: 'Không tìm thấy người dùng này nữa. Danh sách đã được tải lại.' })
    setReloadKey((k) => k + 1)
  }, [])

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

  function ask(user, next) {
    setNotice(null)
    setTarget({ user, next })
  }

  return (
    <div className="container page">
      <Breadcrumb items={[{ label: 'Tổng quan', to: '/dashboard' }]} current="Người dùng" />
      <div className={base.titleRow}>
        <div>
          <h1 className="page-title">Người dùng</h1>
          <p className="page-sub">Tìm tài khoản, xem mức độ luyện tập, khoá hoặc mở khoá đăng nhập.</p>
        </div>
      </div>

      {notice && (
        <p role="status" className={`alert ${notice.tone === 'warn' ? 'alert-warn' : 'alert-success'} ${base.alert}`}>
          {notice.text}
        </p>
      )}

      <section className={`card ${base.filters}`}>
        <label className="field">
          <span className={base.label}>Tìm kiếm</span>
          <input
            type="search"
            className="input"
            maxLength={200}
            value={queryInput}
            onChange={(e) => setQueryInput(e.target.value)}
            placeholder="Họ tên hoặc email..."
          />
        </label>
        <label className="field">
          <span className={base.label}>Trạng thái</span>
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
      </section>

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
        <section className={`card ${base.empty}`}>
          <h3>Không có người dùng nào</h3>
          <p>{query || status ? 'Thử đổi từ khoá hoặc bộ lọc trạng thái.' : 'Chưa có tài khoản nào đăng ký.'}</p>
        </section>
      )}

      {data && data.content.length > 0 && (
        <>
          <div className={`${base.tableWrap} ${loading ? base.loading : ''}`}>
            <table className={base.table}>
              <thead>
                <tr>
                  <th scope="col">Người dùng</th>
                  <th scope="col">Vai trò</th>
                  <th scope="col">Trạng thái</th>
                  <th scope="col" className={styles.num}>
                    Số phiên
                  </th>
                  <th scope="col" className={styles.num}>
                    Điểm TB
                  </th>
                  <th scope="col">Luyện gần nhất</th>
                  <th scope="col">
                    <span className="visually-hidden">Thao tác</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.content.map((u) => (
                  <UserRow
                    key={u.id}
                    user={u}
                    isSelf={u.id === me?.id}
                    onAsk={ask}
                    onOpen={() => {
                      setNotice(null)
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
              summary={`Hiển thị ${(data.page ?? 0) * PAGE_SIZE + 1}–${Math.min(total, ((data.page ?? 0) + 1) * PAGE_SIZE)} trên ${total.toLocaleString('vi-VN')} người dùng`}
              aside={`${PAGE_SIZE} / trang`}
            />
          </div>
        </>
      )}

      <p className={base.footNote}>
        <Icon name="info" size={14} />
        Tài khoản bị khoá không đăng nhập được và bị đăng xuất ở lần thao tác kế tiếp; dữ liệu luyện tập vẫn được giữ.
        Không khoá được tài khoản quản trị viên hay chính mình.
      </p>

      {detailId && (
        <AdminUserDetail
          userId={detailId}
          isSelf={detailId === me?.id}
          reloadKey={reloadKey}
          onAsk={ask}
          onClose={closeDetail}
          onGone={detailGone}
        />
      )}

      {/* Sau ngăn chi tiết trong DOM để hộp xác nhận nằm trên ngăn khi mở từ đó */}
      {target && (
        <StatusDialog
          target={target}
          onCancel={() => setTarget(null)}
          onDone={(message) => {
            setTarget(null)
            setNotice({ tone: 'success', text: message })
            setReloadKey((k) => k + 1)
          }}
          onGone={(message) => {
            setTarget(null)
            // Báo lý do trước khi tải lại, để dòng biến mất không gây khó hiểu
            setNotice({ tone: 'warn', text: message })
            setReloadKey((k) => k + 1)
          }}
        />
      )}
    </div>
  )
}

function UserRow({ user: u, isSelf, onAsk, onOpen }) {
  const locked = u.status === 'LOCKED'
  // Backend chặn khoá admin và tự khoá (409); ẩn nút cho đỡ bấm nhầm, nhưng admin bị khoá vẫn mở được
  const canLock = !locked && u.role !== 'ADMIN' && !isSelf
  return (
    <tr>
      <td data-label="Người dùng" className={styles.userCell}>
        <button
          type="button"
          className={`${base.contentText} ${styles.nameBtn}`}
          onClick={onOpen}
          aria-label={`Xem chi tiết ${u.fullName}`}
        >
          {u.fullName}
          {isSelf && <span className={styles.self}> (bạn)</span>}
        </button>
        <span className={`${base.meta} ${styles.email}`}>{u.email}</span>
      </td>
      <td data-label="Vai trò">
        <span className={`pill ${u.role === 'ADMIN' ? 'pill-indigo' : 'pill-gray'}`}>
          {u.role === 'ADMIN' ? 'Quản trị viên' : 'Thí sinh'}
        </span>
      </td>
      <td data-label="Trạng thái">
        {locked ? (
          <span className="pill pill-red pill-dot">Đã khoá</span>
        ) : (
          <span className="pill pill-green pill-dot">Hoạt động</span>
        )}
      </td>
      <td data-label="Số phiên" className={styles.num}>
        {u.totalSessions.toLocaleString('vi-VN')}
      </td>
      <td data-label="Điểm TB" className={styles.num}>
        {u.averageScore == null ? '—' : scoreFmt.format(u.averageScore)}
      </td>
      <td data-label="Luyện gần nhất">
        {u.lastPracticeAt ? dateFmt.format(new Date(u.lastPracticeAt)) : <span className={base.meta}>Chưa luyện</span>}
      </td>
      <td className={`${base.actions} ${styles.actionCell}`}>
        {locked && (
          <button type="button" className={base.link} onClick={() => onAsk(u, 'ACTIVE')}>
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
      onDone(locking ? `Đã khoá tài khoản ${user.email}.` : `Đã mở khoá tài khoản ${user.email}.`)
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
      title={locking ? 'Khoá tài khoản?' : 'Mở khoá tài khoản?'}
      message={
        locking
          ? `${user.fullName} (${user.email}) sẽ không đăng nhập được và bị đăng xuất ở lần thao tác kế tiếp. Dữ liệu luyện tập vẫn được giữ, có thể mở khoá lại bất cứ lúc nào.`
          : `${user.fullName} (${user.email}) sẽ đăng nhập lại được. Khoá tạm do nhập sai mật khẩu (nếu có) cũng được xoá.`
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
