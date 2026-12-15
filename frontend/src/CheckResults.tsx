import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, ClipboardCheck, LoaderCircle, RotateCcw } from 'lucide-react'
import { api } from './api/client'
import type { components } from './types/api'
import './results.css'

type Result = components['schemas']['SessionResult']
function date(value: string) { const parsed = new Date(value); return Number.isNaN(parsed.getTime()) ? 'Unknown time' : parsed.toLocaleString() }
function duration(result: Result) {
  if (!result.completed_at) return 'In progress'
  const seconds = Math.round((Date.parse(result.completed_at) - Date.parse(result.started_at)) / 1000)
  return Number.isFinite(seconds) && seconds >= 0 ? `${Math.floor(seconds / 60)}m ${seconds % 60}s` : 'Unknown duration'
}

export default function CheckResults() {
  const { id = '' } = useParams()
  const [results, setResults] = useState<Result[] | null>(null)
  const [error, setError] = useState('')
  const [retry, setRetry] = useState(0)
  useEffect(() => {
    let active = true
    void Promise.resolve().then(() => api.listResults(id)).then(data => { if (active) setResults(data) }).catch((cause: unknown) => { if (active) setError(cause instanceof Error ? cause.message : 'Could not load results') })
    return () => { active = false }
  }, [id, retry])
  return <main className="page results-page">
    <Link className="back" to={`/plans/${id}`}><ArrowLeft size={18}/> Back to plan</Link>
    <div className="results-heading"><span className="feature-icon"><ClipboardCheck size={28}/></span><div><span className="eyebrow">Pharmacist workspace</span><h1 className="page-title">Check results</h1><p className="lead">Review picture check attempts and requests for explanation by session.</p></div></div>
    {error && <div className="error-box" role="alert">{error} <button className="button button-outline" onClick={() => { setError(''); setResults(null); setRetry(value => value + 1) }}><RotateCcw size={16}/> Retry</button></div>}
    {!results && !error && <div className="loading"><LoaderCircle size={24} className="spin"/> Loading results</div>}
    {results?.length === 0 && <div className="content-card empty"><ClipboardCheck size={34}/><strong>No check sessions yet</strong><span>Results appear after a patient starts Show Me.</span></div>}
    <div className="results-list">{results?.map((result, index) => <section className="content-card result-session" key={result.session_id}>
      <div className="result-session-head"><div><span className="eyebrow">Version {result.version_number}</span><h2>Session {index + 1}</h2><p>{date(result.started_at)}</p></div><span className="total-chip">{duration(result)}</span></div>
      <div className="result-table-wrap"><table className="result-table"><thead><tr><th>Question</th><th>First answer</th><th>Attempts</th><th>Help needed</th></tr></thead><tbody>
        {result.questions.map((question, i) => <tr key={i}><th scope="row">{question.kind === 'package' ? 'Medicine package' : 'Time of day'}</th><td>{question.first_attempt_correct ? 'Correct' : 'Incorrect'}</td><td>{question.attempts}</td><td>{question.needed_help ? 'Yes' : 'No'}</td></tr>)}
      </tbody></table></div>
      {!result.completed_at && <p className="field-help">This session is still in progress.</p>}
    </section>)}</div>
  </main>
}
