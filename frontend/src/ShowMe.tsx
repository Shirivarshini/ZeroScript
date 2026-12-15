import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, Check, ChevronRight, CircleAlert, HandHeart, LoaderCircle, Play, RotateCcw, Volume2 } from 'lucide-react'
import { api, useMock } from './api/client'
import type { components } from './types/api'
import { TimeSymbol } from './PatientSymbols'
import './patient.css'
import './show-me.css'

type S = components['schemas']
type Phase = 'start' | 'question' | 'feedback' | 'help' | 'correct' | 'done'
const clips = new Set(['q_package_morning', 'q_package_afternoon', 'q_package_night', 'q_time', 'try_again', 'ask_pharmacist'])
function clipUrl(name: string) { return clips.has(name) ? useMock ? '/mock/audio-a.mp3' : `/clips/${name}.mp3` : '' }

export default function ShowMe() {
  const { id = '' } = useParams()
  const [session, setSession] = useState<S['CheckSession'] | null>(null)
  const [index, setIndex] = useState(0)
  const [phase, setPhase] = useState<Phase>('start')
  const [choices, setChoices] = useState<S['Choice'][]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [audioError, setAudioError] = useState(false)
  const [playing, setPlaying] = useState(false)
  const player = useRef<HTMLAudioElement>(null)
  const pending = useRef<string[]>([])
  const complete = useRef<(() => void) | null>(null)
  const generation = useRef(0)
  const mounted = useRef(true)
  const content = useRef<HTMLDivElement>(null)
  const question = session?.questions[index]

  useEffect(() => {
    mounted.current = true
    const audio = player.current
    const active = mounted
    const counter = generation
    return () => { active.current = false; counter.current++; audio?.pause() }
  }, [])

  useEffect(() => {
    content.current?.querySelector<HTMLElement>('[data-step-focus]')?.focus({ preventScroll: true })
  }, [phase, index])

  async function playNext() {
    const audio = player.current
    const url = pending.current[0]
    if (pending.current.length && !url) { setPlaying(false); setAudioError(true); return }
    if (!audio || !url) {
      setPlaying(false)
      const callback = complete.current
      complete.current = null
      callback?.()
      return
    }
    const current = ++generation.current
    audio.src = url
    try { await audio.play() }
    catch { if (current === generation.current) { setPlaying(false); setAudioError(true) } }
  }
  function play(urls: string[], callback?: () => void) {
    generation.current++; player.current?.pause()
    pending.current = [...urls]; complete.current = callback || null
    if (urls.some(url => !url)) { setPlaying(false); setAudioError(true); return }
    setAudioError(false); setPlaying(true); void playNext()
  }
  function prompt(q: S['Question']) { play([clipUrl(q.prompt_clip)]) }
  async function start() {
    setBusy(true); setError('')
    try {
      const result = await api.startCheck(id)
      if (!result.questions.length) throw new Error('No questions are available')
      if (!mounted.current) return
      setSession(result); setIndex(0); setChoices(result.questions[0].choices); setPhase('question'); prompt(result.questions[0])
    } catch (cause) { if (mounted.current) setError(cause instanceof Error ? cause.message : 'Could not start check') }
    finally { if (mounted.current) setBusy(false) }
  }
  async function answer(choiceId: string) {
    if (!session || !question || busy || phase !== 'question') return
    generation.current++; player.current?.pause(); setPlaying(false); setAudioError(false); setBusy(true); setError('')
    try {
      const result = await api.answer(session.session_id, { question_id: question.id, choice_id: choiceId })
      if (!mounted.current) return
      if (result.outcome === 'correct') { setPhase('correct'); return }
      setPhase('feedback')
      if (result.outcome === 'retry') {
        play([clipUrl('try_again'), result.replay_audio_url || ''], () => { setChoices(result.choices || question.choices); setPhase('question') })
      } else {
        play([result.replay_audio_url || ''], () => { setPhase('help'); play([clipUrl('ask_pharmacist')]) })
      }
    } catch (cause) { if (mounted.current) setError(cause instanceof Error ? cause.message : 'Could not save answer') }
    finally { if (mounted.current) setBusy(false) }
  }
  function nextQuestion() {
    if (!session) return
    const next = index + 1
    if (next >= session.questions.length) { setPhase('done'); return }
    setIndex(next); setChoices(session.questions[next].choices); setPhase('question'); prompt(session.questions[next])
  }
  return <main className="patient-page show-me-page">
    <Link to={`/patient/${id}`} className="patient-return" aria-label="Return to patient plan"><ArrowLeft size={25}/></Link>
    <audio ref={player} preload="none" aria-label="Show Me audio" onEnded={() => { pending.current.shift(); void playNext() }} onError={() => { setPlaying(false); setAudioError(true) }}/>
    <div className="show-me-content" ref={content}>
      {phase === 'start' && <div className="show-me-center"><button data-step-focus className="patient-start-button" aria-label="Start Show Me" disabled={busy} onClick={() => void start()}>{busy ? <LoaderCircle className="spin" size={34}/> : <Play size={36} fill="currentColor"/>}</button></div>}
      {phase === 'question' && question && <>
        <div className="show-me-prompt"><button data-step-focus className="patient-control" aria-label="Replay question" onClick={() => prompt(question)}><Volume2 size={26}/></button></div>
        {question.shown_image_url && <div className="show-me-shown"><img src={question.shown_image_url} alt="Medicine package in question"/></div>}
        <div className="show-me-choices">{choices.map((choice, i) => <button key={choice.id} className="show-me-choice" aria-label={`Choose picture ${i + 1}${choice.time_period ? `, ${choice.time_period}` : ''}`} disabled={busy} onClick={() => void answer(choice.id)}>
          {choice.image_url ? <img src={choice.image_url} alt=""/> : choice.time_period ? <TimeSymbol time={choice.time_period}/> : <CircleAlert size={32}/>}
        </button>)}</div>
      </>}
      {phase === 'feedback' && <div data-step-focus tabIndex={-1} className="show-me-center" role="status" aria-label="Replaying instruction"><RotateCcw size={44}/></div>}
      {(phase === 'correct' || phase === 'help') && <div className="show-me-center"><div data-step-focus tabIndex={-1} className="show-me-result" role="img" aria-label={phase === 'help' ? 'Ask your pharmacist' : 'Correct'}>{phase === 'help' ? <HandHeart size={48}/> : <Check size={48}/>}</div><button className="patient-control" aria-label="Continue to next step" disabled={playing || audioError} onClick={nextQuestion}><ChevronRight size={28}/></button></div>}
      {phase === 'done' && <div className="show-me-center"><div data-step-focus tabIndex={-1} className="show-me-result" role="img" aria-label="Check complete"><Check size={48}/></div><Link className="patient-control" aria-label="Return to patient plan" to={`/patient/${id}`}><ArrowLeft size={26}/></Link></div>}
      {error && <div className="patient-audio-error" role="alert" aria-label="Check unavailable"><CircleAlert size={25}/><button className="patient-control" aria-label="Dismiss check error" onClick={() => setError('')}><RotateCcw size={24}/></button></div>}
      {audioError && <div className="patient-audio-error" role="alert" aria-label="Audio unavailable"><CircleAlert size={25}/><button className="patient-control" aria-label="Retry audio" onClick={() => { setAudioError(false); setPlaying(true); void playNext() }}><RotateCcw size={24}/></button></div>}
    </div>
  </main>
}
