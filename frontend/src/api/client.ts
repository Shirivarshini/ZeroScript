import { supabase } from './auth'
import type { components } from '../types/api'
import plansFixture from '../../../fixtures/plans.json'
import planFixture from '../../../fixtures/plan_response.json'
import { answerMockCheck, mockResults, removeMockChecks, startMockCheck } from './mockChecks'

type S = components['schemas']
export const useMock = import.meta.env.VITE_USE_MOCK === 'true' || !import.meta.env.VITE_API_BASE_URL
const base = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')

export class ApiError extends Error {
  readonly details: S['ErrorBody']
  readonly status: number
  constructor(details: S['ErrorBody'], status: number) { super(details.message); this.name = 'ApiError'; this.details = details; this.status = status }
}
function fail(code: string, message: string, status: number, field_ids: string[] = []): never {
  throw new ApiError({ code, message, field_ids, retryable: false }, status)
}
async function request<T>(path: string, method = 'GET', body?: object | FormData, timeoutMs = 30_000): Promise<T> {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  try {
    const token = (await supabase?.auth.getSession())?.data.session?.access_token
    const headers: Record<string, string> = {}
    if (token) headers.Authorization = `Bearer ${token}`
    if (body && !(body instanceof FormData)) headers['Content-Type'] = 'application/json'
    const response = await fetch(`${base}${path}`, { method, headers, body: body instanceof FormData ? body : body ? JSON.stringify(body) : undefined, signal: controller.signal })
    const payload: unknown = await response.json().catch(() => null)
    if (!response.ok) {
      const error = payload && typeof payload === 'object' && 'error' in payload ? (payload as S['ErrorResponse']).error : null
      throw new ApiError(error || { code: 'HTTP_ERROR', message: `Request failed (${response.status})`, field_ids: [], retryable: response.status >= 500 }, response.status)
    }
    return payload as T
  } catch (cause) {
    if (cause instanceof ApiError) throw cause
    if (controller.signal.aborted) fail('TIMEOUT', `Request timed out after ${Math.round(timeoutMs / 1000)} seconds`, 0)
    fail('NETWORK_ERROR', cause instanceof Error ? cause.message : 'Network request failed', 0)
  } finally { clearTimeout(timer) }
}
const copy = <T>(value: T): T => structuredClone(value)
const demo = { archived: false, ...(planFixture as object) } as S['PlanResponse']
const mockPlans: S['PlanSummary'][] = copy((plansFixture as object[]).map(item => ({ archived: false, ...item })) as S['PlanSummary'][])
const mockRecords = new Map<string, S['PlanResponse']>([[demo.plan.id, copy(demo)]])
const mockPublished = new Map<string, S['PatientView']>()
/** Preview mode only: the reviewed script for an instruction, used by the browser-voice stand-in. */
export function mockSpokenScript(instructionId: string): string | null { for (const data of mockRecords.values()) for (const med of data.plan.medications) for (const item of med.instructions) if (item.id === instructionId) return item.spoken_script; return null }
function record(id: string): S['PlanResponse'] { return mockRecords.get(id) || fail('NOT_FOUND', 'Plan not found', 404) }
function revision(data: S['PlanResponse'], expected: number) { if (data.plan.draft_revision !== expected) fail('STALE_REVISION', 'This plan changed. Reload it and try again.', 409) }
function refreshSummary(data: S['PlanResponse']) { const index = mockPlans.findIndex(item => item.id === data.plan.id); const item: S['PlanSummary'] = { id: data.plan.id, reference_code: data.plan.reference_code, status: data.plan.status, draft_revision: data.plan.draft_revision, published_version: data.published_version, archived: false }; if (index >= 0) mockPlans[index] = item; else mockPlans.push(item) }
function blockers(data: S['PlanResponse']): S['BlockingIssue'][] {
  const issues: S['BlockingIssue'][] = []
  if (!data.plan.source_file_id && data.plan.medications.length === 0) issues.push({ code: 'SOURCE_OR_MEDICINE_REQUIRED', field_id: 'source_file_id' })
  for (const med of data.plan.medications) {
    const at = med.id
    if (!med.medicine_name) issues.push({ code: 'MEDICINE_NAME_MISSING', field_id: `${at}.medicine_name` })
    if (!med.package_photo_id) issues.push({ code: 'PACKAGE_PHOTO_MISSING', field_id: `${at}.package_photo_id` })
    if (!med.identity_verified) issues.push({ code: 'IDENTITY_REVIEW_REQUIRED', field_id: `${at}.identity_verified` })
    for (const code of med.review_issues) issues.push({ code, field_id: `${at}.review_issues` })
    if (med.instructions.length === 0) issues.push({ code: 'INSTRUCTION_MISSING', field_id: `${at}.instructions` })
    for (const instruction of med.instructions) {
      const path = `${at}.instructions.${instruction.id}`
      if (!instruction.quantity) issues.push({ code: 'QUANTITY_MISSING', field_id: `${path}.quantity` })
      if (!instruction.unit) issues.push({ code: 'UNIT_MISSING', field_id: `${path}.unit` })
      if (!instruction.time_period) issues.push({ code: 'TIME_MISSING', field_id: `${path}.time_period` })
      if (instruction.meal_relation === 'needs_review') issues.push({ code: 'MEAL_REVIEW_REQUIRED', field_id: `${path}.meal_relation` })
      if (!instruction.spoken_script) issues.push({ code: 'SPOKEN_SCRIPT_MISSING', field_id: `${path}.spoken_script` })
      for (const code of instruction.review_issues) issues.push({ code, field_id: `${path}.review_issues` })
    }
  }
  data.blocking_issues = issues
  return issues
}
function form(file: File, fields: Record<string, string | number>) { const body = new FormData(); body.set('file', file); for (const [key, value] of Object.entries(fields)) body.set(key, String(value)); return body }

export const api = {
  health: (): Promise<S['Health']> => useMock ? Promise.resolve({ ok: true }) : request('/health'),
  listPlans: (): Promise<S['PlanSummary'][]> => useMock ? Promise.resolve(copy(mockPlans)) : request('/api/plans'),
  createPlan: (body: S['CreatePlan']): Promise<S['PlanResponse']> => {
    if (!useMock) return request('/api/plans', 'POST', body)
    const id = crypto.randomUUID(); const data = copy(demo); data.plan = { ...data.plan, id, reference_code: body.reference_code, draft_revision: 1, status: 'draft', source_file_id: null, medications: [], review_issues: [] }; data.source_url = null; data.package_urls = {}; data.audio = []; data.published_version = null; blockers(data); mockRecords.set(id, data); refreshSummary(data); return Promise.resolve(copy(data))
  },
  getPlan: (id: string): Promise<S['PlanResponse']> => useMock ? Promise.resolve().then(() => copy(record(id))) : request(`/api/plans/${encodeURIComponent(id)}`),
  uploadSource: (id: string, file: File, expected_revision: number): Promise<S['PlanResponse']> => {
    if (!useMock) return request(`/api/plans/${encodeURIComponent(id)}/source`, 'POST', form(file, { expected_revision }), 60_000)
    const data = record(id); revision(data, expected_revision); data.source_url = URL.createObjectURL(file); data.plan.source_file_id = crypto.randomUUID(); data.plan.draft_revision++; data.plan.status = 'draft'; blockers(data); refreshSummary(data); return Promise.resolve(copy(data))
  },
  uploadPackagePhoto: (id: string, file: File, medication_id: string, expected_revision: number): Promise<S['PlanResponse']> => {
    if (!useMock) return request(`/api/plans/${encodeURIComponent(id)}/package-photo`, 'POST', form(file, { medication_id, expected_revision }), 60_000)
    const data = record(id); revision(data, expected_revision); const med = data.plan.medications.find(item => item.id === medication_id) || fail('NOT_FOUND', 'Medicine not found', 404); const photoId = crypto.randomUUID(); med.package_photo_id = photoId; med.identity_verified = false; data.package_urls[photoId] = URL.createObjectURL(file); data.plan.draft_revision++; data.plan.status = 'review_required'; blockers(data); refreshSummary(data); return Promise.resolve(copy(data))
  },
  extract: (id: string, body: S['Revision']): Promise<S['PlanResponse']> => {
    if (!useMock) return request(`/api/plans/${encodeURIComponent(id)}/extract`, 'POST', body, 120_000)
    const data = record(id); revision(data, body.expected_revision); if (!data.plan.source_file_id) fail('INVALID_INPUT', 'Upload a prescription before extraction', 422); data.plan.medications = copy(demo.plan.medications).map(med => ({ ...med, package_photo_id: null, identity_verified: false })); data.package_urls = {}; data.plan.status = 'review_required'; data.plan.draft_revision++; blockers(data); refreshSummary(data); return Promise.resolve(copy(data))
  },
  savePlan: (id: string, body: S['PatchPlan']): Promise<S['PlanResponse']> => {
    if (!useMock) return request(`/api/plans/${encodeURIComponent(id)}`, 'PATCH', body)
    const data = record(id); revision(data, body.expected_revision); data.plan.medications = copy(body.medications); data.plan.draft_revision++; data.plan.status = 'review_required'; data.audio = []; blockers(data); refreshSummary(data); return Promise.resolve(copy(data))
  },
  verify: (id: string, body: S['Revision']): Promise<S['PlanResponse']> => {
    if (!useMock) return request(`/api/plans/${encodeURIComponent(id)}/verify`, 'POST', body)
    const data = record(id); revision(data, body.expected_revision)
    if (data.plan.medications.length === 0 || blockers(data).length > 0) fail('REVIEW_REQUIRED', 'Resolve all review items before approval', 422)
    data.plan.status = 'verified'; data.plan.review_issues = []; data.blocking_issues = []; refreshSummary(data); return Promise.resolve(copy(data))
  },
  generateAudio: (id: string, body: S['AudioRequest']): Promise<S['AudioAsset']> => {
    if (!useMock) return request(`/api/plans/${encodeURIComponent(id)}/audio`, 'POST', body)
    const data = record(id); revision(data, body.expected_revision)
    if (!['verified', 'audio_pending'].includes(data.plan.status) || !data.plan.medications.some(med => med.instructions.some(item => item.id === body.instruction_id && !!item.spoken_script))) fail('REVIEW_REQUIRED', 'Verify the plan and script before generating audio', 422)
    const index = data.plan.medications.flatMap(med => med.instructions).findIndex(item => item.id === body.instruction_id)
    const asset: S['AudioAsset'] = { id: crypto.randomUUID(), instruction_id: body.instruction_id, draft_revision: body.expected_revision, script_hash: 'fixture-tone-not-spoken', provider: 'fixture-tone', status: 'generated', url: index % 2 === 0 ? '/mock/audio-a.mp3' : '/mock/audio-b.mp3' }; data.audio.push(asset); data.plan.status = 'audio_pending'; refreshSummary(data); return Promise.resolve(copy(asset))
  },
  approveAudio: (audioId: string, body: S['Revision']): Promise<S['AudioAsset']> => {
    if (!useMock) return request(`/api/audio/${encodeURIComponent(audioId)}/approve`, 'POST', body)
    for (const data of mockRecords.values()) { const asset = data.audio.find(item => item.id === audioId); if (asset) { revision(data, body.expected_revision); if (data.plan.status !== 'audio_pending' || asset.draft_revision !== body.expected_revision) fail('REVIEW_REQUIRED', 'Audio must match the verified draft', 422); asset.status = 'approved'; const instructions = data.plan.medications.flatMap(med => med.instructions); if (instructions.every(item => data.audio.some(audio => audio.instruction_id === item.id && audio.draft_revision === body.expected_revision && audio.status === 'approved'))) data.plan.status = 'ready_to_publish'; refreshSummary(data); return Promise.resolve(copy(asset)) } } return Promise.reject(new ApiError({ code: 'NOT_FOUND', message: 'Audio not found', field_ids: [], retryable: false }, 404))
  },
  publish: (id: string, body: S['Revision']): Promise<S['Published']> => {
    if (!useMock) return request(`/api/plans/${encodeURIComponent(id)}/publish`, 'POST', body)
    const data = record(id); revision(data, body.expected_revision)
    if (data.plan.status === 'published' && data.published_version) return Promise.resolve({ version_number: data.published_version })
    const instructions = data.plan.medications.flatMap(med => med.instructions)
    if (data.plan.status !== 'ready_to_publish' || blockers(data).length > 0 || instructions.length === 0 || instructions.some(item => !data.audio.some(asset => asset.instruction_id === item.id && asset.draft_revision === body.expected_revision && asset.status === 'approved'))) fail('REVIEW_REQUIRED', 'Verified instructions and approved audio are required for every medicine', 422)
    const version = (data.published_version || 0) + 1
    mockPublished.set(id, {
      version_id: crypto.randomUUID(), version_number: version,
      medications: data.plan.medications.map(med => ({
        id: med.id, package_photo_url: data.package_urls[med.package_photo_id || ''] || '',
        instructions: med.instructions.map(inst => ({
          id: inst.id, quantity: inst.quantity!, unit: inst.unit!, time_period: inst.time_period!, meal_relation: inst.meal_relation,
          audio_url: data.audio.find(asset => asset.instruction_id === inst.id && asset.draft_revision === body.expected_revision && asset.status === 'approved')!.url || '',
        })),
      })),
    })
    data.plan.status = 'published'; data.published_version = version; refreshSummary(data); return Promise.resolve({ version_number: version })
  },
  patientView: (id: string): Promise<S['PatientView']> => {
    if (!useMock) return request(`/api/plans/${encodeURIComponent(id)}/patient`)
    record(id)
    const snapshot = mockPublished.get(id)
    if (!snapshot) fail('REVIEW_REQUIRED', 'This plan has not been published', 422)
    return Promise.resolve(copy(snapshot))
  },
  listResults: (id: string): Promise<S['SessionResult'][]> => { if (!useMock) return request(`/api/plans/${encodeURIComponent(id)}/checks`); record(id); return Promise.resolve(mockResults(id)) },
  startCheck: (id: string): Promise<S['CheckSession']> => {
    if (!useMock) return request(`/api/plans/${encodeURIComponent(id)}/checks`, 'POST')
    record(id)
    const snapshot = mockPublished.get(id)
    if (!snapshot) fail('REVIEW_REQUIRED', 'This plan has not been published', 422)
    return Promise.resolve(startMockCheck(id, snapshot))
  },
  answer: (sessionId: string, body: S['Answer']): Promise<S['AnswerResult']> => {
    if (!useMock) return request(`/api/checks/${encodeURIComponent(sessionId)}/answers`, 'POST', body)
    return Promise.resolve(answerMockCheck(sessionId, body))
  },
  listVersions: (id: string): Promise<S['PublishedVersion'][]> => {
    if (!useMock) return request(`/api/plans/${encodeURIComponent(id)}/versions`)
    const view = mockPublished.get(id)
    return Promise.resolve(view ? [{ version_number: view.version_number, draft_revision: record(id).plan.draft_revision, medicine_count: view.medications.length, instruction_count: view.medications.reduce((sum, med) => sum + med.instructions.length, 0) }] : [])
  },
  archive: (id: string): Promise<S['Archived']> => { if (!useMock) return request(`/api/plans/${encodeURIComponent(id)}/archive`, 'POST'); record(id); mockRecords.delete(id); mockPublished.delete(id); removeMockChecks(id); const index = mockPlans.findIndex(item => item.id === id); if (index >= 0) mockPlans.splice(index, 1); return Promise.resolve({ archived: true }) },
}
