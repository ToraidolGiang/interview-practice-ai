import { useCallback, useEffect, useState } from 'react'
import { getMonitoringReport, retryFailedSessions } from '../api/adminMonitoring'
import Breadcrumb from '../components/Breadcrumb'
import ConfirmDialog from '../components/ConfirmDialog'
import Icon from '../components/Icon'
import Toast, { makeToast } from '../components/Toast'
import { apiErrorMessage } from '../constants/scoring'
import styles from './AdminMonitoringPage.module.css'

const nf = new Intl.NumberFormat('en-US')
const pctFmt = new Intl.NumberFormat('en-US', { maximumFractionDigits: 1 })
const usdFmt = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 3 })
const PERIODS = [
  { days: 7, label: '7 ngày' },
  { days: 30, label: '30 ngày' },
  { days: 90, label: '90 ngày' },
]
const PROVIDER_LABELS = { STT: 'Nhận dạng giọng nói', LLM: 'Chấm điểm (LLM)', TTS: 'Đọc nhận xét' }
// Hàng đợi tự làm mới để theo dõi lúc đang chấm lại hàng loạt; tab ẩn thì bỏ qua lượt làm mới
const REFRESH_MS = 15000

function iso(d) {
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

function rangeOf(days) {
  const to = new Date()
  const from = new Date()
  from.setDate(to.getDate() - (days - 1))
  return { from: iso(from), to: iso(to) }
}

function pct(part, whole) {
  return whole > 0 ? `${pctFmt.format((part / whole) * 100)}%` : '—'
}

function duration(seconds) {
  if (seconds == null) return '—'
  if (seconds < 60) return `${seconds} giây`
  return `${Math.floor(seconds / 60)} phút ${seconds % 60} giây`
}

/** Giám sát chấm điểm và hệ thống: hàng đợi chấm, chất lượng chấm, hiệu năng và chi phí AI. */
export default function AdminMonitoringPage() {
  const [days, setDays] = useState(7)
  const [tick, setTick] = useState(0)
  const [state, setState] = useState({ key: null, data: null, error: null })
  const [toast, setToast] = useState(null)
  const hideToast = useCallback(() => setToast(null), [])
  const key = `${days}|${tick}`

  useEffect(() => {
    let cancelled = false
    getMonitoringReport(rangeOf(days))
      .then((data) => !cancelled && setState({ key, data, error: null }))
      .catch((error) => !cancelled && setState({ key, data: null, error }))
    return () => {
      cancelled = true
    }
  }, [days, key])

  useEffect(() => {
    const timer = setInterval(() => {
      if (document.visibilityState === 'visible') setTick((t) => t + 1)
    }, REFRESH_MS)
    return () => clearInterval(timer)
  }, [])

  const d = state.data
  // Lần tải đầu theo kỳ mới thì hiện mờ; làm mới định kỳ giữ số cũ cho đến khi có số mới
  const firstLoad = !d

  return (
    <div className="container page">
      <Breadcrumb items={[{ label: 'Tổng quan', to: '/admin' }]} current="Giám sát" />
      <div className={styles.titleRow}>
        <div>
          <h1 className="page-title">Giám sát hệ thống</h1>
          <p className="page-sub">Hàng đợi chấm, chất lượng chấm điểm, độ trễ và chi phí dịch vụ AI.</p>
        </div>
        <div className={styles.segmented} role="group" aria-label="Khoảng thời gian">
          {PERIODS.map((p) => (
            <button
              key={p.days}
              type="button"
              className={days === p.days ? styles.segActive : undefined}
              aria-pressed={days === p.days}
              onClick={() => setDays(p.days)}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      {state.error && (
        <div role="alert" className={`alert ${styles.errorRow}`}>
          <span>Không tải được số liệu giám sát: {apiErrorMessage(state.error)}</span>
          <button type="button" className="btn btn-outline" onClick={() => setTick((t) => t + 1)}>
            Thử lại
          </button>
        </div>
      )}
      {firstLoad && !state.error && (
        <p className={styles.muted} role="status">
          Đang tải...
        </p>
      )}

      {d && (
        <div className={styles.body}>
          <QueueCard
            queue={d.queue}
            onRefresh={() => setTick((t) => t + 1)}
            onRetried={(r) => {
              setToast(
                makeToast(
                  r.queued > 0 ? `Đã đưa ${r.queued} phiên vào hàng đợi chấm lại` : 'Không có phiên nào được chấm lại',
                  r.stoppedQueueFull
                    ? `Hàng đợi chấm đầy nên dừng sớm. Còn ${nf.format(r.remaining)} phiên có thể chấm lại.`
                    : `Còn ${nf.format(r.remaining)} phiên có thể chấm lại. Đã ghi vào Nhật ký thao tác.`,
                ),
              )
              setTick((t) => t + 1)
            }}
          />
          <QualityCard quality={d.quality} days={days} />
          <div className={styles.row}>
            <ProvidersCard providers={d.providers} />
            <CostChart daily={d.dailyCost} />
          </div>
        </div>
      )}

      <Toast toast={toast} onDone={hideToast} />
    </div>
  )
}

function QueueCard({ queue: q, onRefresh, onRetried }) {
  const [limit, setLimit] = useState(10)
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  // Quá nửa ngưỡng timeout thì cảnh báo: phiên sắp bị đánh PROCESSING_TIMEOUT
  const slow = q.oldestProcessingSeconds != null && q.oldestProcessingSeconds > q.stuckAfterSeconds / 2

  async function retry() {
    setBusy(true)
    setError(null)
    try {
      const result = await retryFailedSessions(limit)
      setConfirming(false)
      onRetried(result)
    } catch (err) {
      setError(apiErrorMessage(err, 'Không chấm lại được. Vui lòng thử lại.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className={`card ${styles.card}`} aria-labelledby="queue-title">
      <header className={styles.cardHead}>
        <h2 id="queue-title" className={styles.cardTitle}>
          Hàng đợi chấm (hiện tại)
        </h2>
        <button type="button" className={`${styles.link} ${styles.refresh}`} onClick={onRefresh}>
          <Icon name="refresh" size={14} />
          Làm mới
        </button>
      </header>
      <dl className={styles.metrics}>
        <Metric label="Đang chấm" value={nf.format(q.processing)} />
        <Metric
          label="Phiên chấm lâu nhất"
          value={duration(q.oldestProcessingSeconds)}
          tone={slow ? 'amber' : undefined}
          note={`Quá ${duration(q.stuckAfterSeconds)} bị dừng`}
        />
        <Metric label="Worker đang chạy" value={nf.format(q.workersActive)} />
        <Metric label="Đang xếp hàng" value={`${nf.format(q.queued)} / ${nf.format(q.queueCapacity)}`} />
        <Metric label="Phiên lỗi 24 giờ qua" value={nf.format(q.failedLast24h)} tone={q.failedLast24h ? 'red' : undefined} />
        <Metric label="Có thể chấm lại" value={nf.format(q.retryable)} />
      </dl>
      <div className={styles.retry}>
        <p className={styles.small}>
          Chấm lại các phiên lỗi do dịch vụ AI, máy chủ khởi động lại hoặc quá thời gian (không gồm câu trả lời quá
          ngắn). Không trừ vào lượt chấm trong ngày của người dùng; mỗi lượt gọi AI vẫn tính chi phí.
        </p>
        <div className={styles.retryActions}>
          <label>
            <span className="visually-hidden">Số phiên chấm lại</span>
            <select className="select" value={limit} onChange={(e) => setLimit(Number(e.target.value))}>
              {[5, 10, 20].map((n) => (
                <option key={n} value={n}>
                  Tối đa {n} phiên
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            className="btn btn-primary"
            disabled={q.retryable === 0 || busy}
            onClick={() => {
              setError(null)
              setConfirming(true)
            }}
          >
            Chấm lại phiên lỗi
          </button>
        </div>
      </div>
      {confirming && (
        <ConfirmDialog
          icon="warn"
          title="Chấm lại các phiên lỗi?"
          quote={`${nf.format(Math.min(limit, q.retryable))} phiên mới nhất trong ${nf.format(q.retryable)} phiên có thể chấm lại`}
          message="Mỗi phiên chạy lại toàn bộ bước nhận dạng giọng nói và chấm điểm, tốn chi phí như một lượt chấm thường. Người dùng thấy kết quả mới khi xong. Thao tác được ghi vào Nhật ký thao tác."
          confirmLabel="Chấm lại"
          confirmTone="primary"
          busy={busy}
          error={error}
          onConfirm={retry}
          onCancel={() => setConfirming(false)}
        />
      )}
    </section>
  )
}

function Metric({ label, value, note, tone }) {
  return (
    <div className={styles.metric}>
      <dt>{label}</dt>
      <dd className={tone ? styles[tone] : undefined}>{value}</dd>
      {note && <dd className={styles.metricNote}>{note}</dd>}
    </div>
  )
}

function QualityCard({ quality: q, days }) {
  const rows = [
    { label: 'Nghi chèn lệnh đổi điểm', value: q.injectionSuspected, of: q.results, hint: 'Transcript có câu yêu cầu chấm cao' },
    { label: 'Lạc đề', value: q.offTopic, of: q.results, hint: 'Tổng điểm bị giới hạn tối đa 30' },
    { label: 'Có trích dẫn sai', value: q.quoteInvalid, of: q.results, hint: 'Tiêu chí bị hạ xuống 2 điểm' },
    { label: 'Có lỗi kiến thức', value: q.knowledgeErrors, of: q.results, hint: 'Câu Kỹ thuật, đối chiếu đáp án tham chiếu' },
    { label: 'Phải chấm lại', value: q.rescoredSessions, of: q.totalSessions, hint: 'Phiên có từ 2 lượt chấm' },
    { label: 'Chấm lỗi', value: q.failedSessions, of: q.totalSessions, hint: 'Phiên kết thúc ở trạng thái lỗi' },
  ]
  return (
    <section className={`card ${styles.card}`} aria-labelledby="quality-title">
      <header className={styles.cardHead}>
        <h2 id="quality-title" className={styles.cardTitle}>
          Chất lượng chấm
        </h2>
        <span className={styles.cardMeta}>
          {days} ngày qua · {nf.format(q.results)} kết quả chấm · {nf.format(q.totalSessions)} phiên
        </span>
      </header>
      <ul className={styles.quality}>
        {rows.map((r) => (
          <li key={r.label}>
            <span className={styles.qualityLabel}>
              {r.label}
              <span className={styles.metricNote}>{r.hint}</span>
            </span>
            <span className={styles.qualityValue}>
              {nf.format(r.value)}
              <span className={styles.metricNote}>{pct(r.value, r.of)}</span>
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}

function ProvidersCard({ providers }) {
  return (
    <section className={`card ${styles.card}`} aria-labelledby="providers-title">
      <h2 id="providers-title" className={styles.cardTitle}>
        Dịch vụ AI
      </h2>
      <div className={styles.tableWrap}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th scope="col">Dịch vụ</th>
              <th scope="col">Lượt gọi</th>
              <th scope="col">Độ trễ TB</th>
              <th scope="col">p95</th>
              <th scope="col">Chi phí</th>
            </tr>
          </thead>
          <tbody>
            {providers.map((p) => (
              <tr key={p.provider}>
                <th scope="row">
                  {PROVIDER_LABELS[p.provider] ?? p.provider}
                  <span className={styles.metricNote}>{p.provider}</span>
                </th>
                <td>{nf.format(p.calls)}</td>
                <td>{p.avgLatencyMs == null ? '—' : `${nf.format(p.avgLatencyMs)} ms`}</td>
                <td>{p.p95LatencyMs == null ? '—' : `${nf.format(p.p95LatencyMs)} ms`}</td>
                <td>{usdFmt.format(p.cost ?? 0)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className={styles.small}>p95: 95% lượt gọi nhanh hơn mức này. Chi phí là ước tính theo đơn giá nhà cung cấp.</p>
    </section>
  )
}

// Chi phí theo ngày, một màu; số tiền hiện khi rê chuột (title) và trong bảng cho trình đọc màn hình
function CostChart({ daily }) {
  const max = Math.max(0.000001, ...daily.map((d) => Number(d.cost)))
  const total = daily.reduce((sum, d) => sum + Number(d.cost), 0)
  const tickEvery = Math.max(1, Math.ceil(daily.length / 8))
  return (
    <section className={`card ${styles.card}`} aria-labelledby="cost-title">
      <header className={styles.cardHead}>
        <h2 id="cost-title" className={styles.cardTitle}>
          Chi phí AI theo ngày
        </h2>
        <span className={styles.cardMeta}>Tổng {usdFmt.format(total)}</span>
      </header>
      {total === 0 && (
        <p className={styles.small}>
          Chưa phát sinh chi phí trong khoảng này (hoặc nhà cung cấp chưa có đơn giá để ước tính).
        </p>
      )}
      <div className={styles.bars} aria-hidden="true">
        {daily.map((d, i) => (
          <div key={d.date} className={styles.barCol} title={`${d.date}: ${usdFmt.format(d.cost)} · ${d.calls} lượt`}>
            <span className={styles.bar} style={{ height: `${(Number(d.cost) / max) * 100}%` }} />
            <span className={styles.barLabel}>{i % tickEvery === 0 ? d.date.slice(5).split('-').reverse().join('/') : ''}</span>
          </div>
        ))}
      </div>
      <table className="visually-hidden">
        <caption>Chi phí AI theo ngày</caption>
        <tbody>
          {daily.map((d) => (
            <tr key={d.date}>
              <th scope="row">{d.date}</th>
              <td>{usdFmt.format(d.cost)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}
