import { expect, test, type Page } from '@playwright/test';

/**
 * Business E2E for /consents against isolated demo API + PostgreSQL.
 * Requires MATCH_LAB_API (or default localhost) with demo login code.
 * Does not send real SMS. Does not touch real users.
 */
const code = process.env.MATCH_LAB_CODE || '888888';

test.describe('consents center business flow', () => {
  test('grant learning + training, revoke training, refresh, MATCH jump, policy-fail revoke', async ({
    page,
  }) => {
    page.on('pageerror', (err) => console.log('PAGEERROR', err.message));
    page.on('console', (msg) => {
      if (msg.type() === 'error') console.log('CONSOLE', msg.text());
    });

    const phone = '139' + Math.floor(Math.random() * 1e8).toString().padStart(8, '0');
    await login(page, phone);

    await page.goto('/consents?lang=zh');
    await expect(page.getByText('授权中心').first()).toBeVisible({ timeout: 20_000 });
    await expect(page.getByText('个人学习授权', { exact: true }).first()).toBeVisible();
    await expect(page.getByText('全局训练授权', { exact: true }).first()).toBeVisible();

    const learningCard = page.locator('.app-card').filter({ hasText: '个人学习授权' });
    const trainingCard = page.locator('.app-card').filter({ hasText: '全局训练授权' });

    await expect(learningCard.getByRole('button', { name: '授权' })).toBeEnabled({ timeout: 20_000 });
    await clickAndWaitPut(page, learningCard.getByRole('button', { name: '授权' }), 'PERSONAL_LEARNING');
    await expect(learningCard.getByText('已授权')).toBeVisible({ timeout: 15_000 });

    await expect(trainingCard.getByRole('button', { name: '授权' })).toBeEnabled({ timeout: 15_000 });
    await clickAndWaitPut(page, trainingCard.getByRole('button', { name: '授权' }), 'GLOBAL_MODEL_TRAINING');
    await expect(trainingCard.getByText('已授权')).toBeVisible({ timeout: 15_000 });

    page.once('dialog', (d) => d.accept());
    await clickAndWaitPut(page, trainingCard.getByRole('button', { name: '撤回' }), 'GLOBAL_MODEL_TRAINING');
    await expect(trainingCard.getByText('已撤回')).toBeVisible({ timeout: 15_000 });

    await page.reload();
    await expect(page.getByText('授权中心').first()).toBeVisible({ timeout: 15_000 });
    await expect(learningCard.getByText('已授权')).toBeVisible({ timeout: 15_000 });
    await expect(trainingCard.getByText('已撤回')).toBeVisible({ timeout: 15_000 });

    await page.getByRole('button', { name: '打开匹配授权' }).click();
    await expect(page).toHaveURL(/\/(matching-consent|onboarding)/);

    await page.goto('/consents?lang=zh');
    await expect(page.getByText('授权中心').first()).toBeVisible({ timeout: 15_000 });
    await page.route('**/api/v5/me/consent-policies/**', (route) =>
      route.fulfill({ status: 500, contentType: 'application/json', body: '{"code":"INTERNAL"}' }),
    );
    await page.reload();
    await expect(page.getByText(/政策加载失败|Policy load failed/)).toBeVisible({ timeout: 15_000 });
    page.once('dialog', (d) => d.accept());
    const learningAfter = page.locator('.app-card').filter({ hasText: '个人学习授权' });
    if (await learningAfter.getByRole('button', { name: '撤回' }).count()) {
      await clickAndWaitPut(page, learningAfter.getByRole('button', { name: '撤回' }), 'PERSONAL_LEARNING', false);
      await expect(learningAfter.getByText('已撤回')).toBeVisible({ timeout: 15_000 });
    }

    await page.unroute('**/api/v5/me/consent-policies/**');
    await page.route('**/api/v5/me/consents/**', async (route) => {
      if (route.request().method() === 'PUT') {
        return route.fulfill({ status: 500, contentType: 'application/json', body: '{"code":"INTERNAL"}' });
      }
      return route.continue();
    });
    await page.reload();
    await expect(page.getByText('授权中心').first()).toBeVisible({ timeout: 15_000 });
    const grantAgain = page.getByRole('button', { name: '授权' }).first();
    if (await grantAgain.count()) {
      await grantAgain.click();
      await expect(page.getByText(/授权更新失败|Could not update|幂等或政策冲突/)).toBeVisible({
        timeout: 15_000,
      });
      await expect(page.getByText('已保存')).toHaveCount(0);
    }
  });
});

async function clickAndWaitPut(
  page: Page,
  button: ReturnType<Page['getByRole']>,
  purpose: string,
  requireOk = true,
) {
  const pending = page.waitForResponse(
    (r) =>
      r.request().method() === 'PUT' &&
      r.url().includes(`/api/v5/me/consents/${purpose}`) &&
      (!requireOk || r.ok()),
    { timeout: 30_000 },
  );
  await button.click();
  const res = await pending;
  console.log('PUT', purpose, res.status(), res.url());
}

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
  await page.waitForURL(/\/(home|onboarding|consents)/, { timeout: 20_000 });
}
