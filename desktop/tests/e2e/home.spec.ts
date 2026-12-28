import { _electron as electron, expect, test } from "@playwright/test";
import path from "node:path";

test("desktop shell boots to the home screen", async () => {
  const headlessArgs =
    process.platform === "linux" && process.env.REGRESSIONLAB_E2E_HEADLESS === "1"
      ? ["--ozone-platform=headless", "--disable-gpu", "--disable-gpu-compositing"]
      : [];
  const app = await electron.launch({
    args: [...headlessArgs, path.resolve(__dirname, "../..")],
  });

  try {
    const window = await app.firstWindow();
    await expect(window.getByRole("heading", { name: "RegressionLab", exact: true })).toBeVisible();
  } finally {
    await app.close();
  }
});
