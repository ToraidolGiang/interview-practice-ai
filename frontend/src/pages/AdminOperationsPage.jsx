import { useCallback, useEffect, useState } from 'react'
import {
  createAnnouncement,
  deleteAnnouncement,
  getLimits,
  listAnnouncements,
  listLoginEvents,
  updateAnnouncement,
  updateLimits,
} from '../api/adminOperations'
import Breadcrumb from '../components/Breadcrumb'
import ConfirmDialog from '../components/ConfirmDialog'
import Icon from '../components/Icon'
import Modal from '../components/Modal'
import Pagination from '../components/Pagination'
import Toast, { makeToast } from '../components/Toast'
import { apiErrorMessage } from '../constants/scoring'
import { initials } from '../utils/format'
import styles from './AdminOperationsPage.module.css'

const dateTimeFmt = new Intl.DateTimeFormat('vi-VN', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
  hour12: false,
})
const OUTCOMES = {
  SUCCESS: { label: 'Thành công', pill: 'pill-green' },
  BAD_PASSWORD: { label: 'Sai mật khẩu', pill: 'pill-red' },
  TEMP_LOCKED: { label: 'Bị khoá tạm', pill: 'pill-amber' },
  DISABLED: { label: 'Tài khoản bị khoá', pill: 'pill-red' },
}
const LOGIN_PAGE_SIZE = 10
const MESSAGE_MAX = 500

// <input type="datetime-local"> dùng giờ máy người xem, không có múi giờ; backend nhận ISO 8601 (UTC)
function toLocalInput(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function toIso(local) {
  return local ? new Date(local).toISOString() : null
}

/** Vận hành: thông báo cho ứng viên, giới hạn chấm điểm, lịch sử đăng nhập quản trị. */
export default function AdminOperationsPage() {
  const [toast, setToast] = useState(null)
  const hideToast = useCallback(() => setToast(null), [])
  const showToast = useCallback((title, text) => setToast(makeToast(title, text)), [])

  return (
    <div className="container page">
      <Breadcrumb items={[{ label: 'Tổng quan', to: '/admin' }]} current="Vận hành" />
      <h1 className={`page-title ${styles.title}`}>Vận hành</h1>
      <p className="page-sub">Thông báo cho ứng viên, giới hạn chấm điểm và lịch sử đăng nhập của quản trị viên.</p>
      <div className={styles.stack}>
        <Announcements onToast={showToast} />
        <Limits onToast={showToast} />
        <LoginHistory />
      </div>
      <Toast toast={toast} onDone={hideToast} />
    </div>
  )
}

function Announcements({ onToast }) {
  const [state, setState] = useState({ data: null, error: null })
  const [reloadKey, setReloadKey] = useState(0)
  const [form, setForm] = useState(null) // null = đóng; { item } = sửa, { item: null } = thêm
  const [toDelete, setToDelete] = useState(null)

  useEffect(() => {
    let cancelled = false
    listAnnouncements()
      .then((data) => !cancelled && setState({ data, error: null }))
      .catch((error) => !cancelled && setState({ data: null, error }))
    return () => {
      cancelled = true
    }
  }, [reloadKey])

  const reload = () => setReloadKey((k) => k + 1)

  return (
    <section className={`card ${styles.card}`} aria-labelledby="ann-title">
      <header className={styles.head}>
        <div>
          <h2 id="ann-title" className={styles.cardTitle}>
            Thông báo cho ứng viên
          </h2>
          <p className={styles.sub}>Hiện thành băng trên đầu app khi đang bật và trong khoảng thời gian. Tối đa 3 thông báo hiện cùng lúc.</p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => setForm({ item: null })}>
          <Icon name="plus" size={14} />
          Thêm thông báo
        </button>
      </header>

      {state.error && (
        <div role="alert" className={`alert ${styles.errorRow}`}>
          <span>Không tải được thông báo: {apiErrorMessage(state.error)}</span>
          <button type="button" className="btn btn-outline" onClick={reload}>
            Thử lại
          </button>
        </div>
      )}
      {!state.data && !state.error && <p className={styles.muted}>Đang tải...</p>}
      {state.data && state.data.length === 0 && <p className={styles.muted}>Chưa có thông báo nào.</p>}
      {state.data && state.data.length > 0 && (
        <ul className={styles.list}>
          {state.data.map((a) => (
            <li key={a.id} className={styles.item}>
              <div className={styles.itemMain}>
                <p className={styles.message}>{a.message}</p>
                <p className={styles.meta}>
                  <span className={`pill ${a.level === 'WARNING' ? 'pill-amber' : 'pill-indigo'}`}>
                    {a.level === 'WARNING' ? 'Cảnh báo' : 'Thông tin'}
                  </span>
                  {a.showingNow ? (
                    <span className="pill pill-green pill-dot">Đang hiện</span>
                  ) : a.active ? (
                    <span className="pill pill-gray">Ngoài khoảng thời gian</span>
                  ) : (
                    <span className="pill pill-gray">Đang tắt</span>
                  )}
                  {(a.startsAt || a.endsAt) && (
                    <span>
                      {a.startsAt ? `Từ ${dateTimeFmt.format(new Date(a.startsAt))}` : ''}
                      {a.startsAt && a.endsAt ? ' · ' : ''}
                      {a.endsAt ? `đến ${dateTimeFmt.format(new Date(a.endsAt))}` : ''}
                    </span>
                  )}
                  <span>Tạo bởi {a.createdByName}</span>
                </p>
              </div>
              <div className={styles.itemActions}>
                <button type="button" className={styles.link} onClick={() => setForm({ item: a })}>
                  Sửa
                </button>
                <button type="button" className={`${styles.link} ${styles.danger}`} onClick={() => setToDelete(a)}>
                  Xoá
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}

      {form && (
        <AnnouncementForm
          key={form.item?.id ?? 'new'}
          item={form.item}
          onCancel={() => setForm(null)}
          onSaved={(title) => {
            setForm(null)
            onToast(title, 'Thao tác đã được ghi vào Nhật ký thao tác.')
            reload()
          }}
          onGone={() => {
            setForm(null)
            reload()
          }}
        />
      )}
      {toDelete && (
        <DeleteAnnouncement
          item={toDelete}
          onCancel={() => setToDelete(null)}
          onDone={() => {
            setToDelete(null)
            onToast('Đã xoá thông báo', 'Thao tác đã được ghi vào Nhật ký thao tác.')
            reload()
          }}
        />
      )}
    </section>
  )
}

function DeleteAnnouncement({ item, onCancel, onDone }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  async function confirm() {
    setBusy(true)
    setError(null)
    try {
      await deleteAnnouncement(item.id)
      onDone()
    } catch (err) {
      // 404: đã bị xoá ở nơi khác, coi như xong
      if (err.status === 404) onDone()
      else {
        setError(apiErrorMessage(err, 'Không xoá được thông báo.'))
        setBusy(false)
      }
    }
  }

  return (
    <ConfirmDialog
      icon="danger"
      title="Xoá thông báo này?"
      quote={item.message}
      message="Thông báo biến mất khỏi app của ứng viên ngay. Nếu chỉ muốn tạm ẩn, hãy tắt thông báo thay vì xoá."
      confirmLabel="Xoá thông báo"
      busy={busy}
      error={error}
      onConfirm={confirm}
      onCancel={onCancel}
    />
  )
}

function AnnouncementForm({ item, onCancel, onSaved, onGone }) {
  const editing = item !== null
  const [values, setValues] = useState({
    message: item?.message ?? '',
    level: item?.level ?? 'INFO',
    active: item?.active ?? true,
    startsAt: toLocalInput(item?.startsAt),
    endsAt: toLocalInput(item?.endsAt),
  })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [fieldErrors, setFieldErrors] = useState({})

  const set = (field, value) => {
    setValues((v) => ({ ...v, [field]: value }))
    setFieldErrors((e) => ({ ...e, [field]: undefined }))
  }

  async function submit(e) {
    e.preventDefault()
    if (busy) return
    if (!values.message.trim()) {
      setFieldErrors({ message: 'Nội dung thông báo không được để trống' })
      return
    }
    if (values.startsAt && values.endsAt && values.startsAt >= values.endsAt) {
      setFieldErrors({ endsAt: 'Thời điểm kết thúc phải sau thời điểm bắt đầu' })
      return
    }
    setBusy(true)
    setError(null)
    const body = {
      message: values.message.trim(),
      level: values.level,
      active: values.active,
      startsAt: toIso(values.startsAt),
      endsAt: toIso(values.endsAt),
    }
    try {
      if (editing) await updateAnnouncement(item.id, body)
      else await createAnnouncement(body)
      onSaved(editing ? 'Đã lưu thông báo' : 'Đã thêm thông báo')
    } catch (err) {
      if (err.status === 404) {
        onGone()
        return
      }
      setFieldErrors(Object.fromEntries((err.fieldErrors ?? []).map((f) => [f.field, f.message])))
      setError(err.fieldErrors?.length ? 'Vui lòng kiểm tra lại các trường được đánh dấu.' : apiErrorMessage(err))
      setBusy(false)
    }
  }

  return (
    <Modal title={editing ? 'Sửa thông báo' : 'Thêm thông báo'} subtitle="Ứng viên thấy thông báo như băng trên đầu trang." busy={busy} onClose={onCancel}>
      <form className={styles.form} onSubmit={submit} noValidate>
        {error && (
          <p role="alert" className="alert">
            {error}
          </p>
        )}
        <label className="field">
          <span className="label">Nội dung *</span>
          <textarea
            className={`textarea ${fieldErrors.message ? 'input-error' : ''}`}
            rows={3}
            maxLength={MESSAGE_MAX}
            value={values.message}
            onChange={(e) => set('message', e.target.value)}
            aria-invalid={fieldErrors.message ? true : undefined}
          />
          {fieldErrors.message ? (
            <span className="field-error">{fieldErrors.message}</span>
          ) : (
            <span className="hint">
              {values.message.length}/{MESSAGE_MAX} ký tự
            </span>
          )}
        </label>
        <div className={styles.formGrid}>
          <label className="field">
            <span className="label">Mức độ</span>
            <select className="select" value={values.level} onChange={(e) => set('level', e.target.value)}>
              <option value="INFO">Thông tin</option>
              <option value="WARNING">Cảnh báo</option>
            </select>
          </label>
          <label className={styles.check}>
            <input type="checkbox" checked={values.active} onChange={(e) => set('active', e.target.checked)} />
            Đang bật
          </label>
          <label className="field">
            <span className="label">Bắt đầu hiện (tuỳ chọn)</span>
            <input type="datetime-local" className="input" value={values.startsAt} onChange={(e) => set('startsAt', e.target.value)} />
          </label>
          <label className="field">
            <span className="label">Ngừng hiện (tuỳ chọn)</span>
            <input
              type="datetime-local"
              className={`input ${fieldErrors.endsAt ? 'input-error' : ''}`}
              value={values.endsAt}
              onChange={(e) => set('endsAt', e.target.value)}
              aria-invalid={fieldErrors.endsAt ? true : undefined}
            />
            {fieldErrors.endsAt && <span className="field-error">{fieldErrors.endsAt}</span>}
          </label>
        </div>
        <div className={styles.formActions}>
          <button type="button" className="btn btn-outline" onClick={onCancel} disabled={busy}>
            Huỷ
          </button>
          <button type="submit" className="btn btn-primary" disabled={busy}>
            {busy ? 'Đang lưu...' : 'Lưu thông báo'}
          </button>
        </div>
      </form>
    </Modal>
  )
}

function Limits({ onToast }) {
  const [state, setState] = useState({ data: null, error: null })
  const [values, setValues] = useState({ day: '', processing: '' })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [fieldErrors, setFieldErrors] = useState({})
  const [confirming, setConfirming] = useState(false)

  const apply = useCallback((data) => {
    setState({ data, error: null })
    setValues({ day: String(data.maxEvaluationsPerDay), processing: String(data.maxProcessingPerUser) })
  }, [])

  useEffect(() => {
    let cancelled = false
    getLimits()
      .then((data) => !cancelled && apply(data))
      .catch((err) => !cancelled && setState({ data: null, error: err }))
    return () => {
      cancelled = true
    }
  }, [apply])

  const d = state.data
  const day = Number(values.day)
  const processing = Number(values.processing)
  const changed = d && (day !== d.maxEvaluationsPerDay || processing !== d.maxProcessingPerUser)
  // Tăng hạn mức ngày làm tăng chi phí AI tối đa: nói rõ trong hộp xác nhận
  const raisesCost = d && day > d.maxEvaluationsPerDay

  async function save() {
    setBusy(true)
    setError(null)
    setFieldErrors({})
    try {
      apply(await updateLimits({ maxEvaluationsPerDay: day, maxProcessingPerUser: processing }))
      setConfirming(false)
      onToast('Đã lưu giới hạn chấm điểm', 'Có hiệu lực ngay, không cần khởi động lại. Đã ghi vào Nhật ký thao tác.')
    } catch (err) {
      setConfirming(false)
      setFieldErrors(Object.fromEntries((err.fieldErrors ?? []).map((f) => [f.field, f.message])))
      setError(err.fieldErrors?.length ? 'Vui lòng kiểm tra lại các giá trị được đánh dấu.' : apiErrorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  function validate(e) {
    e.preventDefault()
    const errs = {}
    if (!Number.isInteger(day) || day < 1 || day > 500) errs.maxEvaluationsPerDay = 'Nhập số nguyên từ 1 đến 500'
    if (!Number.isInteger(processing) || processing < 1 || processing > 20) errs.maxProcessingPerUser = 'Nhập số nguyên từ 1 đến 20'
    setFieldErrors(errs)
    if (Object.keys(errs).length === 0) setConfirming(true)
  }

  return (
    <section className={`card ${styles.card}`} aria-labelledby="limits-title">
      <h2 id="limits-title" className={styles.cardTitle}>
        Giới hạn chấm điểm
      </h2>
      <p className={styles.sub}>Bảo vệ chi phí dịch vụ AI. Đổi có hiệu lực ngay cho mọi người dùng.</p>
      {state.error && (
        <p role="alert" className="alert">
          Không tải được giới hạn: {apiErrorMessage(state.error)}
        </p>
      )}
      {!d && !state.error && <p className={styles.muted}>Đang tải...</p>}
      {d && (
        <form onSubmit={validate} noValidate className={styles.limitsForm}>
          <label className="field">
            <span className="label">Lượt chấm tối đa mỗi người mỗi ngày</span>
            <input
              type="number"
              className={`input ${fieldErrors.maxEvaluationsPerDay ? 'input-error' : ''}`}
              min={1}
              max={500}
              value={values.day}
              onChange={(e) => setValues((v) => ({ ...v, day: e.target.value }))}
              aria-invalid={fieldErrors.maxEvaluationsPerDay ? true : undefined}
            />
            {fieldErrors.maxEvaluationsPerDay ? (
              <span className="field-error">{fieldErrors.maxEvaluationsPerDay}</span>
            ) : (
              <span className="hint">Mặc định trong cấu hình: {d.defaultMaxEvaluationsPerDay}. Tính theo ngày giờ Việt Nam.</span>
            )}
          </label>
          <label className="field">
            <span className="label">Phiên chấm đồng thời tối đa mỗi người</span>
            <input
              type="number"
              className={`input ${fieldErrors.maxProcessingPerUser ? 'input-error' : ''}`}
              min={1}
              max={20}
              value={values.processing}
              onChange={(e) => setValues((v) => ({ ...v, processing: e.target.value }))}
              aria-invalid={fieldErrors.maxProcessingPerUser ? true : undefined}
            />
            {fieldErrors.maxProcessingPerUser ? (
              <span className="field-error">{fieldErrors.maxProcessingPerUser}</span>
            ) : (
              <span className="hint">Mặc định trong cấu hình: {d.defaultMaxProcessingPerUser}. Chặn một người chiếm hết hàng đợi.</span>
            )}
          </label>
          {error && (
            <p role="alert" className="alert">
              {error}
            </p>
          )}
          <div className={styles.limitsActions}>
            {d.updatedAt && (
              <span className={styles.meta}>
                Sửa lần cuối {dateTimeFmt.format(new Date(d.updatedAt))}
                {d.updatedByName ? ` bởi ${d.updatedByName}` : ''}
              </span>
            )}
            <button type="submit" className="btn btn-primary" disabled={!changed || busy}>
              Lưu giới hạn
            </button>
          </div>
        </form>
      )}
      {confirming && (
        <ConfirmDialog
          icon={raisesCost ? 'warn' : undefined}
          title="Đổi giới hạn chấm điểm?"
          quote={`${d.maxEvaluationsPerDay} → ${day} lượt/ngày · ${d.maxProcessingPerUser} → ${processing} phiên đồng thời`}
          message={
            raisesCost
              ? 'Tăng giới hạn ngày làm tăng chi phí dịch vụ AI tối đa của mỗi người dùng. Thay đổi có hiệu lực ngay và được ghi vào Nhật ký thao tác.'
              : 'Thay đổi có hiệu lực ngay cho mọi người dùng và được ghi vào Nhật ký thao tác.'
          }
          confirmLabel="Lưu giới hạn"
          confirmTone="primary"
          busy={busy}
          onConfirm={save}
          onCancel={() => setConfirming(false)}
        />
      )}
    </section>
  )
}

function LoginHistory() {
  const [page, setPage] = useState(0)
  const [state, setState] = useState({ key: null, data: null, error: null })
  const [retry, setRetry] = useState(0)
  const key = `${page}|${retry}`

  useEffect(() => {
    let cancelled = false
    listLoginEvents({ page, size: LOGIN_PAGE_SIZE })
      .then((data) => !cancelled && setState({ key, data, error: null }))
      .catch((error) => !cancelled && setState({ key, data: null, error }))
    return () => {
      cancelled = true
    }
  }, [page, key])

  const data = state.data
  const total = data?.totalElements ?? 0

  return (
    <section className={`card ${styles.card}`} aria-labelledby="login-title">
      <h2 id="login-title" className={styles.cardTitle}>
        Lịch sử đăng nhập quản trị
      </h2>
      <p className={styles.sub}>Mọi lần đăng nhập vào tài khoản quản trị viên, kể cả thất bại. Lưu 90 ngày. Thấy lần lạ thì đổi mật khẩu và rà lại danh sách quản trị viên.</p>
      {state.error && (
        <div role="alert" className={`alert ${styles.errorRow}`}>
          <span>Không tải được lịch sử: {apiErrorMessage(state.error)}</span>
          <button type="button" className="btn btn-outline" onClick={() => setRetry((r) => r + 1)}>
            Thử lại
          </button>
        </div>
      )}
      {!data && !state.error && <p className={styles.muted}>Đang tải...</p>}
      {data && data.content.length === 0 && <p className={styles.muted}>Chưa ghi nhận lần đăng nhập nào từ khi có tính năng này.</p>}
      {data && data.content.length > 0 && (
        <>
          <div className={styles.tableWrap}>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th scope="col">Thời gian</th>
                  <th scope="col">Tài khoản</th>
                  <th scope="col">Kết quả</th>
                  <th scope="col">Địa chỉ IP</th>
                  <th scope="col">Trình duyệt</th>
                </tr>
              </thead>
              <tbody>
                {data.content.map((e) => {
                  const o = OUTCOMES[e.outcome] ?? { label: e.outcome, pill: 'pill-gray' }
                  return (
                    <tr key={e.id}>
                      <td data-label="Thời gian" className={styles.nowrap}>
                        {dateTimeFmt.format(new Date(e.at))}
                      </td>
                      <td data-label="Tài khoản">
                        <span className={styles.who}>
                          <span className={styles.avatar} aria-hidden>
                            {initials(e.fullName)}
                          </span>
                          <span>
                            {e.fullName}
                            <span className={styles.meta}>{e.email}</span>
                          </span>
                        </span>
                      </td>
                      <td data-label="Kết quả">
                        <span className={`pill ${o.pill}`}>{o.label}</span>
                      </td>
                      <td data-label="Địa chỉ IP" className={styles.nowrap}>
                        {e.ip ?? '—'}
                      </td>
                      <td data-label="Trình duyệt" className={styles.agent} title={e.userAgent ?? undefined}>
                        {e.userAgent ?? '—'}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          <Pagination
            page={data.page ?? page}
            totalPages={data.totalPages ?? 0}
            onChange={setPage}
            summary={`Hiển thị ${(data.page ?? 0) * LOGIN_PAGE_SIZE + 1}–${Math.min(total, ((data.page ?? 0) + 1) * LOGIN_PAGE_SIZE)} trên ${total.toLocaleString('en-US')} lượt`}
          />
        </>
      )}
    </section>
  )
}
