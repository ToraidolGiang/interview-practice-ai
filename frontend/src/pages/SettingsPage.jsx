import { useState } from 'react'
import { useAuth } from '../auth/AuthContext'
import Breadcrumb from '../components/Breadcrumb'
import ChangePasswordCard from '../components/ChangePasswordCard'
import Icon from '../components/Icon'
import { loadPrefs, savePrefs } from '../utils/preferences'
import styles from './AccountPages.module.css'

const LANGUAGES = [
  { value: 'vi', label: 'Tiếng Việt', sub: 'Mặc định' },
  { value: 'en', label: 'English', sub: 'Interface only' },
]

export default function SettingsPage() {
  const { user } = useAuth()
  const [prefs, setPrefs] = useState(() => ({
    language: 'vi',
    weeklyReminder: true,
    newsletter: false,
    ...loadPrefs(user?.id),
  }))

  function update(changes) {
    setPrefs(savePrefs(user?.id, changes))
  }

  return (
    <div className="container page">
      <Breadcrumb current="Cài đặt tài khoản" />
      <h1 className={`page-title ${styles.title}`}>Cài đặt tài khoản</h1>

      <div className={styles.settings}>
        <section className="card">
          <h2 className={styles.cardTitle}>Ngôn ngữ giao diện</h2>
          <div className={styles.options} role="radiogroup" aria-label="Ngôn ngữ giao diện">
            {LANGUAGES.map((lang) => (
              <OptionCard
                key={lang.value}
                checked={prefs.language === lang.value}
                onSelect={() => update({ language: lang.value })}
                title={lang.label}
                sub={lang.sub}
              />
            ))}
          </div>
          <p className={styles.infoBox}>
            <Icon name="info" size={13} />
            Chỉ đổi ngôn ngữ hiển thị trên giao diện. Câu hỏi, phần trả lời và chấm điểm vẫn bằng tiếng Việt. Lựa chọn
            được lưu theo tài khoản.
            {prefs.language === 'en' && ' Giao diện tiếng Anh đang được hoàn thiện.'}
          </p>
        </section>

        <ChangePasswordCard />

        <section className="card">
          <h2 className={styles.cardTitle}>Thông báo qua email</h2>
          <Toggle
            title="Nhắc luyện tập hằng tuần"
            sub="Gửi vào sáng thứ Hai nếu tuần trước bạn chưa luyện."
            checked={prefs.weeklyReminder}
            onChange={(v) => update({ weeklyReminder: v })}
          />
          <Toggle
            title="Tin tức và tính năng mới"
            sub="Tối đa 1 email mỗi tháng."
            checked={prefs.newsletter}
            onChange={(v) => update({ newsletter: v })}
          />
        </section>

        <section className="card">
          <h2 className={styles.cardTitle}>Dữ liệu của bạn</h2>
          <p className={styles.paragraph}>
            Bản ghi âm được tự động xoá sau 6 tháng. Transcript, điểm số và nhận xét được giữ trong lịch sử để bạn theo dõi
            tiến bộ. Chỉ bạn xem được lịch sử của mình.
          </p>
        </section>
      </div>
    </div>
  )
}

export function OptionCard({ checked, onSelect, title, sub, aside }) {
  return (
    <button
      type="button"
      role="radio"
      aria-checked={checked}
      className={`${styles.option} ${checked ? styles.optionOn : ''}`}
      onClick={onSelect}
    >
      <span className={styles.radio} aria-hidden />
      <span className={styles.optionText}>
        <strong>{title}</strong>
        <small>{sub}</small>
      </span>
      {aside}
    </button>
  )
}

function Toggle({ title, sub, checked, onChange }) {
  return (
    <label className={styles.toggleRow}>
      <span>
        <strong>{title}</strong>
        <small>{sub}</small>
      </span>
      <input type="checkbox" role="switch" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <span className={styles.switch} aria-hidden />
    </label>
  )
}
