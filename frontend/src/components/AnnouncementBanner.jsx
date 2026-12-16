import { useEffect, useState } from 'react'
import { getActiveAnnouncements } from '../api/adminOperations'
import Icon from './Icon'
import styles from './AnnouncementBanner.module.css'

const DISMISSED_KEY = 'announcements.dismissed'

function readDismissed() {
  try {
    return JSON.parse(sessionStorage.getItem(DISMISSED_KEY) ?? '[]')
  } catch {
    return []
  }
}

/**
 * Băng thông báo của quản trị viên trên đầu app ứng viên. Đóng được trong phiên làm việc (sessionStorage, theo id nên
 * thông báo mới vẫn hiện). Lỗi tải thì không hiện gì: thông báo không được làm hỏng trang.
 */
export default function AnnouncementBanner() {
  const [items, setItems] = useState([])
  const [dismissed, setDismissed] = useState(readDismissed)

  useEffect(() => {
    let cancelled = false
    getActiveAnnouncements()
      .then((list) => !cancelled && setItems(list))
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [])

  const visible = items.filter((a) => !dismissed.includes(a.id))
  if (visible.length === 0) return null

  function dismiss(id) {
    const next = [...dismissed, id]
    setDismissed(next)
    try {
      sessionStorage.setItem(DISMISSED_KEY, JSON.stringify(next))
    } catch {
      // Storage bị chặn: chỉ đóng trong lần hiển thị này
    }
  }

  return (
    <div className={styles.stack} role="region" aria-label="Thông báo từ quản trị viên">
      {visible.map((a) => (
        <p key={a.id} className={`${styles.banner} ${a.level === 'WARNING' ? styles.warning : styles.info}`} role="status">
          <Icon name={a.level === 'WARNING' ? 'alert' : 'info'} size={16} />
          <span className={styles.text}>{a.message}</span>
          <button type="button" className={styles.close} onClick={() => dismiss(a.id)} aria-label="Đóng thông báo">
            <Icon name="x" size={14} />
          </button>
        </p>
      ))}
    </div>
  )
}
