import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { BarChart3, LoaderCircle } from 'lucide-react'
import { api } from './api/client'
import { ErrorBox, PageFrame, type PlanSummary } from './Pages'
import type { components } from './types/api'

type Result = components['schemas']['SessionResult']
type Entry = { plan: PlanSummary; results: Result[] }

export function summarize(results: Result[]) {
  const completed = results.filter(result => !!result.completed_at)
  const questions = results.flatMap(result => result.questions).filter(question => question.attempts > 0)
  const firstTry = questions.filter(question => question.first_attempt_correct).length
  const times = completed.map(result => (Date.parse(result.completed_at as string) - Date.parse(result.started_at)) / 1000).filter(value => Number.isFinite(value) && value >= 0)
  return {
    sessions: results.length, completed: completed.length, incomplete: results.length - completed.length,
    answered: questions.length, firstTry,
    accuracy: questions.length ? Math.round((firstTry / questions.length) * 100) : null,
    retries: questions.reduce((sum, question) => sum + Math.max(question.attempts - 1, 0), 0),
    help: questions.filter(question => question.needed_help).length,
    averageSeconds: times.length ? Math.round(times.reduce((sum, value) => sum + value, 0) / times.length) : null,
    byKind: (['package', 'time'] as const).map(kind => { const subset = questions.filter(question => question.kind === kind); return { kind, answered: subset.length, firstTry: subset.filter(question => question.first_attempt_correct).length } }),
  }
}
const fmtTime = (seconds: number | null) => seconds === null ? 'None yet' : `${Math.floor(seconds / 60)}m ${seconds % 60}s`
const pct = (value: number | null) => value === null ? 'None yet' : `${value}%`

function Bar({ label, value, total, warn }: { label: string; value: number; total: number; warn?: boolean }) {
  const width = total ? Math.round((value / total) * 100) : 0
  return <div className="bar-row"><span>{label}</span><div className="bar-track" role="img" aria-label={`${label}: ${value} of ${total}`}><div className={`bar-fill${warn ? ' warn' : ''}`} style={{ width: `${width}%` }}/></div><strong>{value} / {total}</strong></div>
}

export default function ResultsOverview() {
  const [entries, setEntries] = useState<Entry[] | null>(null)
  const [error, setError] = useState('')
  const [failed, setFailed] = useState(0)
  const [tick, setTick] = useState(0)
  useEffect(() => {
    let active = true
    void (async () => {
      try {
        const plans = (await api.listPlans()).filter(plan => plan.published_version)
        const settled = await Promise.allSettled(plans.map(plan => api.listResults(plan.id)))
        if (!active) return
        setFailed(settled.filter(item => item.status === 'rejected').length)
        setEntries(plans.flatMap((plan, index) => { const item = settled[index]; return item.status === 'fulfilled' ? [{ plan, results: item.value }] : [] }))
      } catch (cause) { if (active) setError(cause instanceof Error ? cause.message : 'Could not load results') }
    })()
    return () => { active = false }
  }, [tick])
  const all = useMemo(() => summarize((entries ?? []).flatMap(entry => entry.results)), [entries])
  const rows = useMemo(() => {
    const byReference = new Map<string, Result[]>()
    for (const entry of entries ?? []) byReference.set(entry.plan.reference_code, [...(byReference.get(entry.plan.reference_code) ?? []), ...entry.results])
    return [...byReference.entries()].map(([reference, results]) => ({ reference, results, ...summarize(results), last: results.map(result => result.started_at).sort().at(-1) }))
  }, [entries])
  const assist = rows.filter(row => row.help > 0)
  return <PageFrame eyebrow="Pharmacist workspace" title="Comprehension Results" intro="How patients did on Show Me. A correct answer shows the patient understood the pictures; it does not show the medicine was taken.">
    {error && <ErrorBox message={error} onRetry={() => { setError(''); setEntries(null); setTick(value => value + 1) }}/>}
    {!entries && !error && <div className="loading"><LoaderCircle size={24} className="spin"/> Loading results</div>}
    {failed > 0 && <ErrorBox message={`Results for ${failed} ${failed === 1 ? 'plan' : 'plans'} could not be loaded, so the totals below are incomplete.`} onRetry={() => { setEntries(null); setTick(value => value + 1) }}/>}
    {entries && (all.sessions === 0 ? <div className="content-card empty"><BarChart3 size={34}/><strong>No Show Me sessions yet</strong><span>Results appear after a patient starts Show Me on a published plan.</span></div> : <>
      <div className="stat-grid">
        <div className="stat-card"><strong>{all.completed}</strong><span>Completed checks</span></div>
        <div className="stat-card"><strong>{all.incomplete}</strong><span>Incomplete sessions</span></div>
        <div className="stat-card"><strong>{pct(all.accuracy)}</strong><span>First-attempt accuracy</span></div>
        <div className="stat-card"><strong>{all.retries}</strong><span>Retries</span></div>
        <div className="stat-card"><strong>{assist.length}</strong><span>{assist.length === 1 ? 'Patient needs' : 'Patients need'} assistance</span></div>
        <div className="stat-card"><strong>{fmtTime(all.averageSeconds)}</strong><span>Average completion time</span></div>
      </div>
      <section className="content-card" aria-labelledby="chart-title"><h2 id="chart-title">First-attempt answers</h2>
        <div className="bar-chart">
          <Bar label="Medicine questions" value={all.byKind[0].firstTry} total={all.byKind[0].answered}/>
          <Bar label="Time questions" value={all.byKind[1].firstTry} total={all.byKind[1].answered}/>
          <Bar label="Needed retry" value={all.answered - all.firstTry} total={all.answered} warn/>
          <Bar label="Asked for help" value={all.help} total={all.answered} warn/>
        </div></section>
      <section className="content-card" style={{ marginTop: 20 }} aria-labelledby="patients-title"><h2 id="patients-title">Individual patients</h2>
        <div className="result-table-wrap"><table className="result-table"><thead><tr><th>Reference</th><th>Sessions</th><th>Completed</th><th>First-attempt</th><th>Retries</th><th>Help</th><th>Avg time</th><th>Status</th></tr></thead><tbody>
          {rows.map(row => <tr key={row.reference}><th scope="row">{row.reference}</th><td>{row.sessions}</td><td>{row.completed}</td><td>{pct(row.accuracy)}</td><td>{row.retries}</td><td>{row.help}</td><td>{fmtTime(row.averageSeconds)}</td><td>{row.help > 0 ? <span className="badge alert">Needs assistance</span> : row.completed === 0 ? <span className="badge neutral">Not finished</span> : <span className="badge">No help needed</span>}</td></tr>)}
        </tbody></table></div>
        <p className="field-help">Open a plan’s <Link to="/published">published page</Link> for session-by-session detail.</p></section>
    </>)}
  </PageFrame>
}
