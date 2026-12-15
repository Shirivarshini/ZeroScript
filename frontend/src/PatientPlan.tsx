import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, AudioLines, CircleAlert, ClipboardCheck, Headphones, LoaderCircle, Pause, Play, RotateCcw, Volume2 } from 'lucide-react'
import { api, mockSpokenScript, useMock } from './api/client'
import { cancelSpeech, canSpeakTamil, speakTamil } from './speech'
import type { components } from './types/api'
import { PatientNav } from './PatientNav'
import { DoseSymbol, MealSymbol, TimeSymbol } from './PatientSymbols'
import './patient.css'

type View = components['schemas']['PatientView']
type Instruction = components['schemas']['PatientInstruction']
type Track = { id: string; url: string; text?: string }
const trackOf = (inst: Instruction): Track => ({ id: inst.id, url: inst.audio_url, text: useMock ? mockSpokenScript(inst.id) ?? undefined : undefined })
const timeOrder = { morning: 0, afternoon: 1, night: 2 }

function instructionLabel(instruction: Instruction) {
  const meal = { before_food: 'before food', with_food: 'with food', after_food: 'after food', unspecified: '', needs_review: '' }[instruction.meal_relation]
  return `${instruction.quantity} ${instruction.unit}${instruction.quantity === 1 ? '' : 's'}, ${instruction.time_period}${meal ? `, ${meal}` : ''}`
}

export default function PatientPlan() {
  const { id = '' } = useParams()
  const [view, setView] = useState<View | null>(null)
  const [loadState, setLoadState] = useState<'loading' | 'ready' | 'error'>('loading')
  const [retry, setRetry] = useState(0)
  const [playing, setPlaying] = useState<string | null>(null)
  const [audioState, setAudioState] = useState<'idle' | 'loading' | 'playing' | 'error'>('idle')
  const audio = useRef<HTMLAudioElement>(null)
  const queue = useRef<Track[]>([])
  const playback = useRef(0)

  useEffect(() => {
    let active = true
    const player = audio.current
    const tracks = queue
    const playbackCounter = playback
    void Promise.resolve().then(() => api.patientView(id)).then(result => {
      const instructions = result.medications.flatMap(med => med.instructions)
      if (!instructions.length || result.medications.some(med => !med.package_photo_url || !med.instructions.length) || instructions.some(inst => !inst.audio_url || ![1, 2].includes(inst.quantity) || inst.meal_relation === 'needs_review')) throw new Error('Incomplete published plan')
      if (active) { setView(result); setLoadState('ready') }
    }).catch(() => { if (active) setLoadState('error') })
    return () => { active = false; playbackCounter.current++; tracks.current = []; player?.pause(); cancelSpeech() }
  }, [id, retry])

  const cards = view ? view.medications.flatMap(med => med.instructions.map(inst => ({ med, inst }))).sort((a, b) => timeOrder[a.inst.time_period] - timeOrder[b.inst.time_period]) : []
  function stop() {
    playback.current++; queue.current = []; audio.current?.pause(); cancelSpeech(); setPlaying(null); setAudioState('idle')
  }
  async function next() {
    const track = queue.current.shift()
    const player = audio.current
    if (!track || !player) { setPlaying(null); setAudioState('idle'); return }
    const attempt = ++playback.current
    setPlaying(track.id); setAudioState('loading')
    if (track.text && canSpeakTamil()) { setAudioState('playing'); speakTamil(track.text, () => { if (attempt === playback.current) void next() }, () => { if (attempt === playback.current) { queue.current = []; setAudioState('error') } }); return }
    player.src = track.url
    try { await player.play(); if (attempt === playback.current) setAudioState('playing') }
    catch { if (attempt === playback.current) { queue.current = []; setPlaying(track.id); setAudioState('error') } }
  }
  function start(tracks: Track[]) {
    stop(); queue.current = tracks; void next()
  }
  function playAll() {
    if (audioState === 'playing' || audioState === 'loading') { stop(); return }
    start([{ id: 'intro', url: useMock ? '/mock/audio-a.mp3' : '/clips/intro.mp3' }, ...cards.map(({ inst }) => trackOf(inst))])
  }
  const active = audioState === 'playing' || audioState === 'loading'
  return <main className="patient-page">
    <Link to={`/plans/${id}`} className="patient-return" aria-label="Return to pharmacist plan"><ArrowLeft size={25}/></Link>
    {view && <Link to={`/patient/${id}/check`} className="patient-control patient-check-link" aria-label="Open Show Me"><ClipboardCheck size={25}/></Link>}
    <audio ref={audio} preload="none" aria-label="Patient instruction audio" onEnded={() => void next()} onError={() => { if (playing) { queue.current = []; setAudioState('error') } }}/>
    {loadState === 'loading' && <div className="patient-center" role="status" aria-label="Loading patient plan"><LoaderCircle size={42} className="spin"/></div>}
    {loadState === 'error' && <div className="patient-center" role="alert" aria-label="Patient plan unavailable"><CircleAlert size={42}/><button className="patient-control" aria-label="Retry loading patient plan" onClick={() => { setLoadState('loading'); setView(null); setRetry(value => value + 1) }}><RotateCcw size={25}/></button></div>}
    {view && <div className="patient-content">
      <div className="patient-start"><button className="patient-start-button" aria-label={active ? 'Stop plan audio' : 'Play introduction and all instructions'} onClick={playAll}>{active ? <Pause size={36} fill="currentColor"/> : <Play size={36} fill="currentColor"/>}</button><Headphones className="patient-start-icon" size={25} aria-hidden="true"/></div>
      {audioState === 'error' && <div className="patient-audio-error" role="alert" aria-label="Audio unavailable"><CircleAlert size={24}/><button className="patient-control" aria-label="Retry plan audio" onClick={playAll}><RotateCcw size={24}/></button></div>}
      <div className="patient-cards">{cards.map(({ med, inst }, index) => <article className={`patient-card ${playing === inst.id && active ? 'patient-card-playing' : ''}`} key={inst.id} aria-label={`Instruction ${index + 1}`}>
        <div className="patient-package"><img src={med.package_photo_url} alt={`Verified medicine package ${index + 1}`}/></div>
        <div className="patient-cues" role="img" aria-label={instructionLabel(inst)}><DoseSymbol quantity={inst.quantity} unit={inst.unit}/><TimeSymbol time={inst.time_period}/><MealSymbol relation={inst.meal_relation}/></div>
        <button className="patient-control patient-replay" aria-label={`Play instruction ${index + 1}`} aria-pressed={playing === inst.id && active} onClick={() => playing === inst.id && active ? stop() : start([trackOf(inst)])}>{playing === inst.id && audioState === 'loading' ? <LoaderCircle className="spin" size={23}/> : playing === inst.id && active ? <AudioLines size={25}/> : <Volume2 size={25}/>}</button>
      </article>)}</div>
    </div>}
    <PatientNav id={id} current="plan"/>
  </main>
}
