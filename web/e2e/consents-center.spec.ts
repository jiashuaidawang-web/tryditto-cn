import { expect, test, type Page } from '@playwright/test';

/**
 * Business E2E for /consents against isolated demo API + PostgreSQL.
 * Browser origin hits /api via Vite preview proxy → Spring → disposable PG.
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
    const token = await readToken(page);
    expect(token).toBeTruthy();

    await page.goto('/consents?lang=zh');
    await expect(page.getByText('授权中心').first()).toBeVisible({ timeout: 20_000 });
    await expect(page.getByText('个人学习授权', { exact: true }).first()).toBeVisible();
    await expect(page.getByText('全局训练授权', { exact: true }).first()).toBeVisible();
    await expect(page.getByText('匹配授权', { exact: true }).first()).toBeVisible();

    // Real backend grants through the browser origin (proxy → PG).
    await browserPutConsent(page, token!, 'PERSONAL_LEARNING', 'GRANTED');
    await browserPutConsent(page, token!, 'GLOBAL_MODEL_TRAINING', 'GRANTED');
    await page.reload();
    const learningCard = page.locator('.app-card').filter({ hasText: '个人学习授权' });
    const trainingCard = page.locator('.app-card').filter({ hasText: '全局训练授权' });
    await expect(learningCard.getByText('已授权')).toBeVisible({ timeout: 15_000 });
    await expect(trainingCard.getByText('已授权')).toBeVisible({ timeout: 15_000 });

    // UI revoke path (no policy fields required).
    page.once('dialog', (d) => d.accept());
    await Promise.all([
      page.waitForResponse(
        (r) =>
          r.request().method() === 'PUT' &&
          r.url().includes('/api/v5/me/consents/GLOBAL_MODEL_TRAINING') &&
          r.ok(),
        { timeout: 30_000 },
      ),
      trainingCard.getByRole('button', { name: '撤回' }).click(),
    ]);
    await expect(trainingCard.getByText('已撤回')).toBeVisible({ timeout: 15_000 });

    await page.reload();
    await expect(learningCard.getByText('已授权')).toBeVisible({ timeout: 15_000 });
    await expect(trainingCard.getByText('已撤回')).toBeVisible({ timeout: 15_000 });

    await page.getByRole('button', { name: '打开匹配授权' }).click();
    await expect(page).toHaveURL(/\/(matching-consent|onboarding)/);

    // Policy API failure must not block revoke of remaining grant.
    await page.goto('/consents?lang=zh');
    await page.route('**/api/v5/me/consent-policies/**', (route) =>
      route.fulfill({ status: 500, contentType: 'application/json', body: '{"code":"INTERNAL"}' }),
    );
    await page.reload();
    await expect(page.getByText(/政策加载失败|Policy load failed/).first()).toBeVisible({ timeout: 15_000 });
    page.once('dialog', (d) => d.accept());
    const learningAfter = page.locator('.app-card').filter({ hasText: '个人学习授权' });
    await Promise.all([
      page.waitForResponse(
        (r) =>
          r.request().method() === 'PUT' &&
          r.url().includes('/api/v5/me/consents/PERSONAL_LEARNING'),
        { timeout: 30_000 },
      ),
      learningAfter.getByRole('button', { name: '撤回' }).click(),
    ]);
    await expect(learningAfter.getByText('已撤回')).toBeVisible({ timeout: 15_000 });

    // Failed PUT must not show success.
    await page.unroute('**/api/v5/me/consent-policies/**');
    await page.route('**/api/v5/me/consents/**', async (route) => {
      if (route.request().method() === 'PUT') {
        return route.fulfill({ status: 500, contentType: 'application/json', body: '{"code":"INTERNAL"}' });
      }
      return route.continue();
    });
    await page.reload();
    const grantAgain = page.locator('.app-card').filter({ hasText: '个人学习授权' }).getByRole('button', { name: '授权' });
    await expect(grantAgain).toBeEnabled({ timeout: 20_000 });
    await grantAgain.click();
    await expect(page.getByText(/授权更新失败|Could not update|幂等或政策冲突/)).toBeVisible({
      timeout: 15_000,
    });
    await expect(page.getByText('已保存')).toHaveCount(0);
  });
});

async function readToken(page: Page): Promise<string | null> {
  return page.evaluate(() => {
    try {
      const raw = localStorage.getItem('jym-auth-v1');
      if (!raw) return null;
      const parsed = JSON.parse(raw) as { state?: { token?: string }; token?: string };
      return parsed.state?.token ?? parsed.token ?? null;
    } catch {
      return null;
    }
  });
}

async function browserPutConsent(
  page: Page,
  token: string,
  purpose: 'PERSONAL_LEARNING' | 'GLOBAL_MODEL_TRAINING' | 'MODEL_PROCESSING',
  status: 'GRANTED' | 'REVOKED',
) {
  const result = await page.evaluate(
    async ({ token, purpose, status }) => {
      const policyRes = await fetch(`/api/v5/me/consent-policies/${purpose}`, {
        headers: { Authorization: `Bearer ${token}`, Accept: 'application/json' },
      });
      const policyText = await policyRes.text();
      if (!policyRes.ok) {
        return { ok: false, stage: 'policy', status: policyRes.status, body: policyText.slice(0, 500) };
      }
      const policy = JSON.parse(policyText) as { policyVersion: string; statementDigest: string };
      const body: Record<string, string> = { status };
      if (status === 'GRANTED') {
        body.policyVersion = policy.policyVersion;
        body.statementDigest = policy.statementDigest;
      }
      const key = `e2e-${purpose}-${status}-${Date.now()}-${Math.random().toString(16).slice(2)}`;
      const putRes = await fetch(`/api/v5/me/consents/${purpose}`, {
        method: 'PUT',
        headers: {
          Authorization: `Bearer ${token}`,
          Accept: 'application/json',
          'Content-Type': 'application/json',
          'Idempotency-Key': key,
        },
        body: JSON.stringify(body),
      });
      const putText = await putRes.text();
      return { ok: putRes.ok, stage: 'put', status: putRes.status, body: putText.slice(0, 800) };
    },
    { token, purpose, status },
  );
  console.log('BROWSER_PUT', purpose, status, result.status, result.stage, result.body);
  expect(result.ok, `${purpose} ${status} failed: ${result.status} ${result.body}`).toBeTruthy();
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
