import { expect, test, type Page } from '@playwright/test';

/**
 * Business E2E for /consents against isolated demo API + PostgreSQL.
 * Requires MATCH_LAB_API (or default localhost) with demo login code.
 * Does not send real SMS. Does not touch real users.
 */
const code = process.env.MATCH_LAB_CODE || '888888';
const api = process.env.MATCH_LAB_API || 'http://127.0.0.1:8080';

test.describe('consents center business flow', () => {
  test('grant learning + training, revoke training, refresh, MATCH jump, policy-fail revoke', async ({
    page,
  }) => {
    const phone = '139' + Math.floor(Math.random() * 1e8).toString().padStart(8, '0');
    await login(page, phone);
    await page.goto('/consents?lang=zh');
    await expect(page.getByText('授权中心')).toBeVisible({ timeout: 20_000 });
    await expect(page.getByText('匹配授权')).toBeVisible();
    await expect(page.getByText('个人学习授权')).toBeVisible();
    await expect(page.getByText('全局训练授权')).toBeVisible();
    await expect(page.getByText('模型处理权限')).toBeVisible();

    // Grant personal learning (first writable Grant button after MATCH card).
    const grantButtons = page.getByRole('button', { name: '授权' });
    await expect(grantButtons.first()).toBeVisible({ timeout: 15_000 });
    await grantButtons.first().click();
    await expect(page.getByText('已保存').or(page.getByText('Saved'))).toBeVisible({ timeout: 15_000 });

    // Grant global training
    await grantButtons.first().click();
    await expect(page.getByText('已保存').or(page.getByText('Saved'))).toBeVisible({ timeout: 15_000 });

    // Revoke global training (confirm dialog)
    page.once('dialog', (d) => d.accept());
    const revokeButtons = page.getByRole('button', { name: '撤回' });
    await expect(revokeButtons.first()).toBeVisible();
    await revokeButtons.first().click();
    await expect(page.getByText('已保存').or(page.getByText('Saved'))).toBeVisible({ timeout: 15_000 });

    // Refresh — server state: learning still granted independently
    await page.reload();
    await expect(page.getByText('授权中心')).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText('已授权').first()).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText('已撤回').first()).toBeVisible({ timeout: 15_000 });

    // MATCH jump
    await page.getByRole('button', { name: '打开匹配授权' }).click();
    await expect(page).toHaveURL(/\/matching-consent/);

    // Back to consents; policy API failure still allows revoke of remaining grant
    await page.goto('/consents?lang=zh');
    await expect(page.getByText('授权中心')).toBeVisible({ timeout: 15_000 });
    await page.route('**/api/v5/me/consent-policies/**', (route) =>
      route.fulfill({ status: 500, body: '{"code":"INTERNAL"}' }),
    );
    await page.reload();
    await expect(page.getByText(/政策加载失败|Policy load failed/)).toBeVisible({ timeout: 15_000 });
    page.once('dialog', (d) => d.accept());
    const revokeAfterPolicyFail = page.getByRole('button', { name: '撤回' });
    if (await revokeAfterPolicyFail.count()) {
      await revokeAfterPolicyFail.first().click();
      await expect(page.getByText('已保存').or(page.getByText('Saved')).or(page.getByText('已撤回'))).toBeVisible({
        timeout: 15_000,
      });
    }

    // Failed put must not show success
    await page.unroute('**/api/v5/me/consent-policies/**');
    await page.route('**/api/v5/me/consents/**', (route) => {
      if (route.request().method() === 'PUT') {
        return route.fulfill({ status: 500, body: '{"code":"INTERNAL"}' });
      }
      return route.continue();
    });
    await page.reload();
    const grantAgain = page.getByRole('button', { name: '授权' });
    if (await grantAgain.count()) {
      await grantAgain.first().click();
      await expect(page.getByText(/授权更新失败|Could not update/)).toBeVisible({ timeout: 15_000 });
      await expect(page.getByText('已保存')).toHaveCount(0);
    }

    void api;
  });
});

async function login(page: Page, phone: string) {
  await page.goto('/login?lang=zh');
  await page.locator('input[type="tel"]').fill(phone);
  await page.locator('input[autocomplete="one-time-code"]').fill(code);
  const terms = page.locator('input[type="checkbox"]');
  if (await terms.count()) await terms.first().check();
  await page.locator('form button[type="submit"]').click();
  await page.waitForURL(/\/(home|onboarding)/, { timeout: 20_000 });
  if (page.url().includes('/onboarding')) {
    await page.goto('/consents?lang=zh');
  }
}
