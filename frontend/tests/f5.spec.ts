import { expect, test, type Page } from '@playwright/test'
import { reviewedPlan } from './plan-helpers'

async function openPublishedPatient(page: Page) {
  await reviewedPlan(page)
  await page.evaluate(async () => {
    const { api } = await import('/src/api/client.ts')
    const id = location.pathname.split('/').pop()!
    let data = await api.getPlan(id)
    const med = data.plan.medications[0]
    const original = med.instructions[0]
    med.instructions = [{ ...original, id: crypto.randomUUID(), time_period: 'night', quantity: 2, unit: 'capsule', meal_relation: 'unspecified' }, original]
    data = await api.savePlan(id, { expected_revision: data.plan.draft_revision, medications: data.plan.medications })
    data = await api.verify(id, { expected_revision: data.plan.draft_revision })
    for (const inst of data.plan.medications[0].instructions) {
      const asset = await api.generateAudio(id, { expected_revision: data.plan.draft_revision, instruction_id: inst.id })
      await api.approveAudio(asset.id, { expected_revision: data.plan.draft_revision })
    }
    await api.publish(id, { expected_revision: data.plan.draft_revision })
    history.pushState({}, '', `/patient/${id}`)
    window.dispatchEvent(new PopStateEvent('popstate'))
  })
  await expect(page.locator('.patient-card')).toHaveCount(2)
}

test('patient plan shows ordered pictures and plays one recording at a time', async ({ page }, testInfo) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', message => { if (message.type() === 'error') errors.push(message.text()) })
  page.on('requestfailed', request => errors.push(request.url()))
  await openPublishedPatient(page)
  await expect(page.locator('.patient-page')).toHaveText('')
  await expect(page.getByRole('img', { name: '1 tablet, morning, after food' })).toBeVisible()
  await expect(page.getByRole('img', { name: '2 capsules, night' })).toBeVisible()
  await expect(page.locator('.patient-card').nth(1).locator('svg.patient-symbol')).toHaveCount(2)
  await expect(page.locator('audio')).toHaveCount(1)
  await expect(page.locator('.patient-package img').first()).toHaveJSProperty('complete', true)
  await page.screenshot({ path: testInfo.outputPath('patient-plan.png'), fullPage: true })
  await page.getByRole('button', { name: 'Play introduction and all instructions' }).click()
  await expect(page.getByRole('button', { name: 'Stop plan audio' })).toBeVisible()
  await expect(page.locator('.patient-card-playing').first()).toBeVisible({ timeout: 10000 })
  await expect(page.getByRole('button', { name: 'Play introduction and all instructions' })).toBeVisible({ timeout: 15000 })
  await page.getByRole('button', { name: 'Play instruction 2' }).click()
  await expect(page.locator('.patient-card').nth(1)).toHaveClass(/patient-card-playing/)
  await page.getByRole('link', { name: 'Return to pharmacist plan' }).click()
  await expect(page.getByRole('heading', { name: 'Published plan' })).toBeVisible()
  expect(errors).toEqual([])
})

test('unpublished patient plan has a symbol and retry control', async ({ page }) => {
  await page.goto('/patient/demo-plan-001')
  await expect(page.getByRole('alert', { name: 'Patient plan unavailable' })).toBeVisible()
  await page.getByRole('button', { name: 'Retry loading patient plan' }).click()
  await expect(page.getByRole('alert', { name: 'Patient plan unavailable' })).toBeVisible()
  await expect(page.locator('.patient-page')).toHaveText('')
})
