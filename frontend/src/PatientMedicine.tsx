import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, ChevronLeft, ChevronRight, CircleAlert, LoaderCircle, Pause, Play, RotateCcw } from 'lucide-react'
import { api, mockSpokenScript, useMock } from './api/client'
import { cancelSpeech, canSpeakTamil, speakTamil } from './speech'
import { DoseSymbol, MealSymbol, TimeSymbol } from './PatientSymbols'
import { PatientNav } from './PatientNav'
import type { components } from './types/api'
import './patient.css'

type View = components['schemas']['PatientView']
const order = { morning: 0, afternoon: 1, night: 2 }

export default function PatientMedicine() {
  const { id = '' } = useParams()
  const [view, setView] = useState<View | null>(null)
  const [state, setState] = useState<'loading' | 'ready' | 'error'>('loading')
  const [retry, setRetry] = useState(0)
  const [index, setIndex] = useState(0)
  const [playing, setPlaying] = useState<string | null>(null)
  const [audioError, setAudioError] = useState(false)
  const audio = useRef<HTMLAudioElement>(null)
  useEffect(() => {
    let active = true
    const player = audio.current
    void Promise.resolve().then(() => api.patientView(id)).then(result => { if (active) { setView(result); setState('ready') } }).catch(() => { if (active) setState('error') })
    return () => { active = false; player?.pause(); cancelSpeech() }
  }, [id, retry])
  const medicines = view?.medications ?? []
  const medicine = medicines[Math.min(index, Math.max(medicines.length - 1, 0))]
  const instructions = medicine ? [...medicine.instructions].sort((a, b) => order[a.time_period] - order[b.time_period]) : []
  async function toggle(instructionId: string, url: string) {
    const player = audio.current
    if (!player) return
    if (playing === instructionId) { player.pause(); cancelSpeech(); setPlaying(null); return }
    const text = useMock ? mockSpokenScript(instructionId) : null
    if (text && canSpeakTamil()) { player.pause(); setAudioError(false); setPlaying(instructionId); speakTamil(text, () => setPlaying(null), () => { setPlaying(null); setAudioError(true) }); return }
    setAudioError(false); player.src = url; setPlaying(instructionId)
    try { await player.play() } catch { setPlaying(null); setAudioError(true) }
  }
  return <main className="patient-page">
    <Link to={`/plans/${id}`} className="patient-return" aria-label="Return to pharmacist plan"><ArrowLeft size={25}/></Link>
    <audio ref={audio} preload="none" aria-label="Medicine instruction audio" onEnded={() => setPlaying(null)} onError={() => { if (playing) { setPlaying(null); setAudioError(true) } }}/>
    {state === 'loading' && <div className="patient-center" role="status" aria-label="Loading medicine instructions"><LoaderCircle size={42} className="spin"/></div>}
    {state === 'error' && <div className="patient-center" role="alert" aria-label="Medicine instructions unavailable"><CircleAlert size={42}/><button className="patient-control" aria-label="Retry loading medicine instructions" onClick={() => { setState('loading'); setRetry(value => value + 1) }}><RotateCcw size={28}/></button></div>}
    {medicine && <div className="patient-content">
      <div className="patient-medicine-switch">
        <button className="patient-control" aria-label="Previous medicine" disabled={index === 0} onClick={() => { setPlaying(null); audio.current?.pause(); cancelSpeech(); setIndex(index - 1) }}><ChevronLeft size={30}/></button>
        <span className="patient-dots" aria-label={`Medicine ${index + 1} of ${medicines.length}`}>{medicines.map((_, at) => <i key={at} className={at === index ? 'on' : ''}/>)}</span>
        <button className="patient-control" aria-label="Next medicine" disabled={index >= medicines.length - 1} onClick={() => { setPlaying(null); audio.current?.pause(); cancelSpeech(); setIndex(index + 1) }}><ChevronRight size={30}/></button>
      </div>
      <div className="patient-package patient-package-large"><img src={medicine.package_photo_url} alt={`Verified medicine package ${index + 1}`}/></div>
      {audioError && <div className="patient-audio-error" role="alert" aria-label="Audio unavailable"><CircleAlert size={24}/></div>}
      <div className="patient-cards">{instructions.map((inst, at) => <article key={inst.id} className={`patient-card ${playing === inst.id ? 'patient-card-playing' : ''}`} aria-label={`Instruction ${at + 1}`}>
        <div className="patient-cues"><DoseSymbol quantity={inst.quantity} unit={inst.unit}/><TimeSymbol time={inst.time_period}/><MealSymbol relation={inst.meal_relation}/></div>
        <button className="patient-control patient-replay" aria-label={`Play instruction ${at + 1}`} aria-pressed={playing === inst.id} onClick={() => void toggle(inst.id, inst.audio_url)}>{playing === inst.id ? <Pause size={30} fill="currentColor"/> : <Play size={30} fill="currentColor"/>}</button>
      </article>)}</div>
    </div>}
    <PatientNav id={id} current="instructions"/>
  </main>
}
