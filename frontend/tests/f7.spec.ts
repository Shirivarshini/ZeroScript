import { expect, test } from '@playwright/test'
import { openPublishedPatient } from './plan-helpers'

test('patient controls meet target size and contrast at narrow and desktop widths', async ({ page }, testInfo) => {
  await page.setViewportSize(testInfo.project.name === 'mobile' ? { width: 320, height: 700 } : { width: 1280, height: 800 })
  await openPublishedPatient(page)
  const controls = page.locator('.patient-page button, .patient-page a')
  for (const control of await controls.all()) {
    const box = await control.boundingBox()
    expect(box).not.toBeNull()
    expect(box!.width).toBeGreaterThanOrEqual(48)
    expect(box!.height).toBeGreaterThanOrEqual(48)
  }
  const contrast = await page.getByRole('button', { name: 'Play introduction and all instructions' }).evaluate(element => {
    const style = getComputedStyle(element)
    function luminance(color: string) {
      const values = color.match(/[\d.]+/g)!.slice(0, 3).map(Number).map(value => value / 255)
      const [r, g, b] = values.map(value => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4)
      return 0.2126 * r + 0.7152 * g + 0.0722 * b
    }
    const a = luminance(style.color)
    const b = luminance(style.backgroundColor)
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)
  })
  expect(contrast).toBeGreaterThanOrEqual(4.5)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  await page.emulateMedia({ forcedColors: 'active' })
  await expect(page.getByRole('button', { name: 'Play instruction 1' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Open Show Me' })).toBeVisible()
})

test('Show Me moves keyboard focus through each step', async ({ page }) => {
  await openPublishedPatient(page)
  await page.getByRole('link', { name: 'Open Show Me' }).click()
  await expect(page.getByRole('button', { name: 'Start Show Me' })).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('button', { name: 'Replay question' })).toBeFocused()
  await page.keyboard.press('Tab')
  await expect(page.getByRole('button', { name: 'Choose picture 1' })).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('img', { name: 'Correct' })).toBeFocused()
  await page.keyboard.press('Tab')
  await expect(page.getByRole('button', { name: 'Continue to next step' })).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('button', { name: 'Replay question' })).toBeFocused()
})
