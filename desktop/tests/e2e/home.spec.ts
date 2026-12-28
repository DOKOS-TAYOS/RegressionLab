import { _electron as electron, expect, test } from "@playwright/test";
import path from "node:path";

test("desktop shell boots to the home screen", async () => {
  const app = await electron.launch({
    args: [path.resolve(__dirname, "../..")],
  });

  try {
    const window = await app.firstWindow();
    await expect(window.getByRole("heading", { name: "RegressionLab", exact: true })).toBeVisible();
  } finally {
    await app.close();
  }
});
