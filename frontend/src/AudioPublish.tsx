import { useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertCircle, ArrowRight, Check, Headphones, LoaderCircle, Play, RefreshCw, ShieldCheck, Volume2 } from 'lucide-react'
import { api, ApiError, useMock } from './api/client'
import { canSpeakTamil, cancelSpeech, speakTamil } from './speech'
import type { components } from './types/api'

type S = components['schemas']
type PlanResponse = S['PlanResponse']
type AudioAsset = S['AudioAsset']

function display(code: string) { return code.replaceAll('_', ' ').toLowerCase() }

export default function AudioPublish({ data, reviewDirty, part = 'all', onData, onReload }: { data: PlanResponse; reviewDirty: boolean; part?: 'all' | 'approve' | 'voice'; onData: (value: PlanResponse) => void; onReload: () => Promise<void> }) {
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [stale, setStale] = useState(false)
  const [message, setMessage] = useState('')
  const [publishAttempted, setPublishAttempted] = useState(false)
  const [playingId, setPlayingId] = useState<string | null>(null)
  const [heard, setHeard] = useState<Set<string>>(new Set())
  const [playbackError, setPlaybackError] = useState('')
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const instructions = data.plan.medications.flatMap(med => med.instructions.map(inst => ({ med, inst })))
  const approvedPlan = ['verified', 'audio_pending', 'ready_to_publish', 'published'].includes(data.plan.status)
  const published = data.plan.status === 'published'
  const durationPresent = data.plan.medications.some(med => !!med.duration_text?.trim())

  function currentAsset(instructionId: string): AudioAsset | undefined {
    const candidates = data.audio.filter(item => item.instruction_id === instructionId && item.draft_revision === data.plan.draft_revision)
    return candidates.findLast(item => item.status === 'approved') || candidates.at(-1)
  }
  function failure(cause: unknown) { setError(cause instanceof Error ? cause.message : 'Operation failed'); setStale(cause instanceof ApiError && cause.details.code === 'STALE_REVISION') }
  async function verifyPlan() {
    setBusy('verifying'); setError(''); setMessage('')
    try { const updated = await api.verify(data.plan.id, { expected_revision: data.plan.draft_revision }); onData(updated); setMessage('Structured plan approved for this draft revision.') }
    catch (cause) { failure(cause); await onReload() }
    finally { setBusy('') }
  }
  async function generate(instructionId: string) {
    setBusy(`generate:${instructionId}`); setError(''); setMessage(''); setPlaybackError('')
    try { await api.generateAudio(data.plan.id, { expected_revision: data.plan.draft_revision, instruction_id: instructionId }); await onReload(); setMessage('Audio generated. Play it through before approving.') }
    catch (cause) { failure(cause) }
    finally { setBusy('') }
  }
  async function play(asset: AudioAsset) {
    const script = useMock ? instructions.find(({ inst }) => inst.id === asset.instruction_id)?.inst.spoken_script : null
    if (script && canSpeakTamil()) {
      audioRef.current?.pause(); setPlaybackError(''); setPlayingId(asset.id)
      speakTamil(script, () => { setHeard(previous => new Set(previous).add(asset.id)); setPlayingId(null) }, () => { setPlayingId(null); setPlaybackError('The browser voice failed. Try again.') })
      return
    }
    if (!asset.url || !audioRef.current) { setPlaybackError('This recording has no playable file. Generate it again.'); return }
    cancelSpeech(); setPlaybackError(''); setPlayingId(asset.id)
    audioRef.current.src = asset.url
    try { await audioRef.current.play() } catch { setPlayingId(null); setPlaybackError('Playback failed. Check the recording or generate it again.') }
  }
  async function approve(asset: AudioAsset) {
    setBusy(`approve:${asset.id}`); setError(''); setMessage('')
    try { await api.approveAudio(asset.id, { expected_revision: data.plan.draft_revision }); await onReload(); setMessage('Recording approved for this draft revision.') }
    catch (cause) { failure(cause) }
    finally { setBusy('') }
  }
  async function publish() {
    setBusy('publishing'); setError(''); setMessage(''); setPublishAttempted(true)
    try { const result = await api.publish(data.plan.id, { expected_revision: data.plan.draft_revision }); await onReload(); setMessage(`Published version ${result.version_number}.`) }
    catch (cause) { failure(cause); await onReload() }
    finally { setBusy('') }
  }

  return <div className="f4-shell">
    {reviewDirty && <p className="review-banner"><AlertCircle size={18}/> Save or discard review edits before approving, generating audio, or publishing.</p>}
    {error && <div className="error-box" role="alert">{error}{stale && <button type="button" className="inline-action" onClick={() => { setError(''); setStale(false); void onReload() }}><RefreshCw size={15}/> Reload latest plan</button>}</div>}
    {message && <p className="success-box" role="status"><Check size={17}/>{message}</p>}
    {part !== 'voice' && <section className="content-card approval-card" aria-labelledby="approval-title"><div className="f4-heading"><span className="f4-icon"><ShieldCheck size={22}/></span><div><span className="eyebrow">Step 3 · professional approval</span><h2 id="approval-title">Approve the reviewed plan</h2></div></div><p>Confirm that every medicine, instruction, package photograph, and spoken script matches the source before recording audio.</p>
      {data.blocking_issues.length > 0 && <div className="blocking-list"><strong>{data.blocking_issues.length} review items remain</strong><ul>{data.blocking_issues.map((issue, index) => <li key={`${issue.field_id}:${issue.code}:${index}`}><span>{display(issue.code)}</span><code>{issue.field_id}</code></li>)}</ul></div>}
      {approvedPlan ? <span className="approved-mark"><Check size={17}/> Approved revision {data.plan.draft_revision}</span> : <button type="button" className="button" disabled={!!busy || reviewDirty} onClick={() => void verifyPlan()}>{busy === 'verifying' ? <LoaderCircle className="spin" size={17}/> : <ShieldCheck size={17}/>} Approve plan</button>}
    </section>}

    {part !== 'approve' && <section className="content-card audio-card" aria-labelledby="audio-title"><div className="f4-heading"><span className="f4-icon"><Headphones size={22}/></span><div><span className="eyebrow">Step 4 · recording review</span><h2 id="audio-title">Instruction audio</h2></div></div><p>Generate each recording, play it through, then approve it for this revision. Edit a script in the review section above before generating.</p>
      {useMock && <p className="fixture-warning"><AlertCircle size={17}/> Preview mode has no voice service. If your browser has a Tamil voice, Play preview reads the script with it as a stand-in; otherwise it plays a short test tone. Neither is the ElevenLabs recording. Mock publication only simulates the workflow and is not for patient use.</p>}
      {playbackError && <p role="alert" className="error-box">{playbackError}</p>}
      <audio ref={audioRef} preload="none" onEnded={() => { if (playingId) setHeard(previous => new Set(previous).add(playingId)); setPlayingId(null) }} onError={() => { if (playingId) { setPlaybackError('Playback failed. Check the recording or generate it again.'); setPlayingId(null) } }} aria-label="Instruction audio preview"/>
      {instructions.length === 0 && <p className="empty-inline">Add and save a medicine instruction before generating audio.</p>}
      {instructions.map(({ med, inst }, index) => { const asset = currentAsset(inst.id); const isApproved = asset?.status === 'approved'; return <article className="audio-row" key={inst.id}><div className="audio-row-head"><span className="instruction-number">Recording {index + 1}</span><strong>{med.medicine_name || `Medicine ${index + 1}`}</strong>{isApproved && <span className="approved-mark"><Check size={15}/> Approved</span>}</div><div className="script-box"><span>Reviewed script</span><p>{inst.spoken_script || 'No script saved yet.'}</p></div><div className="audio-meta"><span>Provider: {asset?.provider || 'not generated'}</span><span>Revision: {asset?.draft_revision ?? '—'}</span><span>Status: {asset?.status || 'pending'}</span></div><div className="audio-actions"><button type="button" className="button button-outline" disabled={!approvedPlan || published || reviewDirty || !!busy || !inst.spoken_script || isApproved} onClick={() => void generate(inst.id)}>{busy === `generate:${inst.id}` ? <LoaderCircle className="spin" size={16}/> : <Volume2 size={16}/>} Generate</button><button type="button" className="button button-outline" disabled={!asset?.url || !!busy} onClick={() => asset && void play(asset)}><Play size={16}/> {playingId === asset?.id ? 'Playing…' : 'Play preview'}</button><button type="button" className="button" disabled={!asset || asset.status !== 'generated' || !heard.has(asset.id) || reviewDirty || !!busy} onClick={() => asset && void approve(asset)}>{busy === `approve:${asset?.id}` ? <LoaderCircle className="spin" size={16}/> : <Check size={16}/>} Approve audio</button></div>{asset?.status === 'generated' && !heard.has(asset.id) && <p className="field-help">Play the entire recording to enable approval.</p>}</article> })}
    </section>}

    {part !== 'approve' && <section className="content-card publish-card" aria-labelledby="publish-title"><div className="f4-heading"><span className="f4-icon"><ShieldCheck size={22}/></span><div><span className="eyebrow">Step 5 · publication</span><h2 id="publish-title">Publish for patient view</h2></div></div><p>Publication checks the latest revision, professional approval, package identities, and matching approved recordings.</p>
      {durationPresent && <p className="duration-note"><AlertCircle size={18}/> Explain the duration to the patient in person. Duration is not shown or spoken in the patient plan.</p>}
      {publishAttempted && !published && <div className="blocking-list"><strong>Publication is blocked until every requirement is met.</strong><ul>{data.blocking_issues.map((issue, index) => <li key={`${issue.field_id}:${issue.code}:${index}`}><span>{display(issue.code)}</span><code>{issue.field_id}</code></li>)}{instructions.filter(({ inst }) => !data.audio.some(asset => asset.instruction_id === inst.id && asset.draft_revision === data.plan.draft_revision && asset.status === 'approved')).map(({ inst }) => <li key={inst.id}><span>Matching approved recording missing</span><code>{inst.id}</code></li>)}</ul></div>}
      {published ? <div className="published-actions"><span className="approved-mark"><Check size={17}/> Version {data.published_version} published</span><Link to={`/patient/${data.plan.id}`} className="button">Open patient view <ArrowRight size={17}/></Link></div> : <button type="button" className="button" disabled={!!busy || reviewDirty} onClick={() => void publish()}>{busy === 'publishing' ? <LoaderCircle className="spin" size={17}/> : <ShieldCheck size={17}/>} Publish plan</button>}
    </section>}
  </div>
}
