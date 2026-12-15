import { useEffect } from 'react'
import Icon from './Icon'
import styles from './Toast.module.css'

const DURATION_MS = 4500
let sequence = 0

// Tạo nội dung thông báo; id tăng dần để cùng một nội dung vẫn hiện lại (và hẹn giờ lại) khi thao tác lần nữa
// eslint-disable-next-line react-refresh/only-export-components
export function makeToast(title, text) {
  sequence += 1
  return { id: sequence, title, text }
}

/**
 * Thông báo thành công nền đậm góc trên phải (Figma admin "Đã lưu"). toast = { id, title, text } hoặc null;
 * tự ẩn sau vài giây (đổi id để hiện lại cùng nội dung). role=status để trình đọc màn hình đọc lên.
 */
export default function Toast({ toast, onDone }) {
  useEffect(() => {
    if (!toast) return undefined
    const timer = setTimeout(onDone, DURATION_MS)
    return () => clearTimeout(timer)
  }, [toast, onDone])

  return (
    <div className={styles.region} role="status" aria-live="polite">
      {toast && (
        <div key={toast.id} className={styles.toast}>
          <span className={styles.icon} aria-hidden>
            <Icon name="check" size={14} />
          </span>
          <span>
            <strong className={styles.title}>{toast.title}</strong>
            {toast.text && <span className={styles.text}>{toast.text}</span>}
          </span>
          <button type="button" className={styles.close} onClick={onDone} aria-label="Đóng thông báo">
            <Icon name="x" size={14} />
          </button>
        </div>
      )}
    </div>
  )
}
