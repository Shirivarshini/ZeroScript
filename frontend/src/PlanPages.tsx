import { useEffect, useState } from 'react'
import { Link, NavLink, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, Archive, AudioLines, BarChart3, ClipboardCheck, Eye, FileImage, LoaderCircle, ShieldCheck, Upload } from 'lucide-react'
import { api } from './api/client'
import PlanEditor from './PlanEditor'
import AudioPublish from './AudioPublish'
import { ErrorBox, statusLabel } from './Pages'
import { Shell } from './Shell'
import type { components } from './types/api'

type PlanResponse = components['schemas']['PlanResponse']
type Version = components['schemas']['PublishedVersion']

function VersionHistory({ id, published }: { id: string; published: number | null | undefined }) {
  const [versions, setVersions] = useState<Version[] | null>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => { let active = true; void api.listVersions(id).then(value => { if (active) setVersions(value) }).catch(() => { if (active) setFailed(true) }); return () => { active = false } }, [id, published])
  return <section className="content-card" style={{ marginTop: 20 }} aria-labelledby="versions-title"><h2 id="versions-title">Published versions</h2>
    {failed && <p role="alert" className="error-box">Could not load version history.</p>}
    {!versions && !failed && <p className="empty-inline">Loading versions…</p>}
    {versions?.length === 0 && <p className="empty-inline">Nothing published yet. Each publication is saved as a version that never changes.</p>}
    {versions && versions.length > 0 && <div className="result-table-wrap"><table className="result-table"><thead><tr><th>Version</th><th>From draft revision</th><th>Medicines</th><th>Recordings</th></tr></thead><tbody>{versions.map(version => <tr key={version.version_number}><th scope="row">{version.version_number}{version.version_number === published ? ' (current)' : ''}</th><td>{version.draft_revision}</td><td>{version.medicine_count}</td><td>{version.instruction_count}</td></tr>)}</tbody></table></div>}
  </section>
}

function stageOf(status: string) { return status === 'published' || status === 'ready_to_publish' ? 'publish' : status === 'verified' || status === 'audio_pending' ? 'audio' : 'review' }

function PlanFrame({ children }: { children: (ctx: { data: PlanResponse; setData: (value: PlanResponse) => void; reload: () => Promise<void>; resetKey: number }) => React.ReactNode }) {
  const { id = '' } = useParams()
  const [data, setData] = useState<PlanResponse | null>(null)
  const [error, setError] = useState('')
  const [resetKey, setResetKey] = useState(0)
  async function reload() { try { setError(''); setData(await api.getPlan(id)); setResetKey(value => value + 1) } catch (cause) { setError(cause instanceof Error ? cause.message : 'Could not load plan') } }
  useEffect(() => { let active = true; void api.getPlan(id).then(value => { if (active) setData(value) }).catch((cause: unknown) => { if (active) setError(cause instanceof Error ? cause.message : 'Could not load plan') }); return () => { active = false } }, [id])
  const published = data?.plan.status === 'published'
  const stage = data ? stageOf(data.plan.status) : 'review'
  return <Shell><main className="page"><Link to="/plans" className="back"><ArrowLeft size={18}/> All plans</Link>
    {error && <ErrorBox message={error}/>}
    {!data && !error && <div className="loading"><LoaderCircle size={24} className="spin"/> Loading plan</div>}
    {data && <>
      <div className="plan-heading"><div><span className="eyebrow">Medicine plan / {data.plan.reference_code}</span><h1 className="page-title">{data.archived ? 'Archived plan' : published ? 'Published plan' : 'Review overview'}</h1><p className="lead">{data.archived ? 'This plan is archived. Patients can no longer open it.' : published ? `Version ${data.published_version} is available for patient view.` : 'Check every field and package before approval.'}</p></div><span className={`status status-${data.archived ? 'archived' : data.plan.status}`}>{statusLabel(data.archived ? 'archived' : data.plan.status)}</span></div>
      <nav className="plan-tabs" aria-label="Plan sections"><NavLink to={`/plans/${id}`} end>Overview</NavLink><NavLink to={`/plans/${id}/upload`}>Upload</NavLink><NavLink to={`/plans/${id}/verify`}>Verification</NavLink><NavLink to={`/plans/${id}/voice`}>Voice instructions</NavLink>{published && !data.archived && <NavLink to={`/plans/${id}/results`}>Results</NavLink>}</nav>
      <nav className="stage-track" aria-label="Plan stages"><span><FileImage size={18}/> Upload</span><span className={stage === 'review' ? 'active' : ''}><ClipboardCheck size={18}/> Review</span><span className={stage === 'audio' ? 'active' : ''}><AudioLines size={18}/> Audio</span><span className={stage === 'publish' ? 'active' : ''}><ShieldCheck size={18}/> Publish</span></nav>
      {children({ data, setData, reload, resetKey })}
    </>}
  </main></Shell>
}

export function PlanOverview() {
  const { id = '' } = useParams()
  const navigate = useNavigate()
  const [archiveError, setArchiveError] = useState('')
  return <PlanFrame>{({ data }) => {
    const published = data.plan.status === 'published' && !data.archived
    return <>
      <div className="plan-metrics"><div><span>Medicines</span><strong>{data.plan.medications.length}</strong></div><div><span>Review items</span><strong>{data.blocking_issues.length}</strong></div><div><span>Draft revision</span><strong>{String(data.plan.draft_revision).padStart(2, '0')}</strong></div></div>
      <section className="content-card" aria-labelledby="meds-title"><div className="card-head"><h2 id="meds-title">Medicines</h2><span className="count-circle">{data.plan.medications.length}</span></div>
        {data.plan.medications.length === 0 && <p className="empty-inline">No medicines yet. Upload a prescription or enter them in Verification.</p>}
        {data.plan.medications.map((med, index) => <div className="medicine-row" key={med.id}><span className="medicine-number">{String(index + 1).padStart(2, '0')}</span><div><h3 style={{ margin: 0, fontSize: '.95rem' }}>{med.medicine_name || 'Name needed'}</h3><p>{med.instructions.length} {med.instructions.length === 1 ? 'instruction' : 'instructions'}</p></div><span className={`identity ${med.identity_verified ? 'verified' : ''}`}>{med.identity_verified ? 'Identity verified' : 'Identity not verified'}</span></div>)}
      </section>
      <VersionHistory id={id} published={data.published_version}/>
      <div className="next-grid">
        <section className="content-card next-card"><Upload size={22}/><h3>Upload</h3><p>Upload the prescription image and let Gemini read it.</p><Link className="button button-outline" to={`/plans/${id}/upload`}>Open upload</Link></section>
        <section className="content-card next-card"><ShieldCheck size={22}/><h3>Verification</h3><p>Prescription, extracted fields, package photos and identity checks.</p><Link className="button button-outline" to={`/plans/${id}/verify`}>Open verification</Link></section>
        <section className="content-card next-card"><AudioLines size={22}/><h3>Voice instructions</h3><p>Generate, listen to and approve each Tamil recording, then publish.</p><Link className="button button-outline" to={`/plans/${id}/voice`}>Open voice instructions</Link></section>
        {published && <section className="content-card next-card"><Eye size={22}/><h3>Patient view</h3><p>Show the plan to the patient, then run Show Me.</p><Link className="button" to={`/patient/${id}`}>Open patient view</Link></section>}
        {published && <section className="content-card next-card"><BarChart3 size={22}/><h3>Results</h3><p>Show Me sessions for this plan.</p><Link className="button button-outline" to={`/plans/${id}/results`}>Check results</Link></section>}
      </div>
      {!data.archived && <section className="danger-zone"><h3 style={{ margin: '0 0 6px' }}>Archive this plan</h3><p style={{ margin: '0 0 12px' }}>Archiving removes it from the patient view. It cannot be undone. Results are kept.</p>{archiveError && <ErrorBox message={archiveError}/>}<button type="button" className="button button-danger" onClick={() => { if (!window.confirm('Archive this plan? Patients will no longer be able to open it, and this cannot be undone.')) return; setArchiveError(''); api.archive(id).then(() => navigate('/plans')).catch((cause: unknown) => setArchiveError(cause instanceof Error ? cause.message : 'Could not archive plan')) }}><Archive size={16}/> Archive plan</button></section>}
    </>
  }}</PlanFrame>
}

export function PlanUpload() {
  const navigate = useNavigate()
  const [dirty, setDirty] = useState(false)
  return <PlanFrame>{({ data, setData, reload, resetKey }) => data.archived ? <p className="lead">Archived plans cannot be changed.</p> : <>
    <PlanEditor key={`${data.plan.id}:${resetKey}`} mode="upload" data={data} onData={setData} onReload={reload} onDirtyChange={setDirty} onUploaded={() => navigate(`/plans/${data.plan.id}/verify`)}/>
    {!dirty && <p className="field-help" style={{ marginTop: 16 }}>{data.plan.source_file_id ? 'A prescription is already uploaded. ' : 'No image? '}<Link to={`/plans/${data.plan.id}/verify`}>{data.plan.source_file_id ? 'Go to verification' : 'Skip upload and enter the medicines manually'}</Link>.</p>}
  </>}</PlanFrame>
}

export function PlanVerify() {
  const [dirty, setDirty] = useState(false)
  return <PlanFrame>{({ data, setData, reload, resetKey }) => data.archived ? <p className="lead">Archived plans cannot be edited.</p> : <>
    <PlanEditor key={`${data.plan.id}:${resetKey}`} data={data} onData={setData} onReload={reload} onDirtyChange={setDirty}/>
    <AudioPublish data={data} reviewDirty={dirty} part="approve" onData={setData} onReload={reload}/>
    {['verified', 'audio_pending', 'ready_to_publish', 'published'].includes(data.plan.status) && <div className="actions"><Link className="button" to={`/plans/${data.plan.id}/voice`}>Continue to voice instructions</Link></div>}
  </>}</PlanFrame>
}

export function PlanVoice() {
  return <PlanFrame>{({ data, setData, reload }) => data.archived ? <p className="lead">Archived plans cannot be changed.</p> : ['draft', 'review_required'].includes(data.plan.status)
    ? <section className="content-card"><h2>Verify the plan first</h2><p>Recordings can only be made after a pharmacist approves the reviewed plan.</p><Link className="button" to={`/plans/${data.plan.id}/verify`}>Go to verification</Link></section>
    : <AudioPublish data={data} reviewDirty={false} part="voice" onData={setData} onReload={reload}/>}</PlanFrame>
}
