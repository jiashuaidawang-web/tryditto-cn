import { expect, test, type Page } from '@playwright/test';

/**
 * Business E2E for /knowledge against isolated demo API + PostgreSQL.
 * Core path hits real API (not mocked). Demo login only — no SMS.
 */
const code = process.env.MATCH_LAB_CODE || '888888';

test.describe('knowledge center business flow', () => {
  test('ingest answers, open knowledge, confirm and reject proposals, reload', async ({ page }) => {
    page.on('pageerror', (err) => console.log('PAGEERROR', err.message));
    page.on('console', (msg) => {
      if (msg.type() === 'error') console.log('CONSOLE', msg.text());
    });

    const phone = '139' + Math.floor(Math.random() * 1e8).toString().padStart(8, '0');
    await login(page, phone);
    const token = await readToken(page);
    expect(token).toBeTruthy();

    // Seed structured answers via real API (not UI questionnaire walk).
    await seedAnswers(page, token!);
    await page.evaluate(async (tok) => {
      const res = await fetch('/api/v5/me/knowledge/ingest-onboarding', {
        method: 'POST',
        headers: { Authorization: `Bearer ${tok}`, Accept: 'application/json' },
      });
      if (!res.ok) throw new Error('ingest failed ' + res.status + ' ' + (await res.text()));
    }, token);

    await page.goto('/knowledge?lang=zh');
    await expect(page.getByText('知识中心').first()).toBeVisible({ timeout: 20_000 });
    await expect(page.getByRole('heading', { name: '待确认' })).toBeVisible();
    await expect(page.getByText('匹配授权与知识确认是两件不同的事')).toBeVisible();
    const pendingTitle = page.getByTestId('proposal-title').first();
    await expect(pendingTitle).toBeVisible({ timeout: 15_000 });
    await expect(pendingTitle).toHaveText(/[\u4e00-\u9fff]/);
    expect((await pendingTitle.innerText()).trim()).not.toMatch(/^[\[{]/);

    const pendingCard = page.locator('button.app-card').filter({ hasText: '查看' }).first();
    await expect(pendingCard).toBeVisible({ timeout: 15_000 });
    await pendingCard.click();
    await expect(page).toHaveURL(/\/knowledge\/proposals\/\d+/);
    await expect(page.getByText('确认知识提案').first()).toBeVisible({ timeout: 15_000 });

    await page.route('**/api/v5/me/knowledge/proposals/**/confirm', async (route) => {
      if (route.request().method() !== 'POST') return route.continue();
      return route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({ code: 'INTERNAL', detail: '提案更新失败' }),
      });
    });
    await page.getByRole('button', { name: '确认', exact: true }).click();
    await expect(page.getByText('提案更新失败')).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText('已保存')).toHaveCount(0);
    await expect(page.getByTestId('server-body')).toHaveCount(0);
    await page.unroute('**/api/v5/me/knowledge/proposals/**/confirm');

    const [confirmReq, confirmRes] = await Promise.all([
      page.waitForRequest(
        (r) => r.method() === 'POST' && /\/proposals\/\d+\/confirm$/.test(r.url()),
        { timeout: 30_000 },
      ),
      page.waitForResponse(
        (r) => r.request().method() === 'POST' && /\/proposals\/\d+\/confirm$/.test(r.url()) && r.ok(),
        { timeout: 30_000 },
      ),
      page.getByRole('button', { name: '确认', exact: true }).click(),
    ]);
    expect(confirmReq.headers()['idempotency-key']).toBeTruthy();
    const posted = JSON.parse(confirmReq.postData() ?? '{}') as { baseRevision?: number; proposalDigest?: string };
    expect(posted.baseRevision).toEqual(expect.any(Number));
    expect(posted.proposalDigest).toMatch(/^[0-9a-f]{64}$/);
    expect(confirmRes.ok()).toBeTruthy();
    await expect(page.getByTestId('server-body')).toContainText('USER_CONFIRMED');
    await page.getByRole('button', { name: '返回' }).click();
    await expect(page).toHaveURL(/\/knowledge(\?|$)/);

    const more = page.locator('button.app-card').filter({ hasText: '查看' });
    await expect(more.first()).toBeVisible({ timeout: 15_000 });
    await more.first().click();
    await expect(page).toHaveURL(/\/knowledge\/proposals\/\d+/);

    await page.route('**/api/v5/me/knowledge/proposals/**/reject', async (route) => {
      if (route.request().method() !== 'POST') return route.continue();
      return route.abort('failed');
    });
    await page.getByRole('button', { name: '否定' }).click();
    await expect(page.getByText('网络失败，没有写入成功')).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText('已保存')).toHaveCount(0);
    await page.unroute('**/api/v5/me/knowledge/proposals/**/reject');

    await Promise.all([
      page.waitForResponse(
        (r) => r.request().method() === 'POST' && r.url().includes('/reject') && r.ok(),
        { timeout: 30_000 },
      ),
      page.getByRole('button', { name: '否定' }).click(),
    ]);
    await expect(page.getByTestId('server-body')).toContainText('USER_REJECTED');
    await page.getByRole('button', { name: '返回' }).click();

    await page.reload();
    await expect(page.getByRole('heading', { name: '已确认' })).toBeVisible({ timeout: 15_000 });
    await expect(page.getByRole('heading', { name: '已拒绝' })).toBeVisible();
    const confirmedTitle = page.getByTestId('claim-title').first();
    await expect(confirmedTitle).toBeVisible();
    const confirmedLabel = (await confirmedTitle.innerText()).trim();
    expect(confirmedLabel).toMatch(/[\u4e00-\u9fff]/);
    expect(confirmedLabel).not.toMatch(/^[\[{]/);
    expect(confirmedLabel).not.toContain('canonicalPredicate');

    const server = await page.evaluate(async (tok) => {
      const headers = { Authorization: `Bearer ${tok}`, Accept: 'application/json' };
      const proposalsRes = await fetch('/api/v5/me/knowledge/proposals', { headers });
      const claimsRes = await fetch('/api/v5/me/knowledge/claims', { headers });
      return {
        proposalsStatus: proposalsRes.status,
        claimsStatus: claimsRes.status,
        proposals: await proposalsRes.text(),
        claims: await claimsRes.text(),
      };
    }, token);
    expect(server.proposalsStatus).toBe(200);
    expect(server.claimsStatus).toBe(200);
    expect(server.proposals).toContain('"CONFIRMED"');
    expect(server.proposals).toContain('"REJECTED"');
    expect(server.claims).toContain('USER_CONFIRMED');
    expect(server.claims).not.toContain('USER_REJECTED');

    const revised = await page.evaluate(async (tok) => {
      const res = await fetch('/api/v5/me/knowledge/revise', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${tok}`,
          'Content-Type': 'application/json',
          Accept: 'application/json',
          'Idempotency-Key': `e2e-revise-gender-${Date.now()}`,
        },
        body: JSON.stringify({ questionId: 'gender', value: 'woman' }),
      });
      return { ok: res.ok, status: res.status, body: (await res.text()).slice(0, 400) };
    }, token);
    expect(revised.ok, JSON.stringify(revised)).toBeTruthy();
    await page.reload();
    await expect(page.getByRole('heading', { name: '待确认' })).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText('知识中心').first()).toBeVisible();
  });
});

async function seedAnswers(page: Page, token: string) {
  const answers: Array<[string, unknown]> = [
    ['isStudent', 'yes'],
    ['name', 'E2E知识'],
    ['gender', 'man'],
    ['expectedGender', ['women']],
    ['birthday', '2004-05-01'],
    ['hobbies', ['music', 'reading']],
    ['musicSound', ['indie']],
    ['firstDateBudget', '20to50'],
    ['relationshipLooking', ['serious']],
    ['matchingStyle', 'steady'],
  ];
  for (const [qid, value] of answers) {
    const result = await page.evaluate(
      async ({ token, qid, value }) => {
        const res = await fetch(`/api/onboarding/answers/${qid}`, {
          method: 'PUT',
          headers: {
            Authorization: `Bearer ${token}`,
            'Content-Type': 'application/json',
            Accept: 'application/json',
          },
          body: JSON.stringify({ value }),
        });
        return { ok: res.ok, status: res.status, body: (await res.text()).slice(0, 300) };
      },
      { token, qid, value },
    );
    expect(result.ok, `${qid} → ${result.status} ${result.body}`).toBeTruthy();
  }
}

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
  await page.waitForURL(/\/(home|onboarding|consents|knowledge|you)/, { timeout: 20_000 });
}
