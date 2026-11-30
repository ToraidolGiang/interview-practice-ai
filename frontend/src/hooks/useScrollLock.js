import { useEffect } from 'react'

/** Khoá cuộn trang nền khi hộp thoại đang mở; bù bề rộng thanh cuộn để nội dung không bị xê ngang. */
export default function useScrollLock() {
  useEffect(() => {
    const root = document.documentElement
    const { body } = document
    const previous = { overflow: root.style.overflow, paddingRight: body.style.paddingRight }
    const scrollbar = window.innerWidth - root.clientWidth
    root.style.overflow = 'hidden'
    if (scrollbar > 0) body.style.paddingRight = `${scrollbar}px`
    return () => {
      root.style.overflow = previous.overflow
      body.style.paddingRight = previous.paddingRight
    }
  }, [])
}
