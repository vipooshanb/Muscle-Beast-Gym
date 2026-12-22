import { useEffect, useRef, useState } from 'react'
import { photo, training } from './content'

/** On a wide screen one picture stays in place and changes with the line you are reading. On a phone each line has its own. */
export default function Training() {
  const [at, setAt] = useState(0)
  const list = useRef<HTMLOListElement>(null)
  useEffect(() => {
    const o = new IntersectionObserver((entries) => {
      const now = entries.find((e) => e.isIntersecting)
      if (now) setAt([...list.current!.children].indexOf(now.target))
    }, { rootMargin: '-50% 0px -50% 0px' }) // the line in the middle of the screen
    for (const li of list.current!.children) o.observe(li)
    return () => o.disconnect()
  }, [])
  return (
    <section className="training" id="training">
      <h2 className="sr">What you can train for</h2>
      <div className="wrap">
        <div className="frame" aria-hidden="true">{training.map((t, i) => <img key={t.name} src={photo(t.photo)} alt="" loading="lazy" className={i === at ? 'on' : i < at ? 'past' : ''} />)}</div>
        <ol ref={list}>{training.map((t, i) => (
          <li key={t.name} className={i === at ? 'on' : ''}><img src={photo(t.photo)} alt="" loading="lazy" /><h3>{t.name}</h3><p>{t.text}</p></li>
        ))}</ol>
      </div>
    </section>
  )
}
