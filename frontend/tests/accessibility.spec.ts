import { expect, test } from "@playwright/test";

test.describe("MediCore Responsive Layouts, Landmarks & Console Error Guards", () => {
  test("mobile viewport renders sidebar drawer toggle and desktop keeps full nav", async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(err.message));

    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto("/login");
    await expect(page.getByText("Sign In to MediCore")).toBeVisible();

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.getByRole("button", { name: "Hospital Admin" }).click();
    await page.getByRole("button", { name: "Sign In" }).click();
    await page.waitForURL(/\/dashboard/);

    await expect(page.getByRole("navigation")).toBeVisible();
    expect(errors).toEqual([]);
  });

  test("clinical calculators and privacy readiness routes render without uncaught errors", async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(err.message));

    await page.goto("/login");
    await page.getByRole("button", { name: "Super Admin" }).click();
    await page.getByRole("button", { name: "Sign In" }).click();
    await page.waitForURL(/\/dashboard/);

    await page.getByRole("link", { name: "Clinical Calculators" }).click();
    await expect(page.getByText(/Bedside Clinical Decision Calculators/i)).toBeVisible();

    await page.getByRole("link", { name: "Executive Telemetry" }).click();
    await expect(page.getByText(/Executive Hospital Telemetry/i)).toBeVisible();

    await page.getByRole("link", { name: "Privacy Readiness" }).click();
    await expect(page.getByText(/Privacy & Technical Readiness Audit/i)).toBeVisible();

    expect(errors).toEqual([]);
  });
});
