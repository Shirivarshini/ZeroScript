import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertCircle, Check, FileImage, LoaderCircle, Plus, RefreshCw, Upload } from 'lucide-react'
import { api, ApiError } from './api/client'
import type { components } from './types/api'

type S = components['schemas']
type Medication = S['Medication']
type Instruction = S['Instruction']
type PlanResponse = S['PlanResponse']

function emptyInstruction(): Instruction { return { id: crypto.randomUUID(), quantity: null, unit: null, time_period: null, meal_relation: 'needs_review', spoken_script: null, review_issues: [] } }
function emptyMedication(): Medication { return { id: crypto.randomUUID(), source_text: '', medicine_name: null, package_photo_id: null, identity_verified: false, duration_text: null, instructions: [emptyInstruction()], review_issues: [] } }
function validateImage(file: File): string | null { if (!['image/jpeg', 'image/png'].includes(file.type)) return 'Use a JPG or PNG image.'; if (file.size > 5 * 1024 * 1024) return 'The image must be under 5 MB.'; return null }
function label(code: string) { return code.replaceAll('_', ' ').toLowerCase() }

export default function PlanEditor({ data, mode = 'review', onUploaded, onData, onReload, onDirtyChange }: { data: PlanResponse; mode?: 'upload' | 'review'; onUploaded?: () => void; onData: (value: PlanResponse) => void; onReload: () => Promise<void>; onDirtyChange: (dirty: boolean) => void }) {
  const [medications, setMedications] = useState<Medication[]>(() => structuredClone(data.plan.medications))
  const [dirty, setDirty] = useState(false)
  const [selected, setSelected] = useState<File | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const previewRef = useRef<string | null>(null)
  const sourceInputRef = useRef<HTMLInputElement | null>(null)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [stale, setStale] = useState(false)
  const [notice, setNotice] = useState('')
  useEffect(() => () => { if (previewRef.current) URL.revokeObjectURL(previewRef.current) }, [])
  function chooseSource(file: File | null) { if (previewRef.current) URL.revokeObjectURL(previewRef.current); const url = file ? URL.createObjectURL(file) : null; previewRef.current = url; setSelected(file); setPreview(url); if (!file && sourceInputRef.current) sourceInputRef.current.value = ''; onDirtyChange(dirty || !!file || !!busy) }

  function handleError(cause: unknown) { setError(cause instanceof Error ? cause.message : 'Operation failed'); setStale(cause instanceof ApiError && cause.details.code === 'STALE_REVISION') }
  async function run(message: string, work: () => Promise<PlanResponse>) {
    setError(''); setStale(false); setNotice(''); setBusy(message); onDirtyChange(true)
    try { const updated = await work(); setMedications(structuredClone(updated.plan.medications)); setDirty(false); onDirtyChange(false); onData(updated); setNotice('Changes saved.'); return updated } catch (cause) { handleError(cause); onDirtyChange(dirty); return null } finally { setBusy('') }
  }
  function editMedication(index: number, changes: Partial<Medication>) { setMedications(current => current.map((med, at) => at === index ? { ...med, ...changes } : med)); setDirty(true); onDirtyChange(true) }
  function editInstruction(medIndex: number, instIndex: number, changes: Partial<Instruction>) { setMedications(current => current.map((med, at) => at === medIndex ? { ...med, instructions: med.instructions.map((inst, it) => it === instIndex ? { ...inst, ...changes } : inst) } : med)); setDirty(true); onDirtyChange(true) }
  function clearMedFlag(index: number, code: string) { editMedication(index, { review_issues: medications[index].review_issues.filter(item => item !== code) }) }
  function clearInstructionFlag(medIndex: number, instIndex: number, code: string) { const inst = medications[medIndex].instructions[instIndex]; editInstruction(medIndex, instIndex, { review_issues: inst.review_issues.filter(item => item !== code) }) }
  function fieldIssues(fieldId: string) { return data.blocking_issues.filter(issue => issue.field_id === fieldId).map(issue => <span className="field-issue" key={`${issue.field_id}:${issue.code}`}><AlertCircle size={13}/>{label(issue.code)}</span>) }
  async function uploadSource() {
    if (!selected) return
    const invalid = validateImage(selected); if (invalid) { setError(invalid); return }
    setError(''); setStale(false); setBusy('Uploading prescription…'); onDirtyChange(true)
    let sourceSaved = false
    try {
      const uploaded = await api.uploadSource(data.plan.id, selected, data.plan.draft_revision)
      sourceSaved = true
      onData(uploaded); chooseSource(null); setBusy('Extracting instructions…')
      const extracted = await api.extract(data.plan.id, { expected_revision: uploaded.plan.draft_revision })
      setMedications(structuredClone(extracted.plan.medications)); setDirty(false); onDirtyChange(false); onData(extracted); setNotice('Prescription uploaded and extracted. Review every field in Verification.'); onUploaded?.()
    } catch (cause) { handleError(cause); onDirtyChange(sourceSaved ? false : dirty || !!selected) } finally { setBusy('') }
  }
  async function uploadPackage(medicationId: string, file: File) { const invalid = validateImage(file); if (invalid) { setError(invalid); return }; await run('Uploading package photo…', () => api.uploadPackagePhoto(data.plan.id, file, medicationId, data.plan.draft_revision)) }

  return <div className="editor-shell">
    {error && <div role="alert" className="error-box">{error}{stale && <button type="button" className="inline-action" onClick={() => { setError(''); setStale(false); void onReload() }}><RefreshCw size={15}/> Reload latest plan</button>}</div>}
    {notice && <p role="status" className="success-box"><Check size={17}/>{notice}</p>}
    {busy && <p role="status" className="processing"><LoaderCircle className="spin" size={18}/>{busy}</p>}
    <div className="editor-grid" style={mode === 'upload' ? { gridTemplateColumns: 'minmax(0, 560px)' } : undefined}>
      <aside className="content-card source-card"><span className="eyebrow">{mode === 'upload' ? 'Upload' : 'Original prescription'}</span><h2>Prescription</h2><p>{mode === 'upload' ? 'Upload a JPG or PNG under 5 MB, then click Upload and extract. Gemini reads it, and a pharmacist verifies the result in the next step.' : 'Check this original while editing the extracted fields.'}</p>
        <div className="source-preview">{(preview || data.source_url) ? <img src={preview || data.source_url || ''} alt="Original prescription preview"/> : <div className="source-empty"><FileImage size={36}/><span>No prescription image yet</span></div>}</div>
        {(preview || data.source_url) && <a className="source-full" href={preview || data.source_url || ''} target="_blank" rel="noopener noreferrer">Open full-size prescription</a>}
        {mode === 'upload' ? <>
        <label className="field-label" htmlFor="source-file">Prescription image</label><input ref={sourceInputRef} id="source-file" type="file" accept="image/png,image/jpeg" disabled={!!busy || dirty} onChange={event => chooseSource(event.target.files?.[0] || null)}/>
        <button type="button" className="button source-button" disabled={!selected || !!busy || dirty} onClick={() => void uploadSource()}><Upload size={17}/> Upload and extract</button>
        {dirty && <p className="field-help">Save your field edits before uploading a new file.</p>}
        </> : !data.plan.source_file_id && <p className="field-help">No prescription uploaded. <Link to={`/plans/${data.plan.id}/upload`}>Upload one</Link>, or enter the medicines manually here.</p>}
        {fieldIssues('source_file_id')}
      </aside>
      {mode === 'review' && <section className="review-editor" aria-labelledby="review-title"><div className="editor-heading"><div><span className="eyebrow">Step 2 · pharmacist review</span><h2 id="review-title">Review instructions</h2><p>Correct every field, confirm each package, then save the revision.</p></div><span className="revision-chip">Revision {data.plan.draft_revision}</span></div>
        {data.plan.review_issues.length > 0 && <div className="review-banner"><AlertCircle size={18}/><span>Plan flags: {data.plan.review_issues.map(label).join(', ')}. Complete professional approval below after resolving the fields.</span></div>}
        {medications.map((med, medIndex) => <article className="content-card edit-med" key={med.id}><div className="edit-med-head"><div><span className="eyebrow">Medicine {medIndex + 1}</span><h3>{med.medicine_name || 'New medicine'}</h3></div><span className={med.identity_verified ? 'identity verified' : 'identity'}>{med.identity_verified ? 'Identity confirmed' : 'Identity unconfirmed'}</span></div>
          <div className="form-grid"><label className="field"><span>Medicine name</span><input value={med.medicine_name || ''} onChange={event => editMedication(medIndex, { medicine_name: event.target.value || null })}/>{fieldIssues(`${med.id}.medicine_name`)}</label><label className="field"><span>Duration (professional only)</span><input value={med.duration_text || ''} onChange={event => editMedication(medIndex, { duration_text: event.target.value || null })} placeholder="Optional"/></label></div>
          <label className="field"><span>Source wording</span><textarea rows={2} value={med.source_text} onChange={event => editMedication(medIndex, { source_text: event.target.value })}/></label>
          {med.review_issues.map(code => <div className="sticky-flag" key={code}><span><AlertCircle size={16}/>{label(code)}</span><button type="button" onClick={() => clearMedFlag(medIndex, code)}>Mark resolved</button></div>)}
          <div className="package-row"><div className="package-photo">{med.package_photo_id && data.package_urls[med.package_photo_id] ? <img src={data.package_urls[med.package_photo_id]} alt={`Package for ${med.medicine_name || `medicine ${medIndex + 1}`}`}/> : <FileImage size={32}/>}</div><div className="package-controls"><label className="field-label" htmlFor={`package-${med.id}`}>Package photograph</label><input id={`package-${med.id}`} type="file" accept="image/png,image/jpeg" disabled={!!busy || dirty} onChange={event => { const file = event.target.files?.[0]; if (file) void uploadPackage(med.id, file); event.target.value = '' }}/>{dirty && <span className="field-help">Save edits before uploading a photo.</span>}{fieldIssues(`${med.id}.package_photo_id`)}<label className="check-row"><input type="checkbox" checked={med.identity_verified} disabled={!med.package_photo_id} onChange={event => editMedication(medIndex, { identity_verified: event.target.checked })}/><span>I verified this package matches the medicine</span></label>{fieldIssues(`${med.id}.identity_verified`)}</div></div>
          <div className="instructions-head"><h4>Administration instructions</h4><button type="button" className="text-button" onClick={() => editMedication(medIndex, { instructions: [...med.instructions, emptyInstruction()] })}><Plus size={15}/> Add instruction</button></div>
          {med.instructions.map((inst, instIndex) => <div className="instruction-block" key={inst.id}><span className="instruction-number">Instruction {instIndex + 1}</span><div className="form-grid three"><label className="field"><span>Quantity</span><select value={inst.quantity ?? ''} onChange={event => editInstruction(medIndex, instIndex, { quantity: event.target.value ? Number(event.target.value) : null })}><option value="">Choose</option><option value="1">1</option><option value="2">2</option></select>{fieldIssues(`${med.id}.instructions.${inst.id}.quantity`)}</label><label className="field"><span>Unit</span><select value={inst.unit || ''} onChange={event => editInstruction(medIndex, instIndex, { unit: event.target.value ? event.target.value as Instruction['unit'] : null })}><option value="">Choose</option><option value="tablet">Tablet</option><option value="capsule">Capsule</option></select>{fieldIssues(`${med.id}.instructions.${inst.id}.unit`)}</label><label className="field"><span>Time</span><select value={inst.time_period || ''} onChange={event => editInstruction(medIndex, instIndex, { time_period: event.target.value ? event.target.value as Instruction['time_period'] : null })}><option value="">Choose</option><option value="morning">Morning</option><option value="afternoon">Afternoon</option><option value="night">Night</option></select>{fieldIssues(`${med.id}.instructions.${inst.id}.time_period`)}</label></div>
            <label className="field"><span>Food timing</span><select value={inst.meal_relation} onChange={event => editInstruction(medIndex, instIndex, { meal_relation: event.target.value as Instruction['meal_relation'] })}><option value="needs_review">Needs review</option><option value="before_food">Before food</option><option value="with_food">With food</option><option value="after_food">After food</option><option value="unspecified">Not specified</option></select>{fieldIssues(`${med.id}.instructions.${inst.id}.meal_relation`)}</label>
            <label className="field"><span>Reviewed spoken script</span><textarea rows={2} value={inst.spoken_script || ''} onChange={event => editInstruction(medIndex, instIndex, { spoken_script: event.target.value || null })} placeholder="Tamil script for pharmacist review"/>{fieldIssues(`${med.id}.instructions.${inst.id}.spoken_script`)}</label>
            {inst.review_issues.map(code => <div className="sticky-flag" key={code}><span><AlertCircle size={16}/>{label(code)}</span><button type="button" onClick={() => clearInstructionFlag(medIndex, instIndex, code)}>Mark resolved</button></div>)}
          </div>)}
        </article>)}
        <div className="editor-actions"><button type="button" className="button button-outline" disabled={medications.length >= 3 || !!busy} onClick={() => { setMedications(current => [...current, emptyMedication()]); setDirty(true); onDirtyChange(true) }}><Plus size={17}/> Enter manually</button><button type="button" className="button" disabled={!dirty || !!busy} onClick={() => void run('Saving review…', () => api.savePlan(data.plan.id, { expected_revision: data.plan.draft_revision, medications }))}>Save review</button></div>
        {dirty && <p className="unsaved-note">Unsaved changes · revision {data.plan.draft_revision} will be sent with the save.</p>}
      </section>}
    </div>
  </div>
}
