import { useEffect, useRef, useState, type RefObject } from 'react'
import Lenis from 'lenis'

const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches

/** Smooth scrolling for the website. People who asked their device for less motion get the normal kind. */
export function useSmoothScroll() {
  useEffect(() => {
    if (calm()) return
    const lenis = new Lenis({ autoRaf: true, anchors: { offset: -72 }, lerp: 0.12 })
    return () => lenis.destroy()
  }, [])
}

/** Writes how far this part has scrolled past into --p: 0 when it comes in at the bottom, 1 when it leaves at the top. */
export function useProgress<T extends HTMLElement>(): RefObject<T | null> {
  const ref = useRef<T>(null)
  useEffect(() => {
    const el = ref.current!
    if (calm()) { el.style.setProperty('--p', '1'); return }
    let frame = 0
    const measure = () => {
      frame = 0
      const { top, height } = el.getBoundingClientRect()
      const p = (innerHeight - top) / (innerHeight + height)
      el.style.setProperty('--p', Math.min(1, Math.max(0, p)).toFixed(4))
    }
    const ask = () => { frame ||= requestAnimationFrame(measure) }
    measure()
    addEventListener('scroll', ask, { passive: true })
    addEventListener('resize', ask)
    return () => { cancelAnimationFrame(frame); removeEventListener('scroll', ask); removeEventListener('resize', ask) }
  }, [])
  return ref
}

/** True once this part has been on the screen. */
export function useSeen<T extends HTMLElement>(): [RefObject<T | null>, boolean] {
  const ref = useRef<T>(null)
  const [seen, setSeen] = useState(false)
  useEffect(() => {
    const o = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setSeen(true); o.disconnect() } }, { rootMargin: '0px 0px -15% 0px' })
    o.observe(ref.current!)
    return () => o.disconnect()
  }, [])
  return [ref, seen]
}
