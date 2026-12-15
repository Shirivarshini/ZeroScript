import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, FileImage, FilePlus2, LoaderCircle, RotateCcw } from 'lucide-react'
import { api } from './api/client'
import { Shell } from './Shell'
import type { components } from './types/api'

export type PlanSummary = components['schemas']['PlanSummary']

export function statusOf(plan: PlanSummary) { return plan.archived ? 'archived' : plan.status }
export function statusLabel(value: string) { return value.replaceAll('_', ' ') }
export function ErrorBox({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return <p role="alert" className="error-box">{message}{onRetry && <> <button type="button" className="button button-outline" onClick={onRetry}><RotateCcw size={15}/> Retry</button></>}</p>
}
export function PageFrame({ eyebrow, title, intro, actions, children }: { eyebrow: string; title: string; intro?: string; actions?: React.ReactNode; children: React.ReactNode }) {
  return <Shell><main className="page"><header className="page-head"><div><span className="eyebrow">{eyebrow}</span><h1>{title}</h1>{intro && <p>{intro}</p>}</div>{actions}</header>{children}</main></Shell>
}
export function usePlans() {
  const [plans, setPlans] = useState<PlanSummary[] | null>(null)
  const [error, setError] = useState('')
  const [tick, setTick] = useState(0)
  useEffect(() => {
    let active = true
    void api.listPlans().then(data => { if (active) setPlans(data) }).catch((cause: unknown) => { if (active) setError(cause instanceof Error ? cause.message : 'Could not load plans') })
    return () => { active = false }
  }, [tick])
  return { plans, error, reload: () => { setError(''); setPlans(null); setTick(value => value + 1) } }
}

function PlanRows({ plans, linkFor, empty }: { plans: PlanSummary[]; linkFor: (plan: PlanSummary) => string; empty: string }) {
  if (plans.length === 0) return <div className="list-card"><div className="empty"><FileImage size={34}/><strong>{empty}</strong></div></div>
  return <div className="list-card"><div className="list-header"><span>Reference</span><span>Status</span><span>Revision</span><span className="sr-only">Open</span></div>
    {plans.map(plan => <Link className="plan-row" to={linkFor(plan)} key={plan.id}><span className="plan-ref"><span className="plan-icon"><FileImage size={22}/></span><span><strong>{plan.reference_code}</strong><small>{plan.published_version ? `Published version ${plan.published_version}` : 'Not published'}</small></span></span><span><span className={`status status-${statusOf(plan)}`}>{statusLabel(statusOf(plan))}</span></span><span className="revision">{String(plan.draft_revision).padStart(2, '0')}</span><span className="row-arrow"><ArrowRight size={19}/></span></Link>)}
  </div>
}
function Loading({ label }: { label: string }) { return <div className="loading"><LoaderCircle size={24} className="spin"/> {label}</div> }

const needsVerification = (plan: PlanSummary) => !plan.archived && ['draft', 'review_required'].includes(plan.status)
const needsVoice = (plan: PlanSummary) => !plan.archived && ['verified', 'audio_pending', 'ready_to_publish'].includes(plan.status)
const isPublished = (plan: PlanSummary) => !plan.archived && plan.status === 'published'

export function Dashboard() {
  const { plans, error, reload } = usePlans()
  const active = plans?.filter(plan => !plan.archived) ?? []
  const stats = [
    { label: 'Active plans', value: active.length, to: '/plans' },
    { label: 'Awaiting verification', value: active.filter(needsVerification).length, to: '/verification' },
    { label: 'Awaiting voice approval or publishing', value: active.filter(needsVoice).length, to: '/voice' },
    { label: 'Published', value: active.filter(isPublished).length, to: '/published' },
  ]
  const attention = active.filter(plan => !isPublished(plan)).slice(0, 5)
  return <PageFrame eyebrow="Pharmacist workspace" title="Dashboard" intro="Where every plan stands, and what needs a pharmacist next." actions={<Link className="button" to="/plans/new"><FilePlus2 size={17}/> Create plan</Link>}>
    {error && <ErrorBox message={error} onRetry={reload}/>}
    {!plans && !error && <Loading label="Loading plans"/>}
    {plans && <>
      <div className="stat-grid">{stats.map(item => <div className="stat-card" key={item.label}><strong>{item.value}</strong><span>{item.label}</span><Link to={item.to}>Open</Link></div>)}</div>
      <section aria-labelledby="attention-title"><div className="section-head"><div><h2 id="attention-title">Plans in progress</h2><p>Open a plan to continue where it stopped.</p></div></div>
        <div style={{ marginTop: 16 }}><PlanRows plans={attention} linkFor={plan => `/plans/${plan.id}`} empty="Nothing in progress"/></div></section>
    </>}
  </PageFrame>
}

type Filter = 'all' | 'draft' | 'verification' | 'voice' | 'published' | 'archived'
export function PlansPage() {
  const { plans, error, reload } = usePlans()
  const [filter, setFilter] = useState<Filter>('all')
  const tests: Record<Filter, (plan: PlanSummary) => boolean> = { all: plan => !plan.archived, draft: plan => !plan.archived && plan.status === 'draft', verification: needsVerification, voice: needsVoice, published: isPublished, archived: plan => plan.archived }
  const labels: Record<Filter, string> = { all: 'All', draft: 'Draft', verification: 'Review required', voice: 'Voice and publishing', published: 'Published', archived: 'Archived' }
  const shown = plans?.filter(tests[filter]) ?? []
  return <PageFrame eyebrow="Pharmacist workspace" title="Medication Plans" intro="Every plan, by stage. Archived plans are kept for the record and cannot be reopened." actions={<Link className="button" to="/plans/new"><FilePlus2 size={17}/> Create plan</Link>}>
    <div className="filter-row" role="group" aria-label="Filter plans">{(Object.keys(labels) as Filter[]).map(key => <button type="button" key={key} className="filter-chip" aria-pressed={filter === key} onClick={() => setFilter(key)}>{labels[key]}{plans ? ` (${plans.filter(tests[key]).length})` : ''}</button>)}</div>
    {error && <ErrorBox message={error} onRetry={reload}/>}
    {!plans && !error && <Loading label="Loading plans"/>}
    {plans && <PlanRows plans={shown} linkFor={plan => `/plans/${plan.id}`} empty="No plans in this view"/>}
  </PageFrame>
}

export function QueuePage({ eyebrow, title, intro, filter, destination, empty }: { eyebrow: string; title: string; intro: string; filter: (plan: PlanSummary) => boolean; destination: (plan: PlanSummary) => string; empty: string }) {
  const { plans, error, reload } = usePlans()
  return <PageFrame eyebrow={eyebrow} title={title} intro={intro}>
    {error && <ErrorBox message={error} onRetry={reload}/>}
    {!plans && !error && <Loading label="Loading plans"/>}
    {plans && <PlanRows plans={plans.filter(filter)} linkFor={destination} empty={empty}/>}
  </PageFrame>
}
export const VerificationPage = () => <QueuePage eyebrow="Pharmacist workspace" title="Verification" intro="Check extracted fields against the prescription, match each package photo, confirm medicine identity, then approve." filter={needsVerification} destination={plan => `/plans/${plan.id}/verify`} empty="Nothing waiting for verification"/>
export const VoicePage = () => <QueuePage eyebrow="Pharmacist workspace" title="Voice Instructions" intro="Generate the Tamil recordings, listen to each one, approve it, then publish." filter={needsVoice} destination={plan => `/plans/${plan.id}/voice`} empty="No verified plans are waiting for recordings"/>
export const PublishedPage = () => <QueuePage eyebrow="Pharmacist workspace" title="Published Plans" intro="Plans patients can see. Open one to show it to the patient, view results, or archive it." filter={isPublished} destination={plan => `/plans/${plan.id}`} empty="No plans are published yet"/>

export function PatientsPage() {
  const { plans, error, reload } = usePlans()
  const groups = new Map<string, PlanSummary[]>()
  for (const plan of plans ?? []) groups.set(plan.reference_code, [...(groups.get(plan.reference_code) ?? []), plan])
  const rows = [...groups.entries()]
  return <PageFrame eyebrow="Pharmacist workspace" title="Patients" intro="Patients are identified by reference code only. ZeroScript stores no names, so use a code you can match to your own records.">
    {error && <ErrorBox message={error} onRetry={reload}/>}
    {!plans && !error && <Loading label="Loading patients"/>}
    {plans && (rows.length === 0 ? <div className="list-card"><div className="empty"><FileImage size={34}/><strong>No patients yet</strong><span>Create a plan with a reference code to add one.</span></div></div> :
      <div className="list-card"><div className="list-header"><span>Reference</span><span>Plans</span><span>Latest status</span><span className="sr-only">Open</span></div>
        {rows.map(([reference, list]) => { const latest = list.find(plan => isPublished(plan)) ?? list.find(plan => !plan.archived) ?? list[0]; return <Link className="plan-row" key={reference} to={`/plans/${latest.id}`}><span className="plan-ref"><span className="plan-icon"><FileImage size={22}/></span><span><strong>{reference}</strong><small>{list.filter(plan => !plan.archived).length} active</small></span></span><span className="revision">{list.length}</span><span><span className={`status status-${statusOf(latest)}`}>{statusLabel(statusOf(latest))}</span></span><span className="row-arrow"><ArrowRight size={19}/></span></Link> })}
      </div>)}
  </PageFrame>
}

export function CreatePlanPage() {
  const navigate = useNavigate()
  const [reference, setReference] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  return <PageFrame eyebrow="Pharmacist workspace" title="Create Plan" intro="Start with a reference code. Then upload the prescription on the next screen.">
    <form className="content-card create-plan" style={{ maxWidth: 640 }} onSubmit={async event => { event.preventDefault(); if (!reference.trim()) return; setBusy(true); setError(''); try { const created = await api.createPlan({ reference_code: reference.trim() }); navigate(`/plans/${created.plan.id}/verify`) } catch (cause) { setError(cause instanceof Error ? cause.message : 'Could not create plan') } finally { setBusy(false) } }}>
      <div><label htmlFor="reference-code">Reference code</label><p>Use a code without patient names or other identifying details.</p></div>
      <input id="reference-code" value={reference} maxLength={64} required placeholder="e.g. DEMO-002" onChange={event => setReference(event.target.value)}/>
      <button className="button" type="submit" disabled={busy}>{busy ? 'Creating…' : 'Create plan'} <FilePlus2 size={17}/></button>
    </form>
    {error && <ErrorBox message={error}/>}
  </PageFrame>
}
