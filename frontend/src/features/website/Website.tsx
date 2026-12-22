import { useEffect, useState, type ReactNode } from 'react'
import { Link, useLocation } from 'react-router-dom'
import '@fontsource-variable/archivo/wdth.css'
import './site.css'
import { length, plural, rupees } from '@/lib/format'
import { useApp } from '@/context/AppContext'
import Brand from '@/components/Brand'
import Nav from './Nav'
import Training from './Training'
import { branches, coachRecord, contests, gym, photo } from './content'
import { openStatus } from './openStatus'
import { useProgress, useSeen, useSmoothScroll } from './scroll'

/** A heading that rises into place the first time it is seen. */
function Title({ children }: { children: ReactNode }) {
  const [ref, seen] = useSeen<HTMLHeadingElement>()
  return <h2 ref={ref} className={seen ? 'title in' : 'title'}><span>{children}</span></h2>
}

export default function Website() {
  const { hash } = useLocation()
  useSmoothScroll()
  useEffect(() => { document.title = 'Muscle Beast Gym, Matale' }, [])
  useEffect(() => { if (hash) document.getElementById(hash.slice(1))?.scrollIntoView() }, [hash])
  return (
    <div className="site">
      <Nav />
      <main>
        <Hero />
        <Story />
        <Training />
        <Plans />
        <Results />
        <Branches />
        <Join />
      </main>
      <Footer />
    </div>
  )
}

function OpenNow() {
  const [s, setS] = useState(openStatus)
  useEffect(() => { const t = setInterval(() => setS(openStatus()), 30000); return () => clearInterval(t) }, [])
  return <p className={s.open ? 'open-now yes' : 'open-now'}>Main Street: {s.text}</p>
}

function Hero() {
  const ref = useProgress<HTMLElement>()
  return (
    <section className="hero" ref={ref}>
      <h1>
        <span className="hero-line"><span>Let’s create the future of</span></span>{' '}
        <span className="hero-word"><span>Bodybuilding</span></span>
      </h1>
      <img className="hero-body" src={photo('hero-cut')} alt="" width={1600} height={1068} fetchPriority="high" />
      <div className="wrap hero-foot">
        <p>Train in Matale town with the coaches behind Mr. Matale and Mr. Novices Matale champions.</p>
        <div className="actions">
          <Link className="btn gold" to="/register">Register now</Link>
          <a className="btn" href="#plans">See plans</a>
        </div>
        <OpenNow />
      </div>
    </section>
  )
}

const story = 'Our head coach has won on the same stages he prepares members for. Training and diet only. No steroids. No quick fixes.'.split(' ')

function Story() {
  const ref = useProgress<HTMLElement>()
  return (
    <section className="story" ref={ref}>
      <p className="wrap">{story.map((word, i) => <span key={i} style={{ '--i': i / story.length } as React.CSSProperties}>{word} </span>)}</p>
    </section>
  )
}

const metal = ['silver', 'gold', 'platinum', 'iron']

function Plans() {
  const { site, siteError } = useApp()
  const [ref, seen] = useSeen<HTMLUListElement>()
  return (
    <section className="plans" id="plans">
      <div className="wrap">
        <Title>Pick your plan</Title>
        {site ? (
          <ul ref={ref} className={seen ? 'plan-list in' : 'plan-list'}>
            {site.plans.map((p) => (
              <li key={p.id} className={`plan ${metal.find((m) => p.name.toLowerCase().includes(m)) ?? 'iron'}`}>
                <h3>{p.name}</h3>
                <p className="price"><b>{rupees(p.price)}</b> {p.months === 1 ? 'a month' : `for ${length(p.months)}`}{p.people > 1 && `, ${plural(p.people, 'person', 'people')}`}</p>
                <p>{p.note}</p>
                <Link className="btn" to={`/register?plan=${p.id}`}>Choose {p.name}{p.months > 1 && `, ${length(p.months)}`}</Link>
              </li>
            ))}
          </ul>
        ) : <p ref={ref as never} className="lead">{siteError ? `The prices cannot load right now. Call ${gym.phone}.` : 'Loading the plans'}</p>}
        <p className="small">New members may also pay an admission fee. Ask at the desk.</p>
      </div>
    </section>
  )
}

function Results() {
  return (
    <section className="results" id="results">
      <div className="wrap">
        <Title>Our members win on stage</Title>
        <div className="contests">
          {contests.map((c) => (
            <table key={c.title}>
              <caption>{c.title}</caption>
              <thead className="sr"><tr><th>Category</th><th>Result</th></tr></thead>
              <tbody>{c.results.map(([category, result]) => <tr key={category + result} className={result === 'Winner' ? 'won' : undefined}><th scope="row">{category}</th><td>{result}</td></tr>)}</tbody>
            </table>
          ))}
        </div>
      </div>
      <div className="coach">
        <div className="wrap">
          <div><h3>Tharindu Somawardana</h3><p>Head coach</p></div>
          <ol>{coachRecord.map(([year, event, result]) => <li key={year + event}><span>{year}</span><b>{event}</b><span>{result}</span></li>)}</ol>
        </div>
      </div>
    </section>
  )
}

function Branches() {
  return (
    <section className="find" id="find-us">
      <div className="wrap">
        <Title>Two gyms in Matale</Title>
        <div className="branches">
          {branches.map((b) => (
            <article key={b.id}>
              <h3>{b.name}</h3>
              <address>{b.address.map((line) => <span key={line}>{line}</span>)}</address>
              {b.hours && <dl>{b.hours.map(([days, times]) => <div key={days}><dt>{days}</dt><dd>{times}</dd></div>)}</dl>}
              {b.features && <><ul>{b.features.map((f) => <li key={f}>{f}</li>)}</ul><p>Call for opening hours.</p></>}
              <div className="actions">
                <a className="btn gold" href={b.map} target="_blank" rel="noreferrer">Get directions</a>
                <a className="btn" href={gym.phoneHref}>Call {gym.phone}</a>
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  )
}

function Join() {
  const ref = useProgress<HTMLElement>()
  return (
    <section className="join" ref={ref}>
      <img src={photo('join')} alt="" loading="lazy" />
      <div className="wrap">
        <Title>Your first set starts here</Title>
        <p>Register on your phone, pay at reception, and your QR code opens the door.</p>
        <Link className="btn gold" to="/register">Register now</Link>
      </div>
    </section>
  )
}

function Footer() {
  return (
    <footer className="footer">
      <div className="wrap">
        <Brand />
        <ul>
          <li><a href={gym.phoneHref}>{gym.phone}</a></li>
          <li><a href={gym.phone2Href}>{gym.phone2}</a></li>
          <li><a href={`mailto:${gym.email}`}>{gym.email}</a></li>
          <li><a href={gym.facebook} target="_blank" rel="noreferrer">Facebook</a></li>
          <li><a href={gym.instagram} target="_blank" rel="noreferrer">Instagram</a></li>
        </ul>
      </div>
    </footer>
  )
}
