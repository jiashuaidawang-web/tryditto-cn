import { expect, test, type Page } from "@playwright/test";

const ADMIN_USER = process.env.ADMIN_E2E_USERNAME || process.env.ADMIN_BOOTSTRAP_USERNAME || "admin01_ci";
const ADMIN_PASS = process.env.ADMIN_E2E_PASSWORD || process.env.ADMIN_BOOTSTRAP_PASSWORD || "Admin01-Ci-Bootstrap!";
const liveApi = !!(process.env.ADMIN_API_PROXY || process.env.CI);

async function login(page: Page, username: string, password: string) {
  await page.goto("/login");
  await page.getByTestId("login-username").fill(username);
  await page.getByTestId("login-password").fill(password);
  await page.getByTestId("login-submit").click();
}

test.describe("ADMIN-01 control plane", () => {
  test("login failure with bad password", async ({ page }) => {
    test.skip(!liveApi, "Needs live admin API (ADMIN_API_PROXY or CI)");
    await login(page, ADMIN_USER, "definitely-wrong-password-xxx");
    await expect(page.getByTestId("login-error")).toBeVisible({ timeout: 15_000 });
    await expect(page).toHaveURL(/\/login/);
  });

  test("login → overview → providers → configs → audit", async ({ page }) => {
    test.skip(!liveApi, "Needs live admin API (ADMIN_API_PROXY or CI)");

    await login(page, ADMIN_USER, ADMIN_PASS);
    await expect(page.getByTestId("overview-page")).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("nogo-badge")).toContainText("NO-GO");
    await expect(page.getByTestId("admin-username")).toBeVisible();
    await expect(page.getByTestId("page-status").first()).toContainText("IMPLEMENTED");

    await page.goto("/models/providers");
    await expect(page.getByTestId("providers-page")).toBeVisible({ timeout: 15_000 });
    await expect(page.getByTestId("providers-table")).toBeVisible();

    await page.goto("/configs");
    await expect(page.getByTestId("configs-page")).toBeVisible({ timeout: 15_000 });

    await page.goto("/budget/accounts");
    await expect(page.getByTestId("budget-accounts-page")).toBeVisible({ timeout: 15_000 });

    await page.goto("/agents/tasks");
    await expect(page.getByTestId("agents-tasks-page")).toBeVisible({ timeout: 15_000 });

    await page.goto("/security/audit");
    await expect(page.getByTestId("security-audit-page")).toBeVisible({ timeout: 15_000 });
    await expect(page.getByTestId("audit-table")).toBeVisible();
  });

  test("unimplemented menu shows honest status", async ({ page }) => {
    test.skip(!liveApi, "Needs live admin API");

    await login(page, ADMIN_USER, ADMIN_PASS);
    await expect(page.getByTestId("overview-page")).toBeVisible({ timeout: 20_000 });
    await page.goto("/user-intel");
    await expect(page.getByTestId("page-status").first()).toContainText("NOT_IMPLEMENTED");
    await expect(page.getByText(/未接入|占位|NOT_IMPLEMENTED/).first()).toBeVisible();
  });
});
