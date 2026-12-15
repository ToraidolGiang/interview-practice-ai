import { useEffect, useState } from 'react'
import { getScoringConfig } from '../api/adminScoring'
import Breadcrumb from '../components/Breadcrumb'
import Icon from '../components/Icon'
import { apiErrorMessage, CRITERIA, STRUCTURE_FRAMEWORK } from '../constants/scoring'
import { questionTypeLabel } from '../constants/taxonomy'
import styles from './AdminScoringConfigPage.module.css'

const COLUMNS = ['RELEVANCE', 'STRUCTURE', 'DEPTH', 'CORRECTNESS', 'DELIVERY']

function wpmText(band) {
  return band.ranges.map((r) => `${r.min}–${r.max}`).join(' hoặc ') + (band.score === 5 ? ' từ/phút' : '')
}

/** Cấu hình chấm điểm đang chạy (Figma "Admin - Cấu hình chấm điểm"): chỉ xem, số liệu lấy từ backend. */
export default function AdminScoringConfigPage() {
  const [state, setState] = useState({ data: null, error: null })
  const [retry, setRetry] = useState(0)

  useEffect(() => {
    let cancelled = false
    getScoringConfig()
      .then((data) => !cancelled && setState({ data, error: null }))
      .catch((error) => !cancelled && setState({ data: null, error }))
    return () => {
      cancelled = true
    }
  }, [retry])

  const c = state.data

  return (
    <div className="container page">
      <Breadcrumb items={[{ label: 'Tổng quan', to: '/admin' }]} current="Cấu hình chấm điểm" />
      <div className={styles.titleRow}>
        <h1 className="page-title">Cấu hình chấm điểm</h1>
        {c && <span className="pill pill-indigo">{c.versions.rubric} · chỉ xem</span>}
      </div>
      <p className="page-sub">Tiêu chí, trọng số và ngưỡng mà hệ thống đang dùng để chấm câu trả lời.</p>

      <p className={`alert alert-warn ${styles.notice}`}>
        <Icon name="info" size={14} />
        Trang này chỉ để xem. Muốn đổi trọng số hoặc ngưỡng, nhóm phát triển cập nhật cấu hình và tăng phiên bản
        rubric. Kết quả đã chấm giữ nguyên theo phiên bản cũ, không tính lại.
      </p>

      {state.error && (
        <div role="alert" className={`alert ${styles.errorRow}`}>
          <span>Không tải được cấu hình: {apiErrorMessage(state.error)}</span>
          <button type="button" className="btn btn-outline" onClick={() => setRetry((r) => r + 1)}>
            Thử lại
          </button>
        </div>
      )}
      {!c && !state.error && (
        <p className={styles.muted} role="status">
          Đang tải...
        </p>
      )}

      {c && (
        <>
          <section className={`card ${styles.card}`} aria-labelledby="weights-title">
            <h2 id="weights-title" className={styles.cardTitle}>
              Trọng số theo loại câu hỏi
            </h2>
            <p className={styles.cardSub}>
              Mỗi tiêu chí do AI chấm 1–5 kèm trích dẫn; tổng điểm 0–100 do hệ thống tính: trọng số × (điểm − 1) / 4.
            </p>
            <div className={styles.tableWrap}>
              <table className={styles.table}>
                <thead>
                  <tr>
                    <th scope="col">Loại câu hỏi</th>
                    {COLUMNS.map((code) => (
                      <th key={code} scope="col">
                        {CRITERIA[code].label}
                      </th>
                    ))}
                    <th scope="col">Khung cấu trúc</th>
                  </tr>
                </thead>
                <tbody>
                  {c.weights.map((row) => {
                    const framework = STRUCTURE_FRAMEWORK[row.questionType]
                    return (
                      <tr key={row.questionType}>
                        <th scope="row">
                          <span className="pill pill-gray">{questionTypeLabel(row.questionType)}</span>
                        </th>
                        {COLUMNS.map((code) => (
                          <td key={code} data-label={CRITERIA[code].label}>
                            {row.weights[code] == null ? '—' : `${row.weights[code]}%`}
                          </td>
                        ))}
                        <td data-label="Khung cấu trúc" className={styles.framework}>
                          {row.questionType === 'BEHAVIORAL' ? 'STAR: ' : ''}
                          {framework?.steps ?? '—'}
                          {row.questionType === 'TECHNICAL' ? ' (đối chiếu đáp án tham chiếu)' : ''}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </section>

          <div className={styles.grid3}>
            <section className={`card ${styles.card}`} aria-labelledby="wpm-title">
              <h2 id="wpm-title" className={styles.cardTitle}>
                Tốc độ nói (WPM)
              </h2>
              <p className={styles.cardSub}>Số từ trong transcript / thời lượng ghi âm (phút).</p>
              <ul className={styles.bands}>
                {c.wpmBands.map((b) => (
                  <li key={b.score}>
                    <span>{wpmText(b)}</span>
                    <strong>{b.score} điểm</strong>
                  </li>
                ))}
                <li>
                  <span>Ngoài các khoảng trên</span>
                  <strong>1 điểm</strong>
                </li>
              </ul>
            </section>

            <section className={`card ${styles.card}`} aria-labelledby="filler-rate-title">
              <h2 id="filler-rate-title" className={styles.cardTitle}>
                Tỷ lệ từ đệm
              </h2>
              <p className={styles.cardSub}>Số từ đệm trên 100 từ. Trình bày = 50% tốc độ + 50% từ đệm.</p>
              <ul className={styles.bands}>
                {c.fillerBands.map((b) => (
                  <li key={b.score}>
                    <span>≤ {b.maxRate} / 100 từ</span>
                    <strong>{b.score} điểm</strong>
                  </li>
                ))}
                <li>
                  <span>&gt; {c.fillerBands.at(-1)?.maxRate} / 100 từ</span>
                  <strong>1 điểm</strong>
                </li>
              </ul>
            </section>

            <section className={`card ${styles.card}`} aria-labelledby="filler-list-title">
              <div className={styles.titleInline}>
                <h2 id="filler-list-title" className={styles.cardTitle}>
                  Danh sách từ đệm
                </h2>
                <span className="pill pill-gray">{c.versions.fillerList}</span>
              </div>
              <p className={styles.chips}>
                {c.fillerTerms.map((t) => (
                  <span key={t} className="pill pill-amber">
                    {t}
                  </span>
                ))}
                <span className="pill pill-amber">lặp từ liền kề</span>
              </p>
              <p className="eyebrow">Không tính</p>
              <p className={styles.chips}>
                {c.notFillers.map((t) => (
                  <span key={t} className="pill pill-gray">
                    {t}
                  </span>
                ))}
              </p>
              <p className={styles.cardSub}>
                Đây là từ thông dụng trong tiếng Việt. Transcript phải được phiên âm nguyên văn để đếm đúng.
              </p>
            </section>
          </div>

          <div className={styles.grid2}>
            <section className={`card ${styles.card}`} aria-labelledby="rules-title">
              <h2 id="rules-title" className={styles.cardTitle}>
                Quy tắc đặc biệt
              </h2>
              <ul className={styles.rules}>
                <li>Câu trả lời dưới {c.rules.minWords} từ: không chấm, yêu cầu ghi âm lại.</li>
                <li>Lạc đề: tổng điểm tối đa {Number(c.rules.offTopicCap)}.</li>
                <li>
                  Tiêu chí từ {c.rules.minScoreRequiringQuote} điểm trở lên phải kèm trích dẫn có thật trong transcript;
                  trích dẫn sai bị hạ xuống {c.rules.downgradedScore} điểm.
                </li>
                <li>
                  Thiếu dữ liệu trình bày (dưới {c.rules.minWordsForDelivery} từ hoặc không có thời lượng): bỏ tiêu chí
                  Trình bày, chia lại trọng số cho các tiêu chí còn lại.
                </li>
                <li>Transcript có dấu hiệu yêu cầu đổi điểm: vẫn chấm theo nội dung thật, gắn cảnh báo và ghi nhật ký.</li>
              </ul>
            </section>

            <section className={`card ${styles.card}`} aria-labelledby="versions-title">
              <h2 id="versions-title" className={styles.cardTitle}>
                Phiên bản đang dùng
              </h2>
              <dl className={styles.versions}>
                <div>
                  <dt>Rubric</dt>
                  <dd>{c.versions.rubric}</dd>
                </div>
                <div>
                  <dt>Prompt chấm điểm</dt>
                  <dd>{c.versions.prompt}</dd>
                </div>
                <div>
                  <dt>Mô hình chấm điểm</dt>
                  <dd>
                    {c.models.provider} ({c.models.llm})
                  </dd>
                </div>
                <div>
                  <dt>Nhận dạng giọng nói</dt>
                  <dd>
                    {c.models.provider} ({c.models.stt})
                  </dd>
                </div>
                <div>
                  <dt>Đọc nhận xét</dt>
                  <dd>{c.models.tts}</dd>
                </div>
                <div>
                  <dt>Danh sách từ đệm</dt>
                  <dd>{c.versions.fillerList}</dd>
                </div>
              </dl>
              <p className={styles.cardSub}>Mỗi kết quả chấm lưu kèm các phiên bản này để truy vết.</p>
            </section>
          </div>
        </>
      )}
    </div>
  )
}
