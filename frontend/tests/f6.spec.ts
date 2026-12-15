import { expect, test, type Page } from '@playwright/test'
import { openPublishedPatient } from './plan-helpers'

async function openShowMe(page: Page) {
  await openPublishedPatient(page)
  await page.getByRole('link', { name: 'Open Show Me' }).click()
  await page.getByRole('button', { name: 'Start Show Me' }).click()
  await expect(page.getByRole('button', { name: 'Replay question' })).toBeVisible()
}

test('retry rearranges choices and a second wrong answer records help', async ({ page }, testInfo) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', message => { if (message.type() === 'error') errors.push(message.text()) })
  page.on('requestfailed', request => errors.push(request.url()))
  await openShowMe(page)
  await expect(page.locator('.show-me-page')).toHaveText('')
  await expect(page.locator('audio')).toHaveCount(1)
  await page.screenshot({ path: testInfo.outputPath('show-me.png'), fullPage: true })
  await page.getByRole('button', { name: 'Replay question' }).click()
  await page.getByRole('button', { name: 'Choose picture 2' }).click()
  await expect(page.getByRole('button', { name: 'Choose picture 1' })).toBeVisible({ timeout: 15000 })
  await page.getByRole('button', { name: 'Choose picture 2' }).click()
  await expect(page.getByRole('img', { name: 'Correct' })).toBeVisible()
  await page.getByRole('button', { name: 'Continue to next step' }).click()
  await page.getByRole('button', { name: 'Choose picture 3, night' }).click()
  await expect(page.getByRole('button', { name: 'Choose picture 1, afternoon' })).toBeVisible({ timeout: 15000 })
  await page.getByRole('button', { name: 'Choose picture 2, night' }).click()
  await expect(page.getByRole('img', { name: 'Ask your pharmacist' })).toBeVisible({ timeout: 15000 })
  await page.getByRole('button', { name: 'Continue to next step' }).click({ timeout: 15000 })
  await expect(page.getByRole('img', { name: 'Check complete' })).toBeVisible()
  await page.getByRole('link', { name: 'Return to patient plan' }).last().click()
  await page.getByRole('link', { name: 'Return to pharmacist plan' }).click()
  await page.getByRole('link', { name: 'Check results' }).click()
  const rows = page.getByRole('row')
  await expect(rows.nth(1)).toContainText('Medicine packageIncorrect2No')
  await expect(rows.nth(2)).toContainText('Time of dayIncorrect2Yes')
  await page.screenshot({ path: testInfo.outputPath('check-results.png'), fullPage: true })
  expect(errors).toEqual([])
})

test('first correct answers are recorded without help', async ({ page }) => {
  await openShowMe(page)
  await page.getByRole('button', { name: 'Choose picture 1' }).click()
  await expect(page.getByRole('img', { name: 'Correct' })).toBeVisible()
  await page.getByRole('button', { name: 'Continue to next step' }).click()
  await page.getByRole('button', { name: 'Choose picture 1, morning' }).click()
  await expect(page.getByRole('img', { name: 'Correct' })).toBeVisible()
  await page.getByRole('button', { name: 'Continue to next step' }).click()
  await expect(page.getByRole('img', { name: 'Check complete' })).toBeVisible()
  await page.getByRole('link', { name: 'Return to patient plan' }).last().click()
  await page.getByRole('link', { name: 'Return to pharmacist plan' }).click()
  await page.getByRole('link', { name: 'Check results' }).click()
  await expect(page.getByRole('row').nth(1)).toContainText('Medicine packageCorrect1No')
  await expect(page.getByRole('row').nth(2)).toContainText('Time of dayCorrect1No')
})

test('unpublished plans cannot start a check', async ({ page }) => {
  await page.goto('/patient/demo-plan-001/check')
  await page.getByRole('button', { name: 'Start Show Me' }).click()
  await expect(page.getByRole('alert', { name: 'Check unavailable' })).toBeVisible()
})
