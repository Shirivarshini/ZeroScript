import { expect, test } from '@playwright/test'
import { reviewedPlan } from './plan-helpers'

test('blocked approval and publication show reasons', async ({ page }) => {
  await page.goto('/plans/demo-plan-001/verify')
  await page.getByRole('button', { name: 'Approve plan' }).click()
  await expect(page.getByRole('alert')).toContainText('Resolve all review items')
  await expect(page.locator('.approval-card .blocking-list strong')).toContainText('review items remain')
  await page.goto('/plans/demo-plan-001/voice')
  await expect(page.getByRole('heading', { name: 'Verify the plan first' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Publish plan' })).toHaveCount(0)
  await expect(page.getByRole('link', { name: 'Open patient view' })).toHaveCount(0)
})

test('reviewed plan requires playback before audio approval, then publishes', async ({ page }, testInfo) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', message => { if (message.type() === 'error') errors.push(message.text()) })
  page.on('requestfailed', request => errors.push(`${request.method()} ${request.url()}: ${request.failure()?.errorText}`))
  await reviewedPlan(page)
  await page.getByRole('button', { name: 'Approve plan' }).click()
  await expect(page.getByText('Approved revision 4')).toBeVisible()
  await page.getByRole('link', { name: 'Continue to voice instructions' }).click()
  await expect(page.getByText(/Explain the duration to the patient in person/)).toBeVisible()
  await page.getByRole('button', { name: 'Generate' }).click()
  await expect(page.getByText('Provider: fixture-tone')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Approve audio' })).toBeDisabled()
  await page.getByRole('button', { name: 'Play preview' }).click()
  await expect(page.getByRole('button', { name: 'Approve audio' })).toBeEnabled()
  await page.getByRole('button', { name: 'Approve audio' }).click()
  await expect(page.getByText('ready to publish', { exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Publish plan' }).click()
  await expect(page.getByText('Published version 1.')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Open patient view' })).toBeVisible()
  await page.screenshot({ path: testInfo.outputPath('published-review.png'), fullPage: true })
  const snapshot = await page.evaluate(async () => {
    const { api } = await import('/src/api/client.ts')
    const id = location.pathname.split('/')[2]
    const current = await api.getPlan(id)
    const first = await api.patientView(id)
    const repeated = await api.publish(id, { expected_revision: current.plan.draft_revision })
    await api.savePlan(id, { expected_revision: current.plan.draft_revision, medications: current.plan.medications })
    const afterEdit = await api.patientView(id)
    return { first, repeated, afterEdit }
  })
  expect(snapshot.repeated.version_number).toBe(1)
  expect(snapshot.first.version_number).toBe(1)
  expect(snapshot.afterEdit).toEqual(snapshot.first)
  expect(snapshot.first.medications[0].package_photo_url).toBeTruthy()
  expect(snapshot.first.medications[0].instructions[0].audio_url).toContain('.mp3')
  expect(errors).toEqual([])
})

test('unsaved review edits block professional approval', async ({ page }) => {
  await reviewedPlan(page)
  await page.getByLabel('Reviewed spoken script').fill('Changed before saving')
  await expect(page.getByText('Save or discard review edits before approving')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Approve plan' })).toBeDisabled()
})
