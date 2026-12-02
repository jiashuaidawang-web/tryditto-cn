import { expect, test, type Page } from '@playwright/test';

/**
 * Browser E2E for /consents. Requires a live API (MATCH_LAB_API) with demo login.
 * V5 CI frontend job currently builds only — if this file is not executed in CI, record NOT_RUN.
 */
const code = process.env.MATCH_LAB_CODE || '888888';
const api = process.env.MATCH_LAB_API || 'http://127.0.0.1:8080';

test('consent center shows independent purposes and opens matching page', async ({ page }) => {
  const phone = '139' + Math.floor(Math.random() * 1e8).toString().padStart(8, '0');
  await login(page, phone);
  await page.goto('/consents?lang=zh');
  await expect(page.getByText('授权中心')).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText('匹配授权')).toBeVisible();
  await expect(page.getByText('个人学习授权')).toBeVisible();
  await expect(page.getByText('全局训练授权')).toBeVisible();
  await expect(page.getByText('模型处理权限')).toBeVisible();
  await page.getByRole('button', { name: '打开匹配授权' }).click();
  await expect(page).toHaveURL(/\/matching-consent/);
});

async function login(page: Page, phone: string) {
  await page.goto('/login?lang=zh');
  await page.locator('input[type="tel"]').fill(phone);
  await page.locator('input[autocomplete="one-time-code"]').fill(code);
  const terms = page.locator('input[type="checkbox"]');
  if (await terms.count()) await terms.first().check();
  await page.locator('form button[type="submit"]').click();
  await page.waitForURL(/\/(home|onboarding)/, { timeout: 20_000 });
  // Skip onboarding for consent-page reachability when required.
  if (page.url().includes('/onboarding')) {
    await page.goto('/consents?lang=zh');
  }
  void api;
}
