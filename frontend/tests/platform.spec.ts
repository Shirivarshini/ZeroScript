import { expect, test } from '@playwright/test'
import { openPublishedPatient } from './plan-helpers'

test('every pharmacist page opens from the sidebar', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  await page.goto('/')
  const pages: [string, string][] = [['Patients', 'Patients'], ['Medication Plans', 'Medication Plans'], ['Create Plan', 'Create Plan'], ['Verification', 'Verification'], ['Voice Instructions', 'Voice Instructions'], ['Published Plans', 'Published Plans'], ['Comprehension Results', 'Comprehension Results'], ['Dashboard', 'Dashboard']]
  for (const [link, heading] of pages) {
    await page.getByRole('navigation', { name: 'Pharmacist workspace' }).getByRole('link', { name: link }).click()
    await expect(page.getByRole('heading', { level: 1, name: heading })).toBeVisible()
  }
  expect(errors).toEqual([])
})

test('results empty state, then results dashboard after a Show Me check', async ({ page }) => {
  await page.goto('/results')
  await expect(page.getByText('No Show Me sessions yet')).toBeVisible()
  await openPublishedPatient(page)
  await page.getByRole('link', { name: 'Open Show Me' }).click()
  await page.getByRole('button', { name: 'Start Show Me' }).click()
  await page.getByRole('button', { name: 'Choose picture 1' }).click()
  await page.getByRole('link', { name: 'Return to patient plan' }).click()
  await page.getByRole('link', { name: 'Return to pharmacist plan' }).click()
  await page.getByRole('navigation', { name: 'Pharmacist workspace' }).getByRole('link', { name: 'Comprehension Results' }).click()
  await expect(page.getByText('Individual patients')).toBeVisible()
  await expect(page.getByRole('cell', { name: 'DEMO-F4' }).or(page.getByRole('rowheader', { name: 'DEMO-F4' }))).toBeVisible()
})

test('patient medicine instructions page shows photo and plays audio without written text', async ({ page }) => {
  await openPublishedPatient(page)
  await page.getByRole('link', { name: 'Medicine instructions' }).click()
  await expect(page.getByRole('img', { name: /Verified medicine package 1/ })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Play instruction 1' })).toBeVisible()
  await expect(page.locator('.patient-page')).toHaveText('')
})

test('published version history shows, then archiving removes the plan from the active list', async ({ page }) => {
  await openPublishedPatient(page)
  await page.getByRole('link', { name: 'Return to pharmacist plan' }).click()
  await expect(page.getByRole('heading', { name: 'Published versions' })).toBeVisible()
  await expect(page.getByRole('rowheader', { name: '1 (current)' })).toBeVisible()
  page.once('dialog', dialog => void dialog.accept())
  await page.getByRole('button', { name: 'Archive plan' }).click()
  await expect(page.getByRole('heading', { level: 1, name: 'Medication Plans' })).toBeVisible()
  await expect(page.getByText('DEMO-F4')).toHaveCount(0)
})).toBeVisible()
  await expect(page.getByRole('button', { name: /^Archived \(1\)/ })).toBeVisible()
})
