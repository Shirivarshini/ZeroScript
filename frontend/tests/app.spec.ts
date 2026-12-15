import { expect, test } from '@playwright/test'

test('sample plan opens from dashboard without browser errors', async ({ page }, testInfo) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', message => { if (message.type() === 'error') errors.push(message.text() + ' @ ' + message.location().url) })
  page.on('requestfailed', request => errors.push(`${request.method()} ${request.url()}: ${request.failure()?.errorText}`))

  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Plans in progress' })).toBeVisible()
  await expect(page.getByText('Preview mode')).toBeVisible()
  await page.getByRole('link', { name: /DEMO-001/ }).click()
  await expect(page.getByRole('heading', { name: 'Review overview' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'FICTIONAL MEDICINE A' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'FICTIONAL MEDICINE B' })).toBeVisible()
  await page.screenshot({ path: testInfo.outputPath('plan-overview.png'), fullPage: true })
  expect(errors).toEqual([])
})

test('unknown plan shows a recoverable error', async ({ page }) => {
  await page.goto('/plans/does-not-exist')
  await expect(page.getByRole('alert')).toContainText('Plan not found')
  await page.getByRole('link', { name: 'All plans' }).click()
  await expect(page.getByRole('heading', { name: 'Medication Plans' })).toBeVisible()
})

test('dashboard fits viewport and keyboard navigation is visible', async ({ page }, testInfo) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible()
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)
  expect(overflow).toBe(false)
  await page.keyboard.press('Tab')
  const focused = await page.evaluate(() => document.activeElement?.tagName)
  expect(focused).toBe('A')
  await page.screenshot({ path: testInfo.outputPath('dashboard.png'), fullPage: true })
})
