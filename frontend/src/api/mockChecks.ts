import type { components } from '../types/api'

type S = components['schemas']
type Period = NonNullable<S['Choice']['time_period']>
type Check = { planId: string; session: S['CheckSession']; result: S['SessionResult']; correct: string[][]; replay: string[]; finished: Set<string> }
const sessions = new Map<string, Check>()
const periods: Period[] = ['morning', 'afternoon', 'night']
const clone = <T,>(value: T): T => structuredClone(value)

export function startMockCheck(planId: string, view: S['PatientView']): S['CheckSession'] {
  const meds = view.medications.filter(med => med.instructions.length)
  if (!meds.length) throw new Error('Published plan has no instructions')
  const times = (med: S['PatientMedication']) => [...new Set(med.instructions.map(inst => inst.time_period))]
  const period = periods.find(time => meds.filter(med => times(med).includes(time)).length === 1) || periods.find(time => meds.some(med => times(med).includes(time)))!
  const target = meds.find(med => times(med).includes(period))!
  const others = meds.filter(med => med.id !== target.id).slice(0, 2)
  const choices: S['Choice'][] = [...others.map(med => ({ id: med.id, image_url: med.package_photo_url })), { id: target.id, image_url: target.package_photo_url }, { id: 'decoy', image_url: '/decoy-package.png' }]
  const session: S['CheckSession'] = {
    session_id: crypto.randomUUID(), version_id: view.version_id,
    questions: [
      { id: 'q1', kind: 'package', prompt_clip: `q_package_${period}`, choices },
      { id: 'q2', kind: 'time', prompt_clip: 'q_time', shown_image_url: target.package_photo_url, choices: periods.map(time => ({ id: time, time_period: time })) },
    ],
  }
  sessions.set(session.session_id, {
    planId, session, correct: [meds.filter(med => times(med).includes(period)).map(med => med.id), times(target)],
    replay: [target.instructions.find(inst => inst.time_period === period)!.audio_url, target.instructions[0].audio_url], finished: new Set(),
    result: { session_id: session.session_id, version_number: view.version_number, started_at: new Date().toISOString(), questions: [] },
  })
  return clone(session)
}

export function answerMockCheck(sessionId: string, body: S['Answer']): S['AnswerResult'] {
  const check = sessions.get(sessionId)
  const index = check?.session.questions.findIndex(question => question.id === body.question_id) ?? -1
  if (!check || index < 0 || check.finished.has(body.question_id) || (index > 0 && !check.finished.has(check.session.questions[index - 1].id))) throw new Error('This question is unavailable')
  const question = check.session.questions[index]
  if (!question.choices.some(choice => choice.id === body.choice_id)) throw new Error('Choose an available picture')
  const previous = check.result.questions[index]
  const attempt = (previous?.attempts || 0) + 1
  const correct = check.correct[index].includes(body.choice_id)
  const outcome = correct ? 'correct' : attempt === 1 ? 'retry' : 'help'
  check.result.questions[index] = { kind: question.kind, first_attempt_correct: correct && attempt === 1, attempts: attempt, needed_help: outcome === 'help' }
  if (outcome !== 'retry') {
    check.finished.add(body.question_id)
    if (check.finished.size === check.session.questions.length) check.result.completed_at = new Date().toISOString()
  }
  const choices = outcome === 'retry' ? [...question.choices.slice(1), question.choices[0]] : null
  if (choices) question.choices = choices
  return clone({ outcome, attempt, replay_audio_url: correct ? null : check.replay[index], choices })
}

export function mockResults(planId: string): S['SessionResult'][] {
  return [...sessions.values()].filter(check => check.planId === planId).map(check => clone(check.result)).reverse()
}

export function removeMockChecks(planId: string) {
  for (const [id, check] of sessions) if (check.planId === planId) sessions.delete(id)
}
