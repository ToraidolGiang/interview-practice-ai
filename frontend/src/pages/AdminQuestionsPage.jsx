import { useCallback, useEffect, useMemo, useState } from 'react'
import { listAuditLogs } from '../api/adminAuditLogs'
import {
  bulkQuestions,
  createAdminQuestion,
  deleteAdminQuestion,
  exportQuestionsCsv,
  getAdminQuestionStats,
  listAdminQuestions,
  restoreAdminQuestion,
  updateAdminQuestion,
} from '../api/adminQuestions'
import Breadcrumb from '../components/Breadcrumb'
import ConfirmDialog from '../components/ConfirmDialog'
import Icon from '../components/Icon'
import Modal from '../components/Modal'
import Pagination from '../components/Pagination'
import QuestionPills from '../components/QuestionPills'
import Toast, { makeToast } from '../components/Toast'
import { apiErrorMessage } from '../constants/scoring'
import { INDUSTRIES, LEVELS, levelOf, QUESTION_TYPES, questionTypeLabel } from '../constants/taxonomy'
import styles from './AdminQuestionsPage.module.css'
import QuestionImportDialog from './QuestionImportDialog'
import QuestionInsightsPanel from './QuestionInsightsPanel'

const PAGE_SIZE = 20
const DEBOUNCE_MS = 400
const OUT_OF_TAXONOMY = ' (ngoài danh mục)'
const STATUS_OPTIONS = [
  { value: '', label: 'Tất cả' },
  { value: 'ACTIVE', label: 'Hiển thị' },
  { value: 'HIDDEN', label: 'Đã ẩn' },
]
// Mọi vị trí (bỏ trùng "Chung") khi chưa chọn ngành
const ALL_POSITIONS = [...new Set(INDUSTRIES.flatMap((i) => i.positions))]
// Trọng số rubric-v1.0 theo loại câu hỏi (khớp RubricConfig phía backend), hiện trong form để người soạn biết câu sẽ được chấm thế nào
const RUBRIC_HINT = {
  BEHAVIORAL: 'Liên quan 20% · Cấu trúc (STAR) 30% · Độ cụ thể 40% · Trình bày 10%',
  SITUATIONAL: 'Liên quan 25% · Cấu trúc 25% · Độ cụ thể 40% · Trình bày 10%',
  TECHNICAL: 'Liên quan 15% · Cấu trúc 15% · Độ cụ thể 25% · Đúng chuyên môn 35% · Trình bày 10%',
  INTRO: 'Liên quan 25% · Cấu trúc 30% · Độ cụ thể 35% · Trình bày 10%',
}
const EMPTY_FILTERS = { industry: '', position: '', level: '', questionType: '', status: '' }
const nf = new Intl.NumberFormat('en-US')
const scoreFmt = new Intl.NumberFormat('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 })
const dateFmt = new Intl.DateTimeFormat('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' })
const EMPTY_FORM = {
  content: '',
  industry: '',
  position: '',
  level: 'EASY',
  questionType: 'BEHAVIORAL',
  answerHint: '',
  referenceAnswer: '',
  status: 'ACTIVE',
}
const SAVED_TOAST = { title: 'Đã cập nhật ngân hàng câu hỏi', text: 'Thao tác đã được ghi vào Nhật ký thao tác.' }

// "Cập nhật 27/10/2026" / "Ẩn ngày 26/10/2026" / "Thêm 25/10/2026"
function rowDate(q) {
  if (q.status === 'HIDDEN' && q.updatedAt) return `Ẩn ngày ${dateFmt.format(new Date(q.updatedAt))}`
  if (q.updatedAt) return `Cập nhật ${dateFmt.format(new Date(q.updatedAt))}`
  return q.createdAt ? `Thêm ${dateFmt.format(new Date(q.createdAt))}` : null
}

// Lỗi ghi (POST/PUT/DELETE) -> câu tiếng Việt rõ ràng; 400 có fieldErrors thì hiện dưới trường
function writeErrorMessage(err) {
  if (err.status === 404) return 'Câu hỏi không còn tồn tại (có thể đã bị xoá). Danh sách sẽ được tải lại.'
  if (err.status === 400 && err.fieldErrors.length > 0) return 'Vui lòng kiểm tra lại các trường được đánh dấu.'
  return apiErrorMessage(err)
}

export default function AdminQuestionsPage() {
  const [filters, setFilters] = useState(EMPTY_FILTERS)
  const [keywordInput, setKeywordInput] = useState('')
  const [keyword, setKeyword] = useState('')
  const [page, setPage] = useState(0)
  const [reloadKey, setReloadKey] = useState(0)
  const [result, setResult] = useState({ key: null, data: null, error: null })
  const [stats, setStats] = useState(null)
  const [form, setForm] = useState(null) // null = đóng; { question } = sửa, { question: null } = thêm
  const [pending, setPending] = useState(null) // { question, mode: 'hide' | 'delete' }
  const [toast, setToast] = useState(null)
  const [actionError, setActionError] = useState(null)
  const [restoringId, setRestoringId] = useState(null)
  const [importing, setImporting] = useState(false)
  const [exporting, setExporting] = useState(false)
  // Chọn nhiều câu trên trang hiện tại; đổi trang hoặc bộ lọc thì bỏ chọn (listKey khác)
  const [selection, setSelection] = useState({ listKey: null, ids: [] })
  const [bulkAction, setBulkAction] = useState(null) // 'HIDE' | 'RESTORE' | 'DELETE'
  const hideToast = useCallback(() => setToast(null), [])

  const listKey = `${JSON.stringify(filters)}|${keyword}|${page}`
  const key = `${listKey}|${reloadKey}`
  const selectedIds = selection.listKey === listKey ? selection.ids : []

  useEffect(() => {
    const timer = setTimeout(() => {
      // Không gọi setPage trong updater của setKeyword: updater phải thuần (StrictMode gọi hai lần)
      const next = keywordInput.trim()
      if (next === keyword) return
      setKeyword(next)
      setPage(0)
    }, DEBOUNCE_MS)
    return () => clearTimeout(timer)
  }, [keywordInput, keyword])

  useEffect(() => {
    let cancelled = false
    listAdminQuestions({ ...filters, keyword, page, size: PAGE_SIZE })
      .then((data) => {
        if (cancelled) return
        // Sau khi xoá hết trang cuối: lùi đúng một trang
        if (data.content.length === 0 && page > 0) setPage(page - 1)
        else setResult({ key, data, error: null })
      })
      .catch((error) => !cancelled && setResult({ key, data: null, error }))
    return () => {
      cancelled = true
    }
  }, [filters, keyword, page, key])

  useEffect(() => {
    let cancelled = false
    getAdminQuestionStats()
      .then((s) => !cancelled && setStats(s))
      .catch(() => !cancelled && setStats(null))
    return () => {
      cancelled = true
    }
  }, [reloadKey])

  const loading = result.key !== key
  const data = result.data
  const total = data?.totalElements ?? 0
  const filtered = keyword || Object.values(filters).some(Boolean)

  function setFilter(field, value) {
    setFilters((f) => ({ ...f, [field]: value, ...(field === 'industry' ? { position: '' } : {}) }))
    setPage(0)
  }

  function clearFilters() {
    setFilters(EMPTY_FILTERS)
    setKeywordInput('')
    setKeyword('')
    setPage(0)
  }

  function reload() {
    setReloadKey((k) => k + 1)
  }

  function toggleSelect(id) {
    setSelection(() => ({
      listKey,
      ids: selectedIds.includes(id) ? selectedIds.filter((x) => x !== id) : [...selectedIds, id],
    }))
  }

  function toggleSelectPage(ids) {
    const all = ids.length > 0 && ids.every((id) => selectedIds.includes(id))
    setSelection({ listKey, ids: all ? [] : ids })
  }

  async function exportCsv() {
    setExporting(true)
    setActionError(null)
    try {
      await exportQuestionsCsv({ ...filters, keyword })
    } catch (err) {
      setActionError(apiErrorMessage(err, 'Không xuất được CSV. Vui lòng thử lại.'))
    } finally {
      setExporting(false)
    }
  }

  function saved() {
    setForm(null)
    setPending(null)
    setToast(makeToast(SAVED_TOAST.title, SAVED_TOAST.text))
    reload()
  }

  // Không cần hộp xác nhận: thao tác không phá dữ liệu và ẩn lại được
  async function restore(question) {
    if (restoringId !== null) return
    setActionError(null)
    setRestoringId(question.id)
    try {
      await restoreAdminQuestion(question.id)
      setToast(makeToast(SAVED_TOAST.title, SAVED_TOAST.text))
    } catch (err) {
      setActionError(writeErrorMessage(err))
    } finally {
      setRestoringId(null)
      reload()
    }
  }

  const positions = filters.industry
    ? (INDUSTRIES.find((i) => i.value === filters.industry)?.positions ?? [])
    : ALL_POSITIONS

  return (
    <div className="container page">
      <Breadcrumb items={[{ label: 'Tổng quan', to: '/admin' }]} current="Quản lý câu hỏi" />
      <div className={styles.titleRow}>
        <div>
          <h1 className="page-title">Quản lý câu hỏi</h1>
          {stats && (
            <p className={styles.chips}>
              <span className="pill pill-gray">Tổng {nf.format(stats.total)} câu</span>
              <span className="pill pill-green">Đang hiển thị {nf.format(stats.active)}</span>
              <span className="pill pill-amber">Đã ẩn {nf.format(stats.hidden)}</span>
            </p>
          )}
        </div>
        <div className={styles.titleActions}>
          <button type="button" className="btn btn-outline" onClick={exportCsv} disabled={exporting}>
            <Icon name="download" size={14} />
            {exporting ? 'Đang xuất...' : 'Xuất CSV'}
          </button>
          <button
            type="button"
            className="btn btn-outline"
            onClick={() => {
              setActionError(null)
              setImporting(true)
            }}
          >
            <Icon name="download" size={14} className={styles.uploadIcon} />
            Nhập CSV
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => {
              setActionError(null)
              setForm({ question: null })
            }}
          >
            <Icon name="plus" size={14} />
            Thêm câu hỏi
          </button>
        </div>
      </div>

      {actionError && (
        <p role="alert" className={`alert ${styles.alert}`}>
          {actionError}
        </p>
      )}

      <section className={`card ${styles.filters} ${styles.filtersWide}`} aria-label="Bộ lọc câu hỏi">
        <label className="field">
          <span className={styles.label}>Tìm kiếm</span>
          <span className={styles.searchBox}>
            <Icon name="search" size={14} />
            <input
              type="search"
              className="input"
              maxLength={200}
              value={keywordInput}
              onChange={(e) => setKeywordInput(e.target.value)}
              placeholder="Nội dung câu hỏi..."
            />
          </span>
        </label>
        <FilterSelect label="Ngành" value={filters.industry} onChange={(v) => setFilter('industry', v)}>
          {INDUSTRIES.map((i) => (
            <option key={i.value} value={i.value}>
              {i.value}
            </option>
          ))}
        </FilterSelect>
        <FilterSelect label="Vị trí" value={filters.position} onChange={(v) => setFilter('position', v)}>
          {positions.map((p) => (
            <option key={p} value={p}>
              {p}
            </option>
          ))}
        </FilterSelect>
        <FilterSelect label="Độ khó" value={filters.level} onChange={(v) => setFilter('level', v)}>
          {LEVELS.map((l) => (
            <option key={l.value} value={l.value}>
              {l.label}
            </option>
          ))}
        </FilterSelect>
        <FilterSelect label="Loại câu hỏi" value={filters.questionType} onChange={(v) => setFilter('questionType', v)}>
          {QUESTION_TYPES.map((t) => (
            <option key={t.value} value={t.value}>
              {t.label}
            </option>
          ))}
        </FilterSelect>
        <FilterSelect label="Trạng thái" value={filters.status} onChange={(v) => setFilter('status', v)}>
          {STATUS_OPTIONS.filter((o) => o.value).map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </FilterSelect>
        <button type="button" className={`${styles.link} ${styles.clear}`} onClick={clearFilters} disabled={!filtered}>
          Xoá lọc
        </button>
      </section>

      <QuestionInsightsPanel
        reloadKey={reloadKey}
        industry={filters.industry}
        position={filters.position}
        onOpen={(q) => {
          setActionError(null)
          setForm({ question: q })
        }}
      />

      {result.error && !loading && (
        <div role="alert" className={`alert ${styles.alert} ${styles.errorRow}`}>
          <span>Không tải được danh sách câu hỏi: {apiErrorMessage(result.error)}</span>
          <button type="button" className="btn btn-outline" onClick={reload}>
            Thử lại
          </button>
        </div>
      )}

      {loading && !data && (
        <p className={styles.state} role="status">
          Đang tải...
        </p>
      )}

      {data && data.content.length === 0 && (
        <section className={`card ${styles.empty}`}>
          <h3>Không có câu hỏi nào</h3>
          <p>{filtered ? 'Thử đổi từ khoá hoặc bỏ bớt bộ lọc.' : 'Ngân hàng chưa có câu hỏi. Hãy thêm câu hỏi đầu tiên.'}</p>
        </section>
      )}

      {data && data.content.length > 0 && (
        <section className={`card ${styles.tableCard}`}>
          {selectedIds.length > 0 && (
            <div className={styles.bulkBar} role="region" aria-label="Thao tác với câu đã chọn">
              <strong>Đã chọn {selectedIds.length} câu</strong>
              <button type="button" className="btn btn-outline btn-sm" onClick={() => setBulkAction('HIDE')}>
                Ẩn
              </button>
              <button type="button" className="btn btn-outline btn-sm" onClick={() => setBulkAction('RESTORE')}>
                Hiện lại
              </button>
              <button type="button" className={`btn btn-outline btn-sm ${styles.dangerOutline}`} onClick={() => setBulkAction('DELETE')}>
                Xoá
              </button>
              <button type="button" className={styles.link} onClick={() => setSelection({ listKey, ids: [] })}>
                Bỏ chọn
              </button>
            </div>
          )}
          <div className={`${styles.tableWrap} ${loading ? styles.loading : ''}`}>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th scope="col" className={styles.checkCell}>
                    <input
                      type="checkbox"
                      aria-label="Chọn tất cả câu trên trang này"
                      checked={data.content.length > 0 && data.content.every((q) => selectedIds.includes(q.id))}
                      onChange={() => toggleSelectPage(data.content.map((q) => q.id))}
                    />
                  </th>
                  <th scope="col">Nội dung câu hỏi</th>
                  <th scope="col">Ngành · Vị trí</th>
                  <th scope="col">Loại</th>
                  <th scope="col">Độ khó</th>
                  <th scope="col">Trạng thái</th>
                  <th scope="col">Lượt luyện</th>
                  <th scope="col">Điểm TB</th>
                  <th scope="col" className={styles.actionsHead}>
                    Thao tác
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.content.map((q) => (
                  <QuestionRow
                    key={q.id}
                    question={q}
                    selected={selectedIds.includes(q.id)}
                    onToggle={() => toggleSelect(q.id)}
                    restoring={restoringId === q.id}
                    restoreDisabled={restoringId !== null}
                    onEdit={() => {
                      setActionError(null)
                      setForm({ question: q })
                    }}
                    onRemove={() => {
                      setActionError(null)
                      setPending({ question: q, mode: q.practiceCount > 0 ? 'hide' : 'delete' })
                    }}
                    onRestore={() => restore(q)}
                  />
                ))}
              </tbody>
            </table>
          </div>
          <div className={styles.pagination}>
            <Pagination
              page={data.page ?? page}
              totalPages={data.totalPages ?? 0}
              onChange={setPage}
              summary={`Hiển thị ${(data.page ?? 0) * PAGE_SIZE + 1}–${Math.min(total, ((data.page ?? 0) + 1) * PAGE_SIZE)} trên ${nf.format(total)} câu hỏi`}
            />
          </div>
        </section>
      )}

      <p className={styles.footNote}>
        <Icon name="info" size={14} />
        Câu hỏi đã được dùng trong lịch sử luyện tập chỉ có thể Ẩn, không xoá vĩnh viễn, để giữ nguyên kết quả cũ. Chỉ câu
        hỏi chưa có lượt luyện mới xoá được. Mọi thao tác đều được ghi vào Nhật ký thao tác.
      </p>

      {bulkAction && (
        <BulkDialog
          action={bulkAction}
          ids={selectedIds}
          onCancel={() => setBulkAction(null)}
          onDone={(r) => {
            setBulkAction(null)
            setSelection({ listKey, ids: [] })
            const parts = [
              r.hidden && `ẩn ${r.hidden}`,
              r.restored && `hiện lại ${r.restored}`,
              r.deleted && `xoá vĩnh viễn ${r.deleted}`,
              r.unchanged && `${r.unchanged} câu không đổi`,
              r.notFound && `${r.notFound} câu không còn`,
            ].filter(Boolean)
            setToast(makeToast(`Đã xử lý ${bulkTotal(r)} câu hỏi`, `${parts.join(', ')}. Đã ghi vào Nhật ký thao tác.`))
            reload()
          }}
        />
      )}

      {form && (
        <QuestionForm
          key={form.question?.id ?? (form.copyOf ? `copy-${form.copyOf.id}` : 'new')}
          question={form.question}
          copyOf={form.copyOf}
          onDuplicate={(q) => setForm({ question: null, copyOf: q })}
          onCancel={() => setForm(null)}
          onSaved={saved}
          onGone={() => {
            setForm(null)
            setActionError(writeErrorMessage({ status: 404, fieldErrors: [] }))
            reload()
          }}
        />
      )}

      {pending && (
        <RemoveDialog
          pending={pending}
          onCancel={() => setPending(null)}
          onDone={saved}
          onGone={() => {
            setPending(null)
            setActionError(writeErrorMessage({ status: 404, fieldErrors: [] }))
            reload()
          }}
        />
      )}

      {importing && (
        <QuestionImportDialog
          onClose={() => setImporting(false)}
          onImported={(count, skipped) => {
            setImporting(false)
            setToast(
              makeToast(
                `Đã nhập ${nf.format(count)} câu hỏi`,
                skipped > 0
                  ? `Bỏ qua ${nf.format(skipped)} dòng lỗi. Thao tác đã được ghi vào Nhật ký thao tác.`
                  : 'Thao tác đã được ghi vào Nhật ký thao tác.',
              ),
            )
            reload()
          }}
        />
      )}

      <Toast toast={toast} onDone={hideToast} />
    </div>
  )
}

function FilterSelect({ label, value, onChange, children }) {
  return (
    <label className="field">
      <span className={styles.label}>{label}</span>
      <select className="select" value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">Tất cả</option>
        {children}
      </select>
    </label>
  )
}

function QuestionRow({ question: q, selected, onToggle, restoring, restoreDisabled, onEdit, onRemove, onRestore }) {
  const hidden = q.status === 'HIDDEN'
  const level = levelOf(q.level)
  const date = rowDate(q)
  return (
    <tr className={`${hidden ? styles.rowHidden : ''} ${selected ? styles.rowSelected : ''}`}>
      <td className={styles.checkCell}>
        <input type="checkbox" aria-label={`Chọn câu: ${q.content.slice(0, 60)}`} checked={selected} onChange={onToggle} />
      </td>
      <td data-label="Câu hỏi" className={styles.contentCell}>
        <span className={`${styles.contentText} ${styles.clamp}`} title={q.content}>
          {q.content}
        </span>
        {date && <span className={styles.meta}>{date}</span>}
      </td>
      <td data-label="Ngành · Vị trí">
        <span className={styles.industry}>{q.industry}</span>
        <span className={styles.meta}>{q.position}</span>
      </td>
      <td data-label="Loại">
        <span className="pill pill-gray">{questionTypeLabel(q.questionType)}</span>
      </td>
      <td data-label="Độ khó">
        <span className={`pill ${level?.pill ?? 'pill-gray'}`}>{level?.label ?? q.level}</span>
      </td>
      <td data-label="Trạng thái">
        {hidden ? (
          <span className="pill pill-amber pill-dot">Đã ẩn</span>
        ) : (
          <span className="pill pill-green pill-dot">Hiển thị</span>
        )}
      </td>
      <td data-label="Lượt luyện" className={styles.count}>
        {nf.format(q.practiceCount ?? 0)}
        {q.failedCount > 0 && <span className={styles.failed}>{nf.format(q.failedCount)} lỗi</span>}
      </td>
      <td data-label="Điểm TB" className={styles.count}>
        {q.averageScore == null ? '—' : scoreFmt.format(q.averageScore)}
      </td>
      <td className={styles.actions}>
        <button type="button" className={styles.link} onClick={onEdit}>
          Sửa
        </button>
        {hidden ? (
          <button
            type="button"
            className={`${styles.link} ${styles.linkGreen}`}
            disabled={restoreDisabled}
            aria-busy={restoring}
            onClick={onRestore}
          >
            {restoring ? 'Đang bật...' : 'Hiện lại'}
          </button>
        ) : q.practiceCount > 0 ? (
          <button type="button" className={`${styles.link} ${styles.linkAmber}`} onClick={onRemove}>
            Ẩn
          </button>
        ) : (
          <button type="button" className={`${styles.link} ${styles.linkDanger}`} onClick={onRemove}>
            Xoá
          </button>
        )}
      </td>
    </tr>
  )
}

function RemoveDialog({ pending, onCancel, onDone, onGone }) {
  const { question, mode } = pending
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const hiding = mode === 'hide'

  async function confirm() {
    if (busy) return
    setBusy(true)
    setError(null)
    try {
      // Backend tự quyết: đã có phiên thì ẩn, chưa có thì xoá hẳn (kể cả khi vừa có phiên mới sau lúc tải trang)
      await deleteAdminQuestion(question.id)
      onDone()
    } catch (err) {
      if (err.status === 404) onGone()
      else {
        setError(writeErrorMessage(err))
        setBusy(false)
      }
    }
  }

  return (
    <ConfirmDialog
      icon={hiding ? 'warn' : 'danger'}
      title={hiding ? 'Ẩn câu hỏi này?' : 'Xoá vĩnh viễn câu hỏi?'}
      quote={question.content}
      message={
        hiding
          ? `Câu hỏi đã được dùng trong ${nf.format(question.practiceCount)} phiên luyện tập nên không thể xoá vĩnh viễn. Sau khi ẩn, ứng viên sẽ không thấy câu hỏi này nữa, còn lịch sử và kết quả cũ vẫn giữ nguyên. Bạn có thể hiện lại bất cứ lúc nào.`
          : 'Câu hỏi này chưa có lượt luyện nào nên có thể xoá vĩnh viễn. Thao tác không hoàn tác được và sẽ được ghi vào Nhật ký thao tác.'
      }
      confirmLabel={hiding ? 'Ẩn câu hỏi' : 'Xoá vĩnh viễn'}
      busy={busy}
      error={error}
      onConfirm={confirm}
      onCancel={onCancel}
    />
  )
}

function toFormValues(question) {
  if (!question) return EMPTY_FORM
  return {
    content: question.content,
    industry: question.industry,
    position: question.position,
    level: question.level,
    questionType: question.questionType,
    answerHint: question.answerHint ?? '',
    referenceAnswer: question.referenceAnswer ?? '',
    status: question.status,
  }
}

function QuestionForm({ question, copyOf, onDuplicate, onCancel, onSaved, onGone }) {
  const editing = question !== null
  // Nhân bản: giữ mọi trường của câu gốc, để Hiển thị; người soạn sửa nội dung hoặc vị trí trước khi lưu
  const initial = useMemo(
    () => (copyOf ? { ...toFormValues(copyOf), status: 'ACTIVE' } : toFormValues(question)),
    [question, copyOf],
  )
  const [showPreview, setShowPreview] = useState(false)
  const [values, setValues] = useState(initial)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)
  const [fieldErrors, setFieldErrors] = useState({})

  const industryKnown = INDUSTRIES.some((i) => i.value === values.industry)
  const positions = INDUSTRIES.find((i) => i.value === values.industry)?.positions ?? []
  // Câu cũ ngoài taxonomy: giữ giá trị hiện có bằng option tạm để không bị mất khi chưa sửa
  const positionKnown = positions.includes(values.position)
  const isTechnical = values.questionType === 'TECHNICAL'
  const typeLabel = QUESTION_TYPES.find((t) => t.value === values.questionType)?.label

  function set(field, value) {
    setValues((v) => ({ ...v, [field]: value }))
    setFieldErrors((e) => ({ ...e, [field]: undefined }))
  }

  // Kiểm tra trước khi gửi những gì Figma đánh dấu bắt buộc mà backend để tuỳ chọn (đáp án tham chiếu của câu Kỹ thuật)
  function localErrors() {
    const errors = {}
    if (!values.content.trim()) errors.content = 'Nội dung câu hỏi không được để trống'
    if (!values.industry) errors.industry = 'Chọn ngành'
    if (!values.position) errors.position = 'Chọn vị trí'
    if (isTechnical && !values.referenceAnswer.trim())
      errors.referenceAnswer = 'Câu Kỹ thuật cần đáp án tham chiếu để chấm tiêu chí Đúng chuyên môn'
    return errors
  }

  async function submit(e) {
    e.preventDefault()
    if (submitting) return
    const errors = localErrors()
    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors)
      setError(null)
      return
    }
    setSubmitting(true)
    setError(null)
    setFieldErrors({})
    const body = {
      content: values.content.trim(),
      industry: values.industry,
      position: values.position,
      level: values.level,
      questionType: values.questionType,
      answerHint: values.answerHint.trim(),
      ...(isTechnical ? { referenceAnswer: values.referenceAnswer.trim() } : {}),
      status: values.status,
    }
    try {
      if (editing) await updateAdminQuestion(question.id, body)
      else await createAdminQuestion(body)
      onSaved()
    } catch (err) {
      if (err.status === 404) {
        onGone()
        return
      }
      if (err.status === 409 && err.code === 'DUPLICATE_QUESTION') {
        setFieldErrors({
          content: `Đã có câu hỏi trùng 100% nội dung ở vị trí ${values.position}. Hãy sửa lại nội dung hoặc chọn vị trí khác.`,
        })
      } else {
        setError(writeErrorMessage(err))
        setFieldErrors(Object.fromEntries((err.fieldErrors ?? []).map((f) => [f.field, f.message])))
      }
      setSubmitting(false)
    }
  }

  const subtitle = editing
    ? `Đã dùng trong ${nf.format(question.practiceCount ?? 0)} phiên. Sửa nội dung không làm thay đổi các kết quả đã chấm.`
    : copyOf
      ? 'Bản sao của câu đã chọn. Sửa nội dung hoặc chọn vị trí khác trước khi lưu, câu trùng sẽ bị chặn.'
      : 'Các trường có dấu * là bắt buộc.'

  return (
    <Modal
      title={editing ? 'Sửa câu hỏi' : copyOf ? 'Nhân bản câu hỏi' : 'Thêm câu hỏi mới'}
      subtitle={subtitle}
      busy={submitting}
      onClose={onCancel}
    >
      <form className={styles.form} onSubmit={submit} noValidate>
        {error && (
          <p role="alert" className="alert">
            {error}
          </p>
        )}

        <FormField
          label="Nội dung câu hỏi *"
          error={fieldErrors.content}
          hint="Khi lưu, hệ thống kiểm tra trùng nội dung với câu hỏi cùng vị trí."
        >
          {(p) => (
            <textarea
              {...p}
              className="textarea"
              rows={3}
              value={values.content}
              onChange={(e) => set('content', e.target.value)}
              required
            />
          )}
        </FormField>

        <div className={styles.formGrid}>
          <FormField label="Ngành *" error={fieldErrors.industry}>
            {(p) => (
              <select
                {...p}
                className="select"
                value={values.industry}
                onChange={(e) => {
                  set('industry', e.target.value)
                  set('position', '')
                }}
                required
              >
                <option value="">Chọn ngành</option>
                {!industryKnown && values.industry && (
                  <option value={values.industry}>{values.industry + OUT_OF_TAXONOMY}</option>
                )}
                {INDUSTRIES.map((i) => (
                  <option key={i.value} value={i.value}>
                    {i.value}
                  </option>
                ))}
              </select>
            )}
          </FormField>
          <FormField label="Vị trí *" error={fieldErrors.position}>
            {(p) => (
              <select
                {...p}
                className="select"
                value={values.position}
                onChange={(e) => set('position', e.target.value)}
                disabled={!values.industry}
                required
              >
                <option value="">Chọn vị trí</option>
                {!positionKnown && values.position && (
                  <option value={values.position}>{values.position + OUT_OF_TAXONOMY}</option>
                )}
                {positions.map((pos) => (
                  <option key={pos} value={pos}>
                    {pos}
                  </option>
                ))}
              </select>
            )}
          </FormField>
          <FormField label="Độ khó *" error={fieldErrors.level}>
            {(p) => (
              <select {...p} className="select" value={values.level} onChange={(e) => set('level', e.target.value)}>
                {LEVELS.map((l) => (
                  <option key={l.value} value={l.value}>
                    {l.label}
                  </option>
                ))}
              </select>
            )}
          </FormField>
          <FormField label="Loại câu hỏi *" error={fieldErrors.questionType}>
            {(p) => (
              <select
                {...p}
                className="select"
                value={values.questionType}
                onChange={(e) => set('questionType', e.target.value)}
              >
                {QUESTION_TYPES.map((t) => (
                  <option key={t.value} value={t.value}>
                    {t.label}
                  </option>
                ))}
              </select>
            )}
          </FormField>
        </div>

        <p className={styles.rubricHint}>
          <Icon name="info" size={14} />
          <span>
            Câu {typeLabel} được chấm: {RUBRIC_HINT[values.questionType]} (rubric-v1.0).
          </span>
        </p>

        <FormField label="Gợi ý trả lời (hiển thị cho ứng viên)" error={fieldErrors.answerHint}>
          {(p) => (
            <textarea
              {...p}
              className="textarea"
              rows={2}
              value={values.answerHint}
              onChange={(e) => set('answerHint', e.target.value)}
            />
          )}
        </FormField>

        {isTechnical && (
          <FormField
            label="Đáp án tham chiếu *"
            error={fieldErrors.referenceAnswer}
            hint="Bắt buộc với câu Kỹ thuật. Chỉ dùng để AI chấm tiêu chí Đúng chuyên môn, ứng viên không xem được."
          >
            {(p) => (
              <textarea
                {...p}
                className="textarea"
                rows={4}
                value={values.referenceAnswer}
                onChange={(e) => set('referenceAnswer', e.target.value)}
              />
            )}
          </FormField>
        )}

        <fieldset className={styles.radioGroup}>
          <legend className="label">Trạng thái</legend>
          <label className={styles.radio}>
            <input
              type="radio"
              name="question-status"
              value="ACTIVE"
              checked={values.status === 'ACTIVE'}
              onChange={() => set('status', 'ACTIVE')}
            />
            Hiển thị cho ứng viên
          </label>
          <label className={styles.radio}>
            <input
              type="radio"
              name="question-status"
              value="HIDDEN"
              checked={values.status === 'HIDDEN'}
              onChange={() => set('status', 'HIDDEN')}
            />
            Ẩn
          </label>
        </fieldset>

        <div className={styles.formExtras}>
          <button type="button" className={styles.link} onClick={() => setShowPreview((v) => !v)} aria-expanded={showPreview}>
            {showPreview ? 'Ẩn xem trước' : 'Xem trước như ứng viên'}
          </button>
          {editing && (
            <button type="button" className={styles.link} onClick={() => onDuplicate(question)} disabled={submitting}>
              Nhân bản thành câu mới
            </button>
          )}
        </div>
        {showPreview && <CandidatePreview values={values} />}
        {editing && <QuestionHistory questionId={question.id} />}

        <div className={styles.formActions}>
          <button type="button" className="btn btn-outline" onClick={onCancel} disabled={submitting}>
            Huỷ
          </button>
          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? 'Đang lưu...' : editing ? 'Lưu thay đổi' : 'Lưu câu hỏi'}
          </button>
        </div>
      </form>
    </Modal>
  )
}

// children là hàm nhận props a11y (id, aria-invalid, aria-describedby) để gắn lỗi/gợi ý đúng trường
function FormField({ label, error, hint, children }) {
  const [uid] = useState(() => `qf-${Math.random().toString(36).slice(2, 9)}`)
  const describedBy = [error && `${uid}-err`, hint && !error && `${uid}-hint`].filter(Boolean).join(' ')
  const props = {
    id: uid,
    'aria-invalid': error ? true : undefined,
    'aria-describedby': describedBy || undefined,
  }
  return (
    <div className="field">
      <label className="label" htmlFor={uid}>
        {label}
      </label>
      {children(props)}
      {error ? (
        <span id={`${uid}-err`} className="field-error">
          {error}
        </span>
      ) : (
        hint && (
          <span id={`${uid}-hint`} className={styles.hint}>
            {hint}
          </span>
        )
      )}
    </div>
  )
}

function bulkTotal(r) {
  return r.hidden + r.restored + r.deleted + r.unchanged + r.notFound
}

const BULK_TEXT = {
  HIDE: {
    title: 'Ẩn các câu đã chọn?',
    message: 'Ứng viên sẽ không thấy các câu này nữa; lịch sử và kết quả cũ giữ nguyên. Có thể hiện lại bất cứ lúc nào.',
    confirm: 'Ẩn',
    tone: 'warn',
  },
  RESTORE: {
    title: 'Hiện lại các câu đã chọn?',
    message: 'Các câu đang ẩn sẽ hiện lại trong danh sách luyện tập; câu đang hiển thị giữ nguyên.',
    confirm: 'Hiện lại',
  },
  DELETE: {
    title: 'Xoá các câu đã chọn?',
    message:
      'Câu chưa có lượt luyện bị xoá vĩnh viễn, không hoàn tác được. Câu đã có lượt luyện chỉ bị ẩn để giữ kết quả cũ.',
    confirm: 'Xoá',
    tone: 'danger',
  },
}

function BulkDialog({ action, ids, onCancel, onDone }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const text = BULK_TEXT[action]

  async function confirm() {
    if (busy) return
    setBusy(true)
    setError(null)
    try {
      onDone(await bulkQuestions(action, ids))
    } catch (err) {
      setError(writeErrorMessage(err))
      setBusy(false)
    }
  }

  return (
    <ConfirmDialog
      icon={text.tone}
      title={text.title}
      quote={`${ids.length} câu hỏi`}
      message={text.message}
      confirmLabel={`${text.confirm} ${ids.length} câu`}
      confirmTone={text.tone ? 'danger' : 'primary'}
      busy={busy}
      error={error}
      onConfirm={confirm}
      onCancel={onCancel}
    />
  )
}

// Thẻ câu hỏi như ứng viên thấy ở Ngân hàng câu hỏi (không có đáp án tham chiếu)
function CandidatePreview({ values }) {
  return (
    <div className={styles.preview} aria-label="Xem trước như ứng viên">
      <p className="eyebrow">Ứng viên sẽ thấy</p>
      <QuestionPills question={values} />
      <p className={styles.previewTitle}>{values.content.trim() || '(Chưa nhập nội dung)'}</p>
      {values.answerHint.trim() && (
        <p className={styles.previewHint}>
          <strong>Gợi ý:</strong> {values.answerHint.trim()}
        </p>
      )}
      {values.status === 'HIDDEN' && <p className={styles.previewHidden}>Câu đang Ẩn: ứng viên sẽ không thấy câu này.</p>}
    </div>
  )
}

const HISTORY_LABELS = {
  CREATE: 'Thêm',
  UPDATE: 'Sửa',
  HIDE: 'Ẩn',
  RESTORE: 'Hiện lại',
  DELETE: 'Xoá',
}
const historyTime = new Intl.DateTimeFormat('vi-VN', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
  hour12: false,
})

// Lịch sử thay đổi của câu lấy từ Nhật ký thao tác; cần quyền audit.read, thiếu quyền thì báo gọn
function QuestionHistory({ questionId }) {
  const [open, setOpen] = useState(false)
  const [state, setState] = useState({ data: null, error: null })

  useEffect(() => {
    if (!open) return undefined
    let cancelled = false
    listAuditLogs({ entityId: questionId, size: 10 })
      .then((data) => !cancelled && setState({ data, error: null }))
      .catch((error) => !cancelled && setState({ data: null, error }))
    return () => {
      cancelled = true
    }
  }, [open, questionId])

  return (
    <div className={styles.history}>
      <button type="button" className={styles.link} onClick={() => setOpen((v) => !v)} aria-expanded={open}>
        {open ? 'Ẩn lịch sử thay đổi' : 'Xem lịch sử thay đổi'}
      </button>
      {open && !state.data && !state.error && <p className={styles.meta}>Đang tải...</p>}
      {state.error && <p className={styles.meta}>Không tải được lịch sử: {apiErrorMessage(state.error)}</p>}
      {state.data && state.data.content.length === 0 && <p className={styles.meta}>Chưa có thao tác nào được ghi.</p>}
      {state.data && state.data.content.length > 0 && (
        <ol className={styles.historyList}>
          {state.data.content.map((log) => (
            <li key={log.id}>
              <span className={styles.historyWhen}>{historyTime.format(new Date(log.createdAt))}</span>
              <span>
                <strong>{HISTORY_LABELS[log.action] ?? log.action}</strong> bởi {log.adminName}
                {log.detail && <span className={styles.meta}>{log.detail}</span>}
              </span>
            </li>
          ))}
          {state.data.totalElements > state.data.content.length && (
            <li className={styles.meta}>
              Còn {state.data.totalElements - state.data.content.length} thao tác cũ hơn trong Nhật ký thao tác.
            </li>
          )}
        </ol>
      )}
    </div>
  )
}
