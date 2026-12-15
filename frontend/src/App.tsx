import { useEffect, useState } from 'react'
import { BrowserRouter, Link, Navigate, Route, Routes, useNavigate } from 'react-router-dom'
import { ArrowLeft, ArrowRight, HeartPulse, LoaderCircle, LockKeyhole } from 'lucide-react'
import { useMock } from './api/client'
import { signIn, signOut, supabase } from './api/auth'
import { Shell } from './Shell'
import { CreatePlanPage, Dashboard, PatientsPage, PlansPage, PublishedPage, VerificationPage, VoicePage } from './Pages'
import ResultsOverview from './ResultsOverview'
import { PlanOverview, PlanUpload, PlanVerify, PlanVoice } from './PlanPages'
import PatientPlan from './PatientPlan'
import ShowMe from './ShowMe'
import PatientMedicine from './PatientMedicine'
import CheckResults from './CheckResults'
import './f3.css'
import './f4.css'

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

function App() { return <BrowserRouter><Routes>
  <Route path="/" element={<RequireAuth><Dashboard/></RequireAuth>}/>
  <Route path="/login" element={<Login/>}/>
  <Route path="/patients" element={<RequireAuth><PatientsPage/></RequireAuth>}/>
  <Route path="/plans" element={<RequireAuth><PlansPage/></RequireAuth>}/>
  <Route path="/plans/new" element={<RequireAuth><CreatePlanPage/></RequireAuth>}/>
  <Route path="/plans/:id" element={<RequireAuth><PlanOverview/></RequireAuth>}/>
  <Route path="/plans/:id/upload" element={<RequireAuth><PlanUpload/></RequireAuth>}/>
  <Route path="/plans/:id/verify" element={<RequireAuth><PlanVerify/></RequireAuth>}/>
  <Route path="/plans/:id/voice" element={<RequireAuth><PlanVoice/></RequireAuth>}/>
  <Route path="/plans/:id/results" element={<RequireAuth><Shell><CheckResults/></Shell></RequireAuth>}/>
  <Route path="/results" element={<RequireAuth><ResultsOverview/></RequireAuth>}/>
  <Route path="/verification" element={<RequireAuth><VerificationPage/></RequireAuth>}/>
  <Route path="/voice" element={<RequireAuth><VoicePage/></RequireAuth>}/>
  <Route path="/published" element={<RequireAuth><PublishedPage/></RequireAuth>}/>
  <Route path="/patient/:id" element={<RequireAuth><PatientPlan/></RequireAuth>}/>
  <Route path="/patient/:id/instructions" element={<RequireAuth><PatientMedicine/></RequireAuth>}/>
  <Route path="/patient/:id/check" element={<RequireAuth><ShowMe/></RequireAuth>}/>
  <Route path="*" element={<Navigate to="/" replace/>}/>
</Routes></BrowserRouter> }
export default App
