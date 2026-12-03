import { expect, test, type Page } from '@playwright/test';

/**
 * Business E2E for /ditto against the isolated demo API.
 * The conversation, proposal, and stop state come from the server.
 */
const code = process.env.MATCH_LAB_CODE || '888888';

test.describe('message ditto business flow', () => {
  test('start, answer, open the proposal, and stop on the server', async ({ page }) => {
    const phone = '139' + Math.floor(Math.random() * 1e8).toString().padStart(8, '0');
    await login(page, phone);
    await page.goto('/ditto?lang=zh');
    await expect(page.getByText('不是模型理解').first()).toBeVisible({ timeout: 20_000 });
    await page.getByTestId('ditto-start').click();
    await expect(page.getByTestId('ditto-message').first()).toContainText('不是模型理解');
    await page.getByTestId('ditto-input').fill('lifePartner');
    await page.getByTestId('ditto-send').click();
    const proposal = page.getByTestId('ditto-proposal').first();
    await expect(proposal).toBeVisible({ timeout: 20_000 });
    await expect(proposal).toContainText('Ditto 想进一步确认你的想法');
    await proposal.click();
    await expect(page).toHaveURL(/\/knowledge\/proposals\/\d+/);
    await page.goto('/ditto?lang=zh');
    await page.getByTestId('ditto-stop').click();
    await expect(page.getByTestId('ditto-stopped')).toBeVisible({ timeout: 15_000 });
    await page.reload();
    await expect(page.getByTestId('ditto-stopped')).toBeVisible({ timeout: 15_000 });
  });
});

async function login(page: Page, phone: string) {
  await page.goto('/login?lang=zh');
  await page.locator('input[type="tel"]').fill(phone);
  const send = page.locator('.lg-send');
  if (await send.count()) {
    await send.click();
    await page
      .getByText(/验证码已发送|sent/i)
      .or(page.locator('.lg-send:disabled'))
      .first()
      .waitFor({ timeout: 8_000 })
      .catch(() => undefined);
  }
  await page.locator('input[autocomplete="one-time-code"], input[inputmode="numeric"]').last().fill(code);
  const terms = page.locator('input[type="checkbox"]');
  if (await terms.count()) await terms.first().check();
  const submit = page.locator('.lg-submit');
  if (await submit.count()) await submit.click();
  else await page.locator('form button[type="submit"]').click();
  await page.waitForURL(/\/(home|onboarding|consents|knowledge|you|ditto)/, { timeout: 20_000 });
}
