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
    await expect(page.getByText('待确认').first()).toBeVisible();

    // Open first pending proposal card
    const pendingCard = page.locator('.app-card').filter({ hasText: '查看' }).first();
    await expect(pendingCard).toBeVisible({ timeout: 15_000 });
    await pendingCard.click();
    await expect(page).toHaveURL(/\/knowledge\/proposals\//);
    await expect(page.getByText('确认知识提案').first()).toBeVisible({ timeout: 15_000 });

    await Promise.all([
      page.waitForResponse(
        (r) =>
          r.request().method() === 'POST' &&
          r.url().includes('/api/v5/me/knowledge/proposals/') &&
          r.url().includes('/confirm') &&
          r.ok(),
        { timeout: 30_000 },
      ),
      page.getByRole('button', { name: '确认' }).click(),
    ]);
    await expect(page).toHaveURL(/\/knowledge/);

    // Reject another pending proposal if present
    const more = page.locator('.app-card').filter({ hasText: '查看' });
    if ((await more.count()) > 0) {
      await more.first().click();
      await Promise.all([
        page.waitForResponse(
          (r) =>
            r.request().method() === 'POST' &&
            r.url().includes('/reject') &&
            r.ok(),
          { timeout: 30_000 },
        ),
        page.getByRole('button', { name: '否定' }).click(),
      ]);
      await expect(page).toHaveURL(/\/knowledge/);
    }

    await page.reload();
    await expect(page.getByText('已确认').first()).toBeVisible({ timeout: 15_000 });

    // Bad digest must not show success
    const proposals = await page.evaluate(async (tok) => {
      const res = await fetch('/api/v5/me/knowledge/proposals?state=PENDING', {
        headers: { Authorization: `Bearer ${tok}`, Accept: 'application/json' },
      });
      return res.json();
    }, token);
    if (proposals.items?.length) {
      const p = proposals.items[0];
      const bad = await page.evaluate(
        async ({ tok, id, baseRevision }) => {
          const res = await fetch(`/api/v5/me/knowledge/proposals/${id}/confirm`, {
            method: 'POST',
            headers: {
              Authorization: `Bearer ${tok}`,
              'Content-Type': 'application/json',
              'Idempotency-Key': `e2e-bad-${Date.now()}`,
            },
            body: JSON.stringify({ baseRevision, proposalDigest: 'a'.repeat(64) }),
          });
          return { status: res.status, body: await res.text() };
        },
        { tok: token!, id: p.proposalId, baseRevision: proposals.knowledgeRevision ?? p.baseRevision },
      );
      expect(bad.status).toBe(409);
      expect(bad.body).toContain('PROPOSAL_DIGEST_MISMATCH');
    }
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
