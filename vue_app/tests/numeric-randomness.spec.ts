import { test, expect, type Page, type Locator } from "@playwright/test";

async function generate(page: Page, button: Locator) {
  const finished = page.waitForResponse(async (response) => {
    if (!response.url().endsWith("/api/bridge") ||
        response.request().postDataJSON()?.method !== "tool.job.status") return false;
    return (await response.json()).result?.status === "done";
  });
  await button.click();
  const result = (await (await finished).json()).result.result;
  await expect(button).toBeEnabled();
  return result;
}

for (const mode of ["target", "range", "island"] as const) {
  test(`numeric ${mode}: fresh draws by default and fixed seeds only when enabled`, async ({ page }) => {
    if (mode === "island") {
      // Existing saved settings have a seed but no fixedSeed flag.
      await page.addInitScript(() => {
        localStorage.setItem("todo-island-tool", "numeric");
        localStorage.setItem("todo-island-numeric", JSON.stringify({
          n: 20, mean: 50, sd: 5, digits: 1,
          lower: null, upper: null, mode: "target", seed: 12,
        }));
      });
      await page.goto("/#/todo-island");
      await page.locator(".todo-island").hover();
    } else {
      await page.goto("/#/tools/numeric");
      await page.locator("#number-n").fill("20");
      if (mode === "range") {
        await page.getByRole("combobox", { name: "生成模式" }).click();
        await page.getByRole("option", { name: "按上下限均匀随机生成" }).click();
        await page.getByLabel("数值下限", { exact: true }).fill("1");
        await page.getByLabel("数值上限", { exact: true }).fill("100");
      }
    }
    const fixed = page.getByRole("checkbox", { name: "固定随机种子（复现结果）" });
    const button = mode === "island" ? page.locator(".todo-island-generate") : page.locator(".tool-form button").filter({ hasText: /生成模拟数据|正在生成|已自动复制/ });
    await expect(fixed).not.toBeChecked();
    await expect(page.getByLabel("随机种子", { exact: true })).toHaveCount(0);
    const first = await generate(page, button);
    const second = await generate(page, button);
    expect(first.params.seed).toBeNull();
    expect(second.params.seed).toBeNull();
    expect(second.values).not.toEqual(first.values);
    expect(second.values).toHaveLength(20);

    await fixed.check();
    const seed = page.getByLabel("随机种子", { exact: true });
    await expect(seed).toHaveValue("12");
    const fixedFirst = await generate(page, button);
    const fixedSecond = await generate(page, button);
    expect(fixedFirst.params.seed).toBe(12);
    expect(fixedSecond.values).toEqual(fixedFirst.values);

    await fixed.uncheck();
    const fresh = await generate(page, button);
    expect(fresh.params.seed).toBeNull();
    expect(fresh.values).not.toEqual(fixedFirst.values);
  });
}
