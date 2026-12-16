import { useEffect, useState } from 'react'
import { listAuditAdmins, listAuditLogs } from '../api/adminAuditLogs'
import Breadcrumb from '../components/Breadcrumb'
import Icon from '../components/Icon'
import Pagination from '../components/Pagination'
import { apiErrorMessage } from '../constants/scoring'
import { initials } from '../utils/format'
import base from './AdminQuestionsPage.module.css'
import styles from './AdminAuditLogPage.module.css'

const PAGE_SIZE = 20
const DEBOUNCE_MS = 400
const nf = new Intl.NumberFormat('en-US')
const dateFmt = new Intl.DateTimeFormat('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' })
const timeFmt = new Intl.DateTimeFormat('vi-VN', { hour: '2-digit', minute: '2-digit', hour12: false })

// Nhãn và màu theo mã hành động backend (AuditLogService.ACTIONS)
const ACTIONS = {
  CREATE: { label: 'Thêm câu hỏi', pill: 'pill-green' },
  UPDATE: { label: 'Sửa câu hỏi', pill: 'pill-indigo' },
  HIDE: { label: 'Ẩn câu hỏi', pill: 'pill-amber' },
  RESTORE: { label: 'Đổi trạng thái', pill: 'pill-gray' },
  DELETE: { label: 'Xoá câu hỏi', pill: 'pill-red' },
  LOCK: { label: 'Khoá tài khoản', pill: 'pill-red' },
  UNLOCK: { label: 'Mở khoá tài khoản', pill: 'pill-green' },
  ASSIGN_ROLE: { label: 'Gán vai trò', pill: 'pill-indigo' },
  REVOKE_ROLE: { label: 'Thu hồi vai trò', pill: 'pill-gray' },
  RETRY_SCORING: { label: 'Chấm lại phiên lỗi', pill: 'pill-amber' },
  SEND_RESET: { label: 'Gửi đặt lại mật khẩu', pill: 'pill-gray' },
}
// Thông báo và giới hạn chấm điểm dùng chung mã CREATE/UPDATE/DELETE với câu hỏi nên nhãn phải theo loại đối tượng
const ENTITY_ACTIONS = {
  ANNOUNCEMENT: {
    CREATE: { label: 'Thêm thông báo', pill: 'pill-green' },
    UPDATE: { label: 'Sửa thông báo', pill: 'pill-indigo' },
    DELETE: { label: 'Xoá thông báo', pill: 'pill-red' },
  },
  SETTING: { UPDATE: { label: 'Đổi giới hạn chấm', pill: 'pill-amber' } },
}
const PERIODS = [
  { value: '7', label: '7 ngày qua' },
  { value: '30', label: '30 ngày qua' },
  { value: '90', label: '90 ngày qua' },
  { value: '', label: 'Tất cả' },
]

const ROLE_NAMES = { ADMIN: 'Quản trị viên', CANDIDATE: 'Thí sinh' }
const roleName = (code) => ROLE_NAMES[code] ?? code

// Chi tiết gán/thu hồi vai trò backend ghi dạng "role=X; before=[A, B]; after=[C]" -> câu dễ đọc
function readableDetail(log) {
  const m = /^role=(\w+); before=\[(.*)\]; after=\[(.*)\]$/.exec(log.detail ?? '')
  if (!m || !log.action.endsWith('_ROLE')) return log.detail
  const list = (s) => (s ? s.split(', ').map(roleName).join(', ') : 'không có')
  return `${roleName(m[1])} · ${list(m[2])} → ${list(m[3])}`
}

function isoDaysAgo(days) {
  const d = new Date()
  d.setDate(d.getDate() - (days - 1))
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

export default function AdminAuditLogPage() {
  const [queryInput, setQueryInput] = useState('')
  const [query, setQuery] = useState('')
  const [action, setAction] = useState('')
  const [adminId, setAdminId] = useState('')
  const [period, setPeriod] = useState('30')
  const [page, setPage] = useState(0)
  const [retry, setRetry] = useState(0)
  const [result, setResult] = useState({ key: null, data: null, error: null })
  const [admins, setAdmins] = useState([])

  const key = `${query}|${action}|${adminId}|${period}|${page}|${retry}`

  useEffect(() => {
    const timer = setTimeout(() => {
      const next = queryInput.trim()
      if (next === query) return
      setQuery(next)
      setPage(0)
    }, DEBOUNCE_MS)
    return () => clearTimeout(timer)
  }, [queryInput, query])

  useEffect(() => {
    let cancelled = false
    listAuditLogs({
      q: query,
      action,
      adminId,
      from: period ? isoDaysAgo(Number(period)) : undefined,
      page,
      size: PAGE_SIZE,
    })
      .then((data) => !cancelled && setResult({ key, data, error: null }))
      .catch((error) => !cancelled && setResult({ key, data: null, error }))
    return () => {
      cancelled = true
    }
  }, [query, action, adminId, period, page, key])

  // Danh sách người thao tác chỉ để đổ bộ lọc; lỗi thì bộ lọc chỉ còn "Tất cả"
  useEffect(() => {
    let cancelled = false
    listAuditAdmins()
      .then((list) => !cancelled && setAdmins(list))
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [])

  const loading = result.key !== key
  const data = result.data
  const total = data?.totalElements ?? 0

  function change(setter) {
    return (e) => {
      setter(e.target.value)
      setPage(0)
    }
  }

  return (
    <div className="container page">
      <Breadcrumb items={[{ label: 'Tổng quan', to: '/admin' }]} current="Nhật ký thao tác" />
      <div className={base.titleRow}>
        <div>
          <h1 className="page-title">Nhật ký thao tác</h1>
          <p className="page-sub">
            Ghi lại mọi thao tác thêm, sửa, ẩn, xoá câu hỏi và khoá tài khoản của quản trị viên. Nhật ký chỉ để xem,
            không sửa hay xoá được.
          </p>
        </div>
      </div>

      <section className={`card ${base.filters} ${styles.filters}`} aria-label="Bộ lọc nhật ký">
        <label className="field">
          <span className={base.label}>Tìm kiếm</span>
          <span className={base.searchBox}>
            <Icon name="search" size={14} />
            <input
              type="search"
              className="input"
              maxLength={200}
              value={queryInput}
              onChange={(e) => setQueryInput(e.target.value)}
              placeholder="Nội dung câu hỏi hoặc email..."
            />
          </span>
        </label>
        <label className="field">
          <span className={base.label}>Hành động</span>
          <select className="select" value={action} onChange={change(setAction)}>
            <option value="">Tất cả</option>
            {Object.entries(ACTIONS).map(([value, a]) => (
              <option key={value} value={value}>
                {a.label}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span className={base.label}>Quản trị viên</span>
          <select className="select" value={adminId} onChange={change(setAdminId)}>
            <option value="">Tất cả</option>
            {admins.map((a) => (
              <option key={a.id} value={a.id}>
                {a.fullName}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span className={base.label}>Thời gian</span>
          <select className="select" value={period} onChange={change(setPeriod)}>
            {PERIODS.map((p) => (
              <option key={p.value} value={p.value}>
                {p.label}
              </option>
            ))}
          </select>
        </label>
      </section>

      {result.error && !loading && (
        <div role="alert" className={`alert ${base.alert} ${base.errorRow}`}>
          <span>Không tải được nhật ký: {apiErrorMessage(result.error)}</span>
          <button type="button" className="btn btn-outline" onClick={() => setRetry((r) => r + 1)}>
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
          <h3>Chưa có thao tác nào</h3>
          <p>Thử đổi bộ lọc hoặc chọn khoảng thời gian dài hơn.</p>
        </section>
      )}

      {data && data.content.length > 0 && (
        <section className={`card ${base.tableCard}`}>
          <div className={`${base.tableWrap} ${loading ? base.loading : ''}`}>
            <table className={base.table}>
              <thead>
                <tr>
                  <th scope="col">Thời gian</th>
                  <th scope="col">Quản trị viên</th>
                  <th scope="col">Hành động</th>
                  <th scope="col">Đối tượng</th>
                  <th scope="col">Chi tiết</th>
                </tr>
              </thead>
              <tbody>
                {data.content.map((log) => {
                  const a = ENTITY_ACTIONS[log.entityType]?.[log.action] ??
                    ACTIONS[log.action] ?? { label: 'Thao tác khác', pill: 'pill-gray' }
                  const at = new Date(log.createdAt)
                  return (
                    <tr key={log.id}>
                      <td data-label="Thời gian" className={styles.time}>
                        {dateFmt.format(at)}
                        <span className={styles.clock}>{timeFmt.format(at)}</span>
                      </td>
                      <td data-label="Quản trị viên">
                        <span className={styles.admin}>
                          <span className={styles.avatar} aria-hidden>
                            {initials(log.adminName)}
                          </span>
                          {log.adminName}
                        </span>
                      </td>
                      <td data-label="Hành động">
                        <span className={`pill ${a.pill}`}>{a.label}</span>
                      </td>
                      <td data-label="Đối tượng" className={styles.target}>
                        <span className={base.clamp} title={log.entityLabel ?? undefined}>
                          {log.entityLabel ?? <span className={base.meta}>Không còn dữ liệu</span>}
                        </span>
                      </td>
                      <td data-label="Chi tiết" className={styles.detail}>
                        {readableDetail(log) ?? '—'}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          <div className={base.pagination}>
            <Pagination
              page={data.page ?? page}
              totalPages={data.totalPages ?? 0}
              onChange={setPage}
              summary={`Hiển thị ${(data.page ?? 0) * PAGE_SIZE + 1}–${Math.min(total, ((data.page ?? 0) + 1) * PAGE_SIZE)} trên ${nf.format(total)} thao tác`}
            />
          </div>
        </section>
      )}
    </div>
  )
}
