import { Link } from 'react-router-dom'
import { ClipboardCheck, Pill, Sun } from 'lucide-react'

export function PatientNav({ id, current }: { id: string; current: 'plan' | 'instructions' | 'check' }) {
  const items = [
    { key: 'plan', to: `/patient/${id}`, label: 'My medication plan', icon: Sun },
    { key: 'instructions', to: `/patient/${id}/instructions`, label: 'Medicine instructions', icon: Pill },
    { key: 'check', to: `/patient/${id}/check`, label: 'Go to Show Me', icon: ClipboardCheck },
  ] as const
  return <nav className="patient-nav" aria-label="Patient pages">{items.map(({ key, to, label, icon: Icon }) => <Link key={key} to={to} className={`patient-nav-link${current === key ? ' current' : ''}`} aria-label={label} aria-current={current === key ? 'page' : undefined}><Icon size={30} aria-hidden="true"/></Link>)}</nav>
}
