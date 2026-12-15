import { useCallback, useEffect, useState } from 'react'
import { exportAnalyticsCsv, getAnalyticsBreakdown, getAnalyticsOverview } from '../api/adminAnalytics'
import { getScoringConfig } from '../api/adminScoring'
import Icon from '../components/Icon'
import Toast, { makeToast } from '../components/Toast'
import { apiErrorMessage, CRITERIA, RUBRIC_VERSION } from '../constants/scoring'
import { INDUSTRIES } from '../constants/taxonomy'
import AdminUserActivity from './AdminUserActivity'
import styles from './AdminOverviewPage.module.css'

const nf = new Intl.NumberFormat('en-US')
const scoreFmt = new Intl.NumberFormat('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
const usdFmt = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 2 })
const WEEKDAYS = ['CN', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7']
const MAX_CUSTOM_DAYS = 366
// Nhãn tiếng Việt cho mã lỗi chấm (khớp mã backend: ScoringPipeline, LlmException, SessionRecoveryRunner)
const ERROR_LABELS = {
  STT_ERROR: 'Không nhận diện được giọng nói',
  ANSWER_TOO_SHORT: 'Câu trả lời dưới 15 từ',
  LLM_ERROR: 'Dịch vụ AI không phản hồi',
  INVALID_RESULT: 'Kết quả chấm không hợp lệ',
  PROCESSING_TIMEOUT: 'Chấm quá thời gian cho phép',
  SERVER_RESTART: 'Máy chủ khởi động lại',
  INTERNAL_ERROR: 'Lỗi hệ thống khi chấm',
  UNKNOWN: 'Không rõ nguyên nhân',
}
const CRITERION_SCOPE = {
  RELEVANCE: 'mọi loại câu hỏi',
  STRUCTURE: 'mọi loại câu hỏi',
  DEPTH: 'mọi loại câu hỏi',
  CORRECTNESS: 'chỉ câu Kỹ thuật',
  DELIVERY: 'tính tự động',
}
// Dưới ngưỡng này thanh tiêu chí đổi màu cảnh báo (kèm số điểm nên không chỉ dựa vào màu)
const LOW_CRITERION = 3.5
const RANGES = [
  { value: 'today', label: 'Hôm nay', noun: 'hôm nay' },
  { value: 'week', label: 'Tuần này', noun: 'trong tuần' },
  { value: 'month', label: 'Tháng này', noun: 'trong tháng' },
  { value: 'custom', label: 'Tuỳ chọn', noun: 'trong khoảng' },
]

function iso(date) {
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

// Khoảng ngày theo giờ máy người xem; tuần bắt đầu thứ Hai như lịch Việt Nam
function presetRange(preset) {
  const today = new Date()
  if (preset === 'today') return { from: iso(today), to: iso(today) }
  if (preset === 'month') return { from: iso(new Date(today.getFullYear(), today.getMonth(), 1)), to: iso(today) }
  const monday = new Date(today)
  monday.setDate(today.getDate() - ((today.getDay() + 6) % 7))
  return { from: iso(monday), to: iso(today) }
}

function daysBetween(from, to) {
  return Math.round((new Date(to) - new Date(from)) / 864e5) + 1
}

export default function AdminOverviewPage() {
  const [preset, setPreset] = useState('week')
  const [custom, setCustom] = useState(() => presetRange('week'))
  const [industry, setIndustry] = useState('')
  const [state, setState] = useState({ key: null, overview: null, breakdown: null, error: null })
  const [models, setModels] = useState(null)
  const [exporting, setExporting] = useState(false)
  const [exportError, setExportError] = useState(null)
  const [toast, setToast] = useState(null)
  const [retry, setRetry] = useState(0)
  const hideToast = useCallback(() => setToast(null), [])
  const showToast = useCallback((title, text) => setToast(makeToast(title, text)), [])

  const range = { ...(preset === 'custom' ? custom : presetRange(preset)), industry }
  const rangeError =
    preset !== 'custom'
      ? null
      : !custom.from || !custom.to
        ? 'Chọn đủ ngày bắt đầu và ngày kết thúc.'
        : custom.from > custom.to
          ? 'Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.'
          : daysBetween(custom.from, custom.to) > MAX_CUSTOM_DAYS
            ? `Khoảng ngày tối đa ${MAX_CUSTOM_DAYS} ngày.`
            : null
  const key = `${range.from}|${range.to}|${industry}|${retry}`
  const noun = RANGES.find((r) => r.value === preset).noun

  useEffect(() => {
    if (rangeError) return undefined
    let cancelled = false
    const [from, to, scoped] = key.split('|')
    const query = { from, to, industry: scoped }
    Promise.all([getAnalyticsOverview(query), getAnalyticsBreakdown(query)])
      .then(([overview, breakdown]) => !cancelled && setState({ key, overview, breakdown, error: null }))
      .catch((error) => !cancelled && setState({ key, overview: null, breakdown: null, error }))
    return () => {
      cancelled = true
    }
  }, [key, rangeError])

  // Tên nhà cung cấp AI chỉ để gắn nhãn; lỗi thì bỏ qua
  useEffect(() => {
    let cancelled = false
    getScoringConfig()
      .then((c) => !cancelled && setModels(c.models))
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [])

  async function handleExport() {
    setExporting(true)
    setExportError(null)
    try {
      await exportAnalyticsCsv(range)
      showToast(
        'Đã xuất báo cáo CSV',
        `Số liệu từ ${range.from} đến ${range.to}${industry ? `, ngành ${industry}` : ''}.`,
      )
    } catch (err) {
      setExportError(apiErrorMessage(err, 'Không xuất được báo cáo. Vui lòng thử lại.'))
    } finally {
      setExporting(false)
    }
  }

  const loading = !rangeError && state.key !== key
  const { overview: o, breakdown: b } = state.key === key ? state : { overview: null, breakdown: null }
  const error = !rangeError && !loading ? state.error : null

  return (
    <div className="container page">
      <div className={styles.titleRow}>
        <div>
          <h1 className="page-title">Tổng quan hoạt động</h1>
          <p className="page-sub">Số liệu sử dụng hệ thống, chất lượng chấm điểm và mức gọi dịch vụ AI.</p>
        </div>
        <div className={styles.controls}>
          <label className={styles.industry}>
            <span className="visually-hidden">Lọc theo ngành</span>
            <select className="select" value={industry} onChange={(e) => setIndustry(e.target.value)}>
              <option value="">Mọi ngành</option>
              {INDUSTRIES.map((i) => (
                <option key={i.value} value={i.value}>
                  Ngành: {i.value}
                </option>
              ))}
            </select>
          </label>
          <div className={styles.segmented} role="group" aria-label="Khoảng thời gian">
            {RANGES.map((r) => (
              <button
                key={r.value}
                type="button"
                className={preset === r.value ? styles.segActive : undefined}
                aria-pressed={preset === r.value}
                onClick={() => setPreset(r.value)}
              >
                {r.value === 'custom' && <Icon name="clock" size={13} />}
                {r.label}
              </button>
            ))}
          </div>
          <button
            type="button"
            className={`btn btn-outline ${styles.export}`}
            onClick={handleExport}
            disabled={exporting || Boolean(rangeError)}
          >
            <Icon name="download" size={15} />
            {exporting ? 'Đang xuất...' : 'Xuất CSV'}
          </button>
        </div>
      </div>

      {preset === 'custom' && (
        <div className={`card ${styles.customRange}`}>
          <label className="field">
            <span className="label">Từ ngày</span>
            <input
              type="date"
              className="input"
              value={custom.from}
              max={custom.to || undefined}
              onChange={(e) => setCustom((c) => ({ ...c, from: e.target.value }))}
            />
          </label>
          <label className="field">
            <span className="label">Đến ngày</span>
            <input
              type="date"
              className="input"
              value={custom.to}
              min={custom.from || undefined}
              onChange={(e) => setCustom((c) => ({ ...c, to: e.target.value }))}
            />
          </label>
        </div>
      )}

      {rangeError && (
        <p className="alert" role="alert">
          {rangeError}
        </p>
      )}
      {exportError && (
        <p className="alert" role="alert">
          {exportError}
        </p>
      )}
      {error && (
        <div className={`alert ${styles.errorRow}`} role="alert">
          <span>{apiErrorMessage(error, 'Không tải được số liệu tổng quan.')}</span>
          <button type="button" className="btn btn-outline" onClick={() => setRetry((r) => r + 1)}>
            Thử lại
          </button>
        </div>
      )}

      <div className={`${styles.body} ${loading ? styles.stale : ''}`} aria-busy={loading}>
        <dl className={styles.stats}>
          <Stat
            label="Tổng người dùng"
            value={o ? nf.format(o.totalUsers) : '—'}
            unit="tài khoản"
            note={
              o
                ? `+${nf.format(o.newUsers)} tài khoản mới ${noun}${industry ? ' · không lọc theo ngành' : ''}`
                : ' '
            }
            positive={o?.newUsers > 0 && !industry}
          />
          <Stat
            label="Lượt luyện tập"
            value={o ? nf.format(o.totalSessions) : '—'}
            unit="phiên"
            note={o ? `${nf.format(o.scoredSessions)} chấm xong · ${nf.format(o.failedSessions)} lỗi` : ' '}
          />
          <Stat
            label="Điểm trung bình"
            value={o?.averageScore == null ? '—' : scoreFmt.format(o.averageScore)}
            unit="/ 100"
            note={`Các phiên đã chấm ${noun}`}
          />
          <Stat
            label="Lượt gọi API AI"
            value={o ? nf.format(o.aiApiCalls.stt + o.aiApiCalls.llm + o.aiApiCalls.tts) : '—'}
            unit="lượt"
            note={o ? `Chi phí ước tính ≈ ${usdFmt.format(o.estimatedCost ?? 0)}` : ' '}
          />
        </dl>

        <div className={styles.row}>
          <DailyChart daily={b?.daily} total={o?.totalSessions} noun={noun} />
          <AiCalls calls={o?.aiApiCalls} models={models} />
        </div>

        <div className={styles.row}>
          <CriteriaCard criteria={b?.criteria} />
          <ErrorsCard errors={b?.errors} failed={o?.failedSessions} total={o?.totalSessions} />
        </div>
      </div>

      <AdminUserActivity onToast={showToast} />

      <p className={styles.footNote}>
        <Icon name="info" size={14} />
        Quản trị viên chỉ xem số liệu luyện tập. Mật khẩu, token và nội dung bản ghi âm của người dùng không hiển thị ở
        trang này.
      </p>

      <Toast toast={toast} onDone={hideToast} />
    </div>
  )
}

function Stat({ label, value, unit, note, positive }) {
  return (
    <div className={`card ${styles.stat}`}>
      <dt className={styles.statLabel}>{label}</dt>
      <dd className={styles.statValue}>
        {value} <span className={styles.statUnit}>{unit}</span>
      </dd>
      <dd className={`${styles.statNote} ${positive ? styles.positive : ''}`}>{note}</dd>
    </div>
  )
}

// Cột theo ngày, một màu; ngày cao nhất đậm hơn. Ít ngày thì ghi số trên cột, nhiều ngày chỉ hiện khi rê chuột
function DailyChart({ daily, total, noun }) {
  const [hover, setHover] = useState(null)
  const days = daily ?? []
  const max = Math.max(1, ...days.map((d) => d.sessions))
  const peak = days.reduce((best, d, i) => (d.sessions > (days[best]?.sessions ?? -1) ? i : best), 0)
  const labelled = days.length <= 14
  const label = (d) => {
    const date = new Date(`${d.date}T00:00:00`)
    return days.length <= 7
      ? WEEKDAYS[date.getDay()]
      : `${String(date.getDate()).padStart(2, '0')}/${String(date.getMonth() + 1).padStart(2, '0')}`
  }
  // Nhiều ngày: chỉ ghi nhãn trục cách quãng để không chồng chữ
  const tickEvery = days.length <= 14 ? 1 : Math.ceil(days.length / 10)

  return (
    <section className={`card ${styles.chartCard}`} aria-labelledby="daily-title">
      <header className={styles.cardHead}>
        <h2 id="daily-title" className={styles.cardTitle}>
          Lượt luyện tập theo ngày
        </h2>
        {total != null && (
          <span className={styles.cardMeta}>
            {noun[0].toUpperCase() + noun.slice(1)} · {nf.format(total)} phiên
          </span>
        )}
      </header>
      {days.length === 0 ? (
        <p className={styles.muted}>Chưa có số liệu.</p>
      ) : (
        <>
          <div className={styles.bars} aria-hidden="true" onMouseLeave={() => setHover(null)}>
            {days.map((d, i) => (
              <div
                key={d.date}
                className={styles.barCol}
                onMouseEnter={() => setHover(i)}
                title={`${d.date}: ${nf.format(d.sessions)} phiên`}
              >
                {(labelled || hover === i) && d.sessions > 0 && (
                  <span className={`${styles.barValue} ${hover === i && !labelled ? styles.barTip : ''}`}>
                    {nf.format(d.sessions)}
                  </span>
                )}
                <span
                  className={`${styles.bar} ${i === peak && d.sessions > 0 ? styles.barPeak : ''} ${hover === i ? styles.barHover : ''}`}
                  style={{ height: `${(d.sessions / max) * 100}%` }}
                />
                <span className={styles.barLabel}>{i % tickEvery === 0 ? label(d) : ''}</span>
              </div>
            ))}
          </div>
          <table className="visually-hidden">
            <caption>Lượt luyện tập theo ngày</caption>
            <tbody>
              {days.map((d) => (
                <tr key={d.date}>
                  <th scope="row">{d.date}</th>
                  <td>{d.sessions}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </section>
  )
}

function AiCalls({ calls, models }) {
  const rows = [
    {
      key: 'stt',
      label: 'Nhận dạng giọng nói',
      tag: `STT${models ? ` · ${models.provider}` : ''}`,
      note: '1 lượt / phiên',
    },
    {
      key: 'llm',
      label: 'Chấm điểm nội dung',
      tag: `LLM${models ? ` · ${models.provider}` : ''}`,
      note: 'gồm cả lượt thử lại, chấm lại và kiểm lỗi kiến thức',
    },
    { key: 'tts', label: 'Đọc nhận xét', tag: 'TTS · FPT.AI', note: 'khi người dùng bấm nghe' },
  ]
  const max = Math.max(1, ...rows.map((r) => calls?.[r.key] ?? 0))
  return (
    <section className={`card ${styles.sideCard}`} aria-labelledby="ai-title">
      <h2 id="ai-title" className={styles.cardTitle}>
        Lượt gọi dịch vụ AI
      </h2>
      <ul className={styles.meterList}>
        {rows.map((r) => {
          const value = calls?.[r.key] ?? 0
          return (
            <li key={r.key}>
              <div className={styles.meterHead}>
                <span className={styles.meterLabel}>
                  {r.label} <span className="pill pill-gray">{r.tag}</span>
                </span>
                <span className={styles.meterValue}>{calls ? nf.format(value) : '—'}</span>
              </div>
              <div className={styles.track} aria-hidden="true">
                <span style={{ width: `${(value / max) * 100}%` }} />
              </div>
              {r.note && <span className={styles.meterNote}>{r.note}</span>}
            </li>
          )
        })}
      </ul>
      <p className={styles.small}>Chi phí là ước tính theo đơn giá nhà cung cấp, dùng để theo dõi ngân sách.</p>
    </section>
  )
}

function CriteriaCard({ criteria }) {
  return (
    <section className={`card ${styles.chartCard}`} aria-labelledby="criteria-title">
      <header className={styles.cardHead}>
        <h2 id="criteria-title" className={styles.cardTitle}>
          Điểm trung bình theo tiêu chí
        </h2>
        <span className="pill pill-indigo">{RUBRIC_VERSION} · thang 1–5</span>
      </header>
      <ul className={styles.criteria}>
        {(criteria ?? Object.keys(CRITERION_SCOPE).map((code) => ({ code, average: null }))).map((c) => {
          const low = c.average != null && c.average < LOW_CRITERION
          return (
            <li key={c.code} className={styles.criterion}>
              <span className={styles.criterionName}>
                {CRITERIA[c.code]?.longLabel ?? CRITERIA[c.code]?.label ?? c.code}
                <span className={styles.meterNote}>{CRITERION_SCOPE[c.code]}</span>
              </span>
              <span className={styles.track} aria-hidden="true">
                <span
                  className={low ? styles.trackLow : undefined}
                  style={{ width: `${c.average == null ? 0 : ((c.average - 1) / 4) * 100}%` }}
                />
              </span>
              <span className={`${styles.criterionValue} ${low ? styles.lowText : ''}`}>
                {c.average == null ? 'Chưa có' : `${scoreFmt.format(c.average)} / 5`}
              </span>
            </li>
          )
        })}
      </ul>
    </section>
  )
}

function ErrorsCard({ errors, failed, total }) {
  const rate = total > 0 && failed != null ? `${scoreFmt.format((failed / total) * 100)}%` : null
  return (
    <section className={`card ${styles.sideCard}`} aria-labelledby="errors-title">
      <header className={styles.cardHead}>
        <h2 id="errors-title" className={styles.cardTitle}>
          Phiên chấm lỗi
        </h2>
        {failed != null && (
          <span className={styles.errorTotal}>
            {nf.format(failed)}
            {rate && ` · ${rate}`}
          </span>
        )}
      </header>
      {errors && errors.length === 0 ? (
        <p className={styles.muted}>Không có phiên chấm lỗi trong khoảng này.</p>
      ) : (
        <ul className={styles.errorList}>
          {(errors ?? []).map((e) => (
            <li key={e.code}>
              <span>
                {ERROR_LABELS[e.code] ?? 'Lỗi khác'}
                <span className={styles.code}>{e.code}</span>
              </span>
              <strong>{nf.format(e.count)}</strong>
            </li>
          ))}
        </ul>
      )}
      <p className={styles.small}>
        Lỗi nhận dạng giọng nói và câu quá ngắn: người dùng cần ghi âm lại. Lỗi AI và khởi động lại: người dùng bấm
        Chấm lại.
      </p>
    </section>
  )
}
