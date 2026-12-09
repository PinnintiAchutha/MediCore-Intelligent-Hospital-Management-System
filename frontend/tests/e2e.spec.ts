import { expect, test } from "@playwright/test";

test.describe("MediCore Enterprise E2E Flows", () => {
  test("login screen renders role quick-fill buttons and authenticates admin", async ({ page }) => {
    await page.goto("/login");
    await expect(page.getByText("Sign In to MediCore")).toBeVisible();
    await page.getByRole("button", { name: "Hospital Admin" }).click();
    await page.getByRole("button", { name: "Sign In" }).click();
    await expect(page).toHaveURL(/\/dashboard/);
    await expect(page.getByText(/Hospital Administration Dashboard/i)).toBeVisible();
  });

  test("navigates across clinical and operational modules", async ({ page }) => {
    await page.goto("/login");
    await page.getByRole("button", { name: "Super Admin" }).click();
    await page.getByRole("button", { name: "Sign In" }).click();
    await page.waitForURL(/\/dashboard/);

    await page.getByRole("link", { name: "Patients & Portal" }).click();
    await expect(page.getByText("Patient Registry & Portal Directory")).toBeVisible();

    await page.getByRole("link", { name: "Pharmacy & Rx" }).click();
    await expect(page.getByText("Pharmacy Prescriptions & Dispensing")).toBeVisible();

    await page.getByRole("link", { name: "AI Intelligence & OCR" }).click();
    await expect(page.getByText(/Clinical AI Decision-Support Guardrail/i)).toBeVisible();
  });

  test("visual bed board, triage console, and lab/imaging workbench load cleanly", async ({ page }) => {
    await page.goto("/login");
    await page.getByRole("button", { name: "Super Admin" }).click();
    await page.getByRole("button", { name: "Sign In" }).click();
    await page.waitForURL(/\/dashboard/);

    await page.getByRole("link", { name: "Visual Bed Board" }).click();
    await expect(page).toHaveURL(/\/bed-board/);

    await page.getByRole("link", { name: "Triage Acuity Board" }).click();
    await expect(page).toHaveURL(/\/triage-console/);

    await page.getByRole("link", { name: "Lab & Imaging Desk" }).click();
    await expect(page).toHaveURL(/\/lab-imaging-workbench/);
  });

  test("insurance claims, procurement, payroll, and notifications center operate end-to-end", async ({ page }) => {
    await page.goto("/login");
    await page.getByRole("button", { name: "Super Admin" }).click();
    await page.getByRole("button", { name: "Sign In" }).click();
    await page.waitForURL(/\/dashboard/);

    await page.getByRole("link", { name: "Insurance Claims" }).click();
    await expect(page).toHaveURL(/\/insurance-claims/);

    await page.getByRole("link", { name: "Procurement & POs" }).click();
    await expect(page).toHaveURL(/\/procurement/);

    await page.getByRole("link", { name: "Payroll & Payslips" }).click();
    await expect(page).toHaveURL(/\/payroll-console/);

    await page.getByRole("link", { name: "Notifications Center" }).click();
    await expect(page).toHaveURL(/\/notifications/);
    await expect(page.getByText(/Notifications & Alert Templates/i)).toBeVisible();
  });
});
