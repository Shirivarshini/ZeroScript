import { useEffect, useState } from 'react'
import { BrowserRouter, Link, Navigate, Route, Routes, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, ArrowRight, AudioLines, ClipboardCheck, FileImage, FilePlus2, HeartPulse, LoaderCircle, LockKeyhole, Moon, ShieldCheck, Sparkles, Sun } from 'lucide-react'
import { api, useMock } from './api/client'
import { signIn, signOut, supabase } from './api/auth'
import PlanEditor from './PlanEditor'
import AudioPublish from './AudioPublish'
import PatientPlan from './PatientPlan'
import './f3.css'
import './f4.css'
import type { components } from './types/api'

type PlanSummary = components['schemas']['PlanSummary']
type PlanResponse = components['schemas']['PlanResponse']

function Header() {
  return <header className="site-header"><div className="site-header-inner">
    <Link to="/" className="brand" aria-label="ZeroScript, plans home"><span className="brand-mark"><HeartPulse size={21} strokeWidth={2.4}/></span><span>Zero<span className="brand-accent">Script</span></span></Link>
    <nav className="top-nav" aria-label="Main navigation"><Link to="/">Plans</Link><Link to="/login" className="nav-access"><LockKeyhole size={16}/> Pharmacist access</Link></nav>
  </div></header>
}
function Layout({ children }: { children: React.ReactNode }) { return <><Header/>{children}<footer className="site-footer"><span>ZeroScript</span><span>Fictional sample data for interface development</span></footer></> }
function ErrorMessage({ message }: { message: string }) { return <p role="alert" className="error-box">{message}</p> }
function RequireAuth({ children }: { children: React.ReactNode }) {
  const [authenticated, setAuthenticated] = useState<boolean | null>(useMock ? true : supabase ? null : false)
  useEffect(() => {
    if (useMock) return
    if (!supabase) return
    let active = true
    supabase.auth.getSession().then(({ data }) => { if (active) setAuthenticated(!!data.session) })
    const { data: listener } = supabase.auth.onAuthStateChange((_event, session) => { if (active) setAuthenticated(!!session) })
    return () => { active = false; listener.subscription.unsubscribe() }
  }, [])
  if (authenticated === null) return <Layout><main className="page"><div className="loading"><LoaderCircle className="spin"/> Checking access</div></main></Layout>
  return authenticated ? <>{children}</> : <Navigate to="/login" replace/>
}

function Dashboard() {
  const navigate = useNavigate()
  const [plans, setPlans] = useState<PlanSummary[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [reference, setReference] = useState('')
  const [creating, setCreating] = useState(false)
  const [createError, setCreateError] = useState('')
  useEffect(() => { api.listPlans().then(setPlans).catch((cause: unknown) => setError(cause instanceof Error ? cause.message : 'Could not load plans')).finally(() => setLoading(false)) }, [])
  const attention = plans.filter(plan => plan.status !== 'published').length
  return <Layout><main className="page">
    <section className="hero"><div className="hero-copy"><span className="eyebrow light">Pharmacist workspace <span className="eyebrow-dot"/> Plan review</span><h1>Clear instructions.<br/><em>Confident care.</em></h1><p>Turn a prescription into a visual, spoken plan that a pharmacist reviews before anyone sees it.</p><div className="hero-actions"><a className="button button-light" href="#plans">View plans <ArrowRight size={18}/></a><span className="hero-note"><ShieldCheck size={18}/> Review before release</span></div></div><div className="hero-art" aria-hidden="true"><div className="art-orbit orbit-one"/><div className="art-orbit orbit-two"/><div className="art-card card-back"><Moon size={34}/><span className="art-pill"/></div><div className="art-card card-front"><span className="art-sun"><Sun size={43} strokeWidth={1.6}/></span><span className="art-lines"><i/><i/><i/></span><span className="art-play"><AudioLines size={27}/></span></div><span className="art-spark"><Sparkles size={26}/></span></div></section>
    {useMock && <div className="mode-note"><span className="mode-light"/><strong>Preview mode</strong><span>Showing fictional sample data while the live API is being connected.</span></div>}
    <section id="plans" className="workspace-section" aria-labelledby="plans-title"><div className="section-head"><div><span className="eyebrow">Your workspace</span><h2 id="plans-title">Plans in progress</h2><p>Open a plan to review its source and next steps.</p></div><span className="total-chip">{plans.length} {plans.length === 1 ? 'plan' : 'plans'}</span></div>
      <form className="create-plan" onSubmit={async event => { event.preventDefault(); if (!reference.trim()) return; setCreating(true); setCreateError(''); try { const created = await api.createPlan({ reference_code: reference.trim() }); navigate(`/plans/${created.plan.id}`) } catch (cause) { setCreateError(cause instanceof Error ? cause.message : 'Could not create plan') } finally { setCreating(false) } }}><div><label htmlFor="reference-code">Create a plan</label><p>Use a reference code without patient names or other identifying details.</p></div><input id="reference-code" value={reference} maxLength={64} required placeholder="e.g. DEMO-002" onChange={event => setReference(event.target.value)}/><button className="button" type="submit" disabled={creating}>{creating ? 'Creating…' : 'Create plan'} <PlusIcon/></button></form>
      {createError && <ErrorMessage message={createError}/>}
      <div className="summary-grid"><div className="summary-card"><span className="summary-icon sage"><FilePlus2 size={23}/></span><div><strong>{plans.length}</strong><span>Total plans</span></div></div><div className="summary-card"><span className="summary-icon peach"><ClipboardCheck size={23}/></span><div><strong>{attention}</strong><span>Need attention</span></div></div></div>
      {error && <ErrorMessage message={error}/ >}
      <div className="list-card"><div className="list-header"><span>Reference</span><span>Status</span><span>Revision</span><span className="sr-only">Open</span></div>
        {loading && <div className="loading"><LoaderCircle size={24} className="spin"/> Loading plans</div>}
        {!loading && !error && plans.length === 0 && <div className="empty"><FileImage size={34}/><strong>No plans yet</strong><span>Plans will appear here when created.</span></div>}
        {plans.map(plan => <Link className="plan-row" to={`/plans/${plan.id}`} key={plan.id}><span className="plan-ref"><span className="plan-icon"><FileImage size={22}/></span><span><strong>{plan.reference_code}</strong><small>Medicine plan</small></span></span><span><span className={`status status-${plan.status}`}>{plan.status.replaceAll('_', ' ')}</span></span><span className="revision">{String(plan.draft_revision).padStart(2, '0')}</span><span className="row-arrow"><ArrowRight size={19}/></span></Link>)}
      </div></section></main></Layout>
}
function PlusIcon() { return <FilePlus2 size={17}/> }
function Login() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [signedIn, setSignedIn] = useState(false)
  useEffect(() => { if (supabase) void supabase.auth.getSession().then(({ data }) => setSignedIn(!!data.session)) }, [])
  return <Layout><main className="page narrow"><Link to="/" className="back"><ArrowLeft size={18}/> Back to plans</Link><div className="feature-icon"><LockKeyhole size={28}/></div><span className="eyebrow">Pharmacist access</span><h1 className="page-title">Sign in</h1>
    {useMock ? <><p className="lead">Preview mode uses fictional data. No account is needed to explore the review flow.</p><Link className="button" to="/">View sample plans <ArrowRight size={18}/></Link></> : !supabase ? <ErrorMessage message="Supabase is not configured. Add the public URL and anon key to the frontend environment."/> : signedIn ? <><p className="lead">You are signed in.</p><div className="auth-actions"><Link className="button" to="/">Open plans</Link><button type="button" className="button button-outline" onClick={() => void signOut().then(() => setSignedIn(false)).catch(cause => setError(cause instanceof Error ? cause.message : 'Could not sign out'))}>Sign out</button></div></> : <form className="login-form" onSubmit={async event => { event.preventDefault(); setBusy(true); setError(''); try { await signIn(email, password); navigate('/') } catch (cause) { setError(cause instanceof Error ? cause.message : 'Sign-in failed') } finally { setBusy(false) } }}><label className="field"><span>Email</span><input type="email" autoComplete="username" required value={email} onChange={event => setEmail(event.target.value)}/></label><label className="field"><span>Password</span><input type="password" autoComplete="current-password" required value={password} onChange={event => setPassword(event.target.value)}/></label><button className="button" type="submit" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button></form>}
    {error && <ErrorMessage message={error}/>}
  </main></Layout>
}

function Plan() {
  const { id = '' } = useParams()
  const [data, setData] = useState<PlanResponse | null>(null)
  const [error, setError] = useState('')
  const [resetKey, setResetKey] = useState(0)
  const [reviewDirty, setReviewDirty] = useState(false)
  async function reload() { try { setError(''); setData(await api.getPlan(id)); setResetKey(value => value + 1); setReviewDirty(false) } catch (cause) { setError(cause instanceof Error ? cause.message : 'Could not load plan') } }
  useEffect(() => { void api.getPlan(id).then(setData).catch((cause: unknown) => setError(cause instanceof Error ? cause.message : 'Could not load plan')) }, [id])
  const activeStage = data?.plan.status === 'published' || data?.plan.status === 'ready_to_publish' ? 'publish' : data?.plan.status === 'verified' || data?.plan.status === 'audio_pending' ? 'audio' : 'review'
  return <Layout><main className="page"><Link to="/" className="back"><ArrowLeft size={18}/> All plans</Link>{error && <ErrorMessage message={error}/ >}{!data && !error && <div className="loading"><LoaderCircle size={24} className="spin"/> Loading plan</div>}{data && <>
    <div className="plan-heading"><div><span className="eyebrow">Medicine plan / {data.plan.reference_code}</span><h1 className="page-title">{data.plan.status === 'published' ? 'Published plan' : 'Review overview'}</h1><p className="lead">{data.plan.status === 'published' ? `Version ${data.published_version} is available for patient view.` : 'Check every field and package before approval.'}</p></div><span className={`status status-${data.plan.status}`}>{data.plan.status.replaceAll('_', ' ')}</span></div>
    <div className="plan-metrics"><div><span>Medicines</span><strong>{data.plan.medications.length}</strong></div><div><span>Review items</span><strong>{data.blocking_issues.length}</strong></div><div><span>Draft revision</span><strong>{String(data.plan.draft_revision).padStart(2, '0')}</strong></div></div>
    <nav className="stage-track" aria-label="Plan stages"><span><FileImage size={18}/> Upload</span><span className={activeStage === 'review' ? 'active' : ''}><ClipboardCheck size={18}/> Review</span><span className={activeStage === 'audio' ? 'active' : ''}><AudioLines size={18}/> Audio</span><span className={activeStage === 'publish' ? 'active' : ''}><ShieldCheck size={18}/> Publish</span></nav>
    <PlanEditor key={`${data.plan.id}:${resetKey}`} data={data} onData={setData} onReload={reload} onDirtyChange={setReviewDirty}/>
    <AudioPublish data={data} reviewDirty={reviewDirty} onData={setData} onReload={reload}/>
    {data.plan.status === 'published' && <div className="actions"><Link className="button button-outline" to={`/plans/${id}/results`}>Check results</Link></div>}
  </>}</main></Layout>
}
function Placeholder({ kind }: { kind: 'check' | 'results' }) { const { id = '' } = useParams(); const name = { check: 'Show Me', results: 'Check results' }[kind]; return <Layout><main className="page narrow"><Link className="back" to={`/plans/${id}`}><ArrowLeft size={18}/> Back to plan</Link><div className="feature-icon"><Sparkles size={28}/></div><span className="eyebrow">Next stage</span><h1 className="page-title">{name}</h1><p className="lead">This route is ready. The full interface is scheduled for F6.</p></main></Layout> }
function App() { return <BrowserRouter><Routes><Route path="/" element={<RequireAuth><Dashboard/></RequireAuth>}/><Route path="/login" element={<Login/>}/><Route path="/plans/:id" element={<RequireAuth><Plan/></RequireAuth>}/><Route path="/plans/:id/results" element={<RequireAuth><Placeholder kind="results"/></RequireAuth>}/><Route path="/patient/:id" element={<RequireAuth><PatientPlan/></RequireAuth>}/><Route path="/patient/:id/check" element={<RequireAuth><Placeholder kind="check"/></RequireAuth>}/><Route path="*" element={<Navigate to="/" replace/>}/></Routes></BrowserRouter> }
export default App
