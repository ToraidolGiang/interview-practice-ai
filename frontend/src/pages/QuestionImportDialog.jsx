import { useState } from 'react'
import { importQuestionsCsv } from '../api/adminQuestions'
import Icon from '../components/Icon'
import Modal from '../components/Modal'
import { apiErrorMessage } from '../constants/scoring'
import { levelOf, questionTypeLabel } from '../constants/taxonomy'
import styles from './QuestionImportDialog.module.css'

const MAX_BYTES = 1024 * 1024
const TEMPLATE = [
  'Nội dung,Ngành,Vị trí,Độ khó,Loại,Gợi ý trả lời,Đáp án tham chiếu,Trạng thái',
  '"Hãy kể về một dự án bạn tự hào nhất, vai trò của bạn là gì?",IT,Chung,Trung bình,Hành vi,Nêu bối cảnh và kết quả đo được,,Hiển thị',
  'REST khác SOAP ở những điểm nào?,IT,Backend Developer,Dễ,Kỹ thuật,,"Giao thức, định dạng dữ liệu, trạng thái",Hiển thị',
].join('\r\n')

// 400 INVALID_IMPORT_FILE: backend trả câu tiếng Việt cụ thể (thiếu cột, sai mã hoá...) theo contract; lỗi khác qua bảng map chung
function fileErrorMessage(err) {
  if (err.code === 'INVALID_IMPORT_FILE' && err.message) return err.message
  // 409 khi nhập thật: có câu trùng vừa được thêm sau lúc xem trước, backend không lưu câu nào
  if (err.code === 'DUPLICATE_QUESTION')
    return 'Chưa nhập câu nào: có câu trùng vừa được thêm trong lúc nhập. Bấm "Chọn file khác" và chọn lại file để kiểm tra lại.'
  return apiErrorMessage(err, 'Không đọc được file. Vui lòng thử lại.')
}

function downloadTemplate() {
  // BOM để Excel mở đúng tiếng Việt
  const url = URL.createObjectURL(new Blob(['﻿' + TEMPLATE], { type: 'text/csv;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url
  link.download = 'mau-nhap-cau-hoi.csv'
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(url), 4000)
}

/**
 * Nhập câu hỏi từ CSV: chọn file -> backend kiểm tra (dryRun) -> xem từng dòng -> nhập các dòng hợp lệ.
 * Backend kiểm lại khi nhập thật nên dòng vừa trùng sau lúc xem trước vẫn bị chặn. onImported(count) sau khi lưu.
 */
export default function QuestionImportDialog({ onClose, onImported }) {
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [inputKey, setInputKey] = useState(0)

  async function choose(e) {
    const picked = e.target.files?.[0]
    if (!picked) return
    setError(null)
    setPreview(null)
    if (picked.size > MAX_BYTES) {
      setError('File tối đa 1 MB.')
      setInputKey((k) => k + 1)
      return
    }
    setFile(picked)
    setBusy(true)
    try {
      setPreview(await importQuestionsCsv(picked, true))
    } catch (err) {
      setError(fileErrorMessage(err))
      setFile(null)
      setInputKey((k) => k + 1)
    } finally {
      setBusy(false)
    }
  }

  async function commit() {
    if (!file || busy) return
    setBusy(true)
    setError(null)
    try {
      const result = await importQuestionsCsv(file, false)
      onImported(result.imported, result.errorRows)
    } catch (err) {
      setError(fileErrorMessage(err))
      setBusy(false)
    }
  }

  function reset() {
    setFile(null)
    setPreview(null)
    setError(null)
    setInputKey((k) => k + 1)
  }

  return (
    <Modal
      title="Nhập câu hỏi từ CSV"
      subtitle="Kiểm tra từng dòng trước khi nhập; dòng lỗi được bỏ qua."
      busy={busy}
      onClose={onClose}
    >
      <div className={styles.body}>
        {!preview && (
          <>
            <ul className={styles.rules}>
              <li>
                File CSV mã hoá UTF-8 (trong Excel: Lưu thành <strong>CSV UTF-8</strong>), tối đa 1 MB và 500 câu.
              </li>
              <li>
                Cột bắt buộc: Nội dung, Ngành, Vị trí, Độ khó, Loại. Tuỳ chọn: Gợi ý trả lời, Đáp án tham chiếu (bắt
                buộc với câu Kỹ thuật), Trạng thái (mặc định Hiển thị).
              </li>
              <li>Ngành và vị trí phải đúng danh mục; câu trùng nội dung ở cùng vị trí sẽ bị báo lỗi.</li>
            </ul>
            <button type="button" className={`${styles.template} link`} onClick={downloadTemplate}>
              <Icon name="download" size={14} />
              Tải file mẫu
            </button>
            <label className={styles.drop}>
              <Icon name="plus" size={18} />
              <span>{busy ? 'Đang kiểm tra file...' : 'Chọn file CSV'}</span>
              <input key={inputKey} type="file" accept=".csv,text/csv" onChange={choose} disabled={busy} />
            </label>
          </>
        )}

        {error && (
          <p role="alert" className="alert">
            {error}
          </p>
        )}

        {preview && (
          <>
            <p className={styles.summary}>
              <span className={styles.fileName}>{file?.name}</span>
              <span className="pill pill-gray">{preview.totalRows} dòng</span>
              <span className="pill pill-green">{preview.validRows} hợp lệ</span>
              {preview.errorRows > 0 && <span className="pill pill-red">{preview.errorRows} lỗi</span>}
            </p>
            <div className={styles.tableWrap}>
              <table className={styles.table}>
                <thead>
                  <tr>
                    <th scope="col">Dòng</th>
                    <th scope="col">Nội dung</th>
                    <th scope="col">Phân loại</th>
                    <th scope="col">Kết quả</th>
                  </tr>
                </thead>
                <tbody>
                  {preview.rows.map((r) => (
                    <tr key={r.line} className={r.errors.length ? styles.rowError : undefined}>
                      <td className={styles.line}>{r.line}</td>
                      <td className={styles.content}>{r.content || <span className={styles.muted}>(trống)</span>}</td>
                      <td className={styles.meta}>
                        {[r.industry, r.position].filter(Boolean).join(' · ')}
                        <span>
                          {[questionTypeLabel(r.questionType), levelOf(r.level)?.label ?? r.level]
                            .filter(Boolean)
                            .join(' · ')}
                          {r.status === 'HIDDEN' ? ' · Ẩn' : ''}
                        </span>
                      </td>
                      <td>
                        {r.errors.length === 0 ? (
                          <span className="pill pill-green">Hợp lệ</span>
                        ) : (
                          <ul className={styles.errors}>
                            {r.errors.map((e) => (
                              <li key={e}>{e}</li>
                            ))}
                          </ul>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}

        <div className={styles.actions}>
          {preview ? (
            <>
              <button type="button" className="btn btn-outline" onClick={reset} disabled={busy}>
                Chọn file khác
              </button>
              <button
                type="button"
                className="btn btn-primary"
                onClick={commit}
                disabled={busy || preview.validRows === 0}
              >
                {busy ? 'Đang nhập...' : `Nhập ${preview.validRows} câu hợp lệ`}
              </button>
            </>
          ) : (
            <button type="button" className="btn btn-outline" onClick={onClose} disabled={busy}>
              Huỷ
            </button>
          )}
        </div>
      </div>
    </Modal>
  )
}
