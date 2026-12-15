import { useEffect, useState } from 'react'
import { getQuestionInsights } from '../api/adminQuestions'
import Icon from '../components/Icon'
import styles from './QuestionInsightsPanel.module.css'

const nf = new Intl.NumberFormat('en-US')
const LIMIT = 3
const OPEN_KEY = 'admin.questionInsights.open'

// Nhớ trạng thái thu gọn giữa các lần mở trang; storage bị chặn thì mặc định mở
function initialOpen() {
  try {
    return localStorage.getItem(OPEN_KEY) !== 'false'
  } catch {
    return true
  }
}
const scoreFmt = new Intl.NumberFormat('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 })

/**
 * Khối "Câu hỏi cần chú ý" trên trang Quản lý câu hỏi: luyện nhiều nhất, điểm TB thấp nhất, chấm lỗi nhiều nhất.
 * Bấm một câu để mở form Sửa (onOpen). Thu gọn được; reloadKey đổi thì tải lại. Lỗi tải chỉ ẩn khối, không chặn trang.
 * industry/position: lọc theo cùng ngành, vị trí đang chọn ở bảng để hai phần trên trang không lệch nhau.
 */
export default function QuestionInsightsPanel({ reloadKey, industry, position, onOpen }) {
  const [open, setOpen] = useState(initialOpen)
  const [data, setData] = useState(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let cancelled = false
    getQuestionInsights(LIMIT, { industry, position })
      .then((d) => {
        if (cancelled) return
        setData(d)
        setFailed(false)
      })
      .catch(() => !cancelled && setFailed(true))
    return () => {
      cancelled = true
    }
  }, [reloadKey, industry, position])

  if (failed) return null
  const scope = [industry, position].filter(Boolean).join(' · ')
  const empty = data && !data.mostPracticed.length && !data.lowestScore.length && !data.mostFailed.length

  return (
    <section className={`card ${styles.panel}`} aria-labelledby="insights-title">
      <button
        type="button"
        className={styles.toggle}
        aria-expanded={open}
        aria-controls="insights-body"
        onClick={() => {
          const next = !open
          setOpen(next)
          try {
            localStorage.setItem(OPEN_KEY, String(next))
          } catch {
            // bỏ qua: chỉ là ghi nhớ giao diện
          }
        }}
      >
        <h2 id="insights-title" className={styles.title}>
          Câu hỏi cần chú ý
          {scope && <span className={styles.scope}> · {scope}</span>}
        </h2>
        <Icon name={open ? 'chevronUp' : 'chevronDown'} size={16} />
      </button>
      {open && (
        <div id="insights-body">
          {!data && <p className={styles.muted}>Đang tải...</p>}
          {empty && (
            <p className={styles.muted}>
              {scope ? `Chưa có phiên luyện tập nào ở ${scope}.` : 'Chưa có phiên luyện tập nào để thống kê.'}
            </p>
          )}
          {data && !empty && (
            <div className={styles.grid}>
              <InsightList
                title="Luyện nhiều nhất"
                hint="Nên giữ chất lượng gợi ý và đáp án tham chiếu"
                items={data.mostPracticed}
                value={(q) => `${nf.format(q.practiceCount)} lượt`}
                onOpen={onOpen}
              />
              <InsightList
                title="Điểm TB thấp nhất"
                hint={`Câu có từ ${data.minScoredForLowest} phiên đã chấm; có thể quá khó hoặc diễn đạt chưa rõ`}
                items={data.lowestScore}
                value={(q) => (q.averageScore == null ? '—' : `${scoreFmt.format(q.averageScore)} / 100`)}
                tone="amber"
                onOpen={onOpen}
              />
              <InsightList
                title="Chấm lỗi nhiều nhất"
                hint="Xem lại câu hỏi hoặc đáp án tham chiếu nếu lỗi lặp lại"
                items={data.mostFailed}
                value={(q) => `${nf.format(q.failedCount)} lỗi`}
                tone="red"
                onOpen={onOpen}
              />
            </div>
          )}
        </div>
      )}
    </section>
  )
}

function InsightList({ title, hint, items, value, tone, onOpen }) {
  return (
    <div className={styles.list}>
      <h3 className={styles.listTitle}>{title}</h3>
      <p className={styles.hint}>{hint}</p>
      {items.length === 0 ? (
        <p className={styles.muted}>Chưa có câu nào.</p>
      ) : (
        <ol className={styles.items}>
          {items.map((q) => (
            <li key={q.id}>
              <button type="button" className={styles.item} onClick={() => onOpen(q)} title="Mở để sửa">
                <span className={styles.content}>
                  {q.content}
                  <span className={styles.meta}>
                    {q.industry} · {q.position}
                    {q.status === 'HIDDEN' ? ' · Đã ẩn' : ''}
                  </span>
                </span>
                <span className={`${styles.value} ${tone ? styles[tone] : ''}`}>{value(q)}</span>
              </button>
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}
