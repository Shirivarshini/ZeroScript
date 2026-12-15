import { NavLink, Link, useNavigate } from 'react-router-dom'
import { AudioLines, BarChart3, ClipboardList, FilePlus2, HeartPulse, LayoutDashboard, LogOut, Send, ShieldCheck, Users } from 'lucide-react'
import { signOut } from './api/auth'
import { useMock } from './api/client'
import './shell.css'

const items = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/patients', label: 'Patients', icon: Users },
  { to: '/plans', label: 'Medication Plans', icon: ClipboardList, end: true },
  { to: '/plans/new', label: 'Create Plan', icon: FilePlus2 },
  { to: '/verification', label: 'Verification', icon: ShieldCheck },
  { to: '/voice', label: 'Voice Instructions', icon: AudioLines },
  { to: '/published', label: 'Published Plans', icon: Send },
  { to: '/results', label: 'Comprehension Results', icon: BarChart3 },
]

export function Shell({ children }: { children: React.ReactNode }) {
  const navigate = useNavigate()
  return <div className="app-shell">
    <aside className="sidebar">
      <Link to="/" className="brand" aria-label="ZeroScript, dashboard"><span className="brand-mark"><HeartPulse size={21} strokeWidth={2.4}/></span><span>Zero<span className="brand-accent">Script</span></span></Link>
      <nav aria-label="Pharmacist workspace" className="side-nav">
        <span className="side-label">Pharmacist workspace</span>
        {items.map(({ to, label, icon: Icon, end }) => <NavLink key={to} to={to} end={end} className={({ isActive }) => `side-link${isActive ? ' active' : ''}`}><Icon size={18} aria-hidden="true"/><span>{label}</span></NavLink>)}
      </nav>
      <div className="side-foot">
        <button type="button" className="side-link side-signout" onClick={() => { void signOut().finally(() => navigate('/login')) }}><LogOut size={18} aria-hidden="true"/><span>Sign out</span></button>
      </div>
    </aside>
    <div className="shell-main">{useMock && <div className="mode-note shell-mode"><span className="mode-light"/><strong>Preview mode</strong><span>Fictional sample data. No real server is connected.</span></div>}{children}</div>
  </div>
}
