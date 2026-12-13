import { useEffect, useRef } from 'react'
import useScrollLock from '../hooks/useScrollLock'
import Icon from './Icon'
import styles from './Modal.module.css'

const FOCUSABLE = 'button:not([disabled]), [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'

/**
 * Hộp thoại chứa form (role=dialog). Render có điều kiện: có mặt = đang mở.
 * Escape hoặc nút đóng gọi onClose (bỏ qua khi busy); bấm nền không đóng để khỏi mất nội dung đang nhập.
 * Focus vào trường đầu tiên khi mở, Tab xoay vòng trong hộp, trả focus về phần tử trước đó khi đóng.
 */
// placement: "center" (mặc định, hộp giữa màn) | "right" (ngăn trượt bám mép phải, cao hết màn)
export default function Modal({ title, subtitle, busy = false, placement = 'center', onClose, children }) {
  const dialogRef = useRef(null)
  const closeHandler = useRef(onClose)
  const busyRef = useRef(busy)
  useScrollLock()

  useEffect(() => {
    closeHandler.current = onClose
    busyRef.current = busy
  })

  useEffect(() => {
    const previous = document.activeElement
    const first = dialogRef.current?.querySelector('textarea, input, select')
    ;(first ?? dialogRef.current)?.focus()
    return () => previous?.focus?.()
  }, [])

  // Nút đang focus bị disabled khi busy làm focus rơi về body (mất Escape và vòng Tab):
  // giữ focus trên hộp thoại, xong (vd lưu lỗi) thì trả về trường đầu tiên
  useEffect(() => {
    const dialog = dialogRef.current
    if (busy) dialog?.focus()
    else if (document.activeElement === dialog) dialog.querySelector('textarea, input, select')?.focus()
  }, [busy])

  function onKeyDown(e) {
    if (e.key === 'Escape') {
      e.stopPropagation()
      if (!busyRef.current) closeHandler.current()
      return
    }
    if (e.key !== 'Tab') return
    if (busyRef.current) {
      e.preventDefault()
      dialogRef.current.focus()
      return
    }
    const items = [...dialogRef.current.querySelectorAll(FOCUSABLE)]
    if (items.length === 0) return
    const first = items[0]
    const last = items[items.length - 1]
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault()
      last.focus()
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault()
      first.focus()
    }
  }

  return (
    <div className={`${styles.backdrop} ${placement === 'right' ? styles.backdropRight : ''}`} onKeyDown={onKeyDown}>
      <div
        ref={dialogRef}
        className={`${styles.dialog} ${placement === 'right' ? styles.dialogRight : ''}`}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-labelledby="modal-title"
      >
        <header className={styles.header}>
          <div>
            <h2 id="modal-title" className={styles.title}>
              {title}
            </h2>
            {subtitle && <p className={styles.subtitle}>{subtitle}</p>}
          </div>
          <button type="button" className={styles.close} onClick={onClose} disabled={busy} aria-label="Đóng">
            <Icon name="x" size={16} />
          </button>
        </header>
        {children}
      </div>
    </div>
  )
}
