import { resolve } from 'node:path'
import { expect, type Page } from '@playwright/test'

export async function reviewedPlan(page: Page) {
  await page.goto('/plans/new')
  await page.getByLabel('Reference code').fill('DEMO-F4')
  await page.getByRole('button', { name: 'Create plan' }).click()
  await page.getByRole('link', { name: 'Skip upload and enter the medicines manually' }).click()
  await page.getByRole('button', { name: 'Enter manually' }).click()
  await page.getByLabel('Medicine name').fill('FICTIONAL TEST TABLET')
  await page.getByLabel('Duration (professional only)').fill('7 days')
  await page.getByLabel('Source wording').fill('One tablet in the morning after food.')
  await page.getByLabel('Quantity').selectOption('1')
  await page.getByLabel('Unit').selectOption('tablet')
  await page.getByLabel('Time').selectOption('morning')
  await page.getByLabel('Food timing').selectOption('after_food')
  await page.getByLabel('Reviewed spoken script').fill('Reviewed fictional Tamil script')
  await page.getByRole('button', { name: 'Save review' }).click()
  await page.getByLabel('Package photograph').setInputFiles(resolve(process.cwd(), '../fixtures/assets/package-a.png'))
  await page.getByRole('checkbox', { name: 'I verified this package matches the medicine' }).check()
  await page.getByRole('button', { name: 'Save review' }).click()
  await expect(page.getByText('Revision 4', { exact: true })).toBeVisible()
}

export async function openPublishedPatient(page: Page) {
  await reviewedPlan(page)
  await page.getByRole('button', { name: 'Approve plan' }).click()
  await page.getByRole('link', { name: 'Continue to voice instructions' }).click()
  await page.getByRole('button', { name: 'Generate' }).click()
  await page.getByRole('button', { name: 'Play preview' }).click()
  await page.getByRole('button', { name: 'Approve audio' }).click()
  await page.getByRole('button', { name: 'Publish plan' }).click()
  await page.getByRole('link', { name: 'Open patient view' }).click()
}
