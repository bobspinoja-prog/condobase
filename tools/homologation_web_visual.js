const { chromium } = require("../frontend-web/node_modules/@playwright/test");
const fs = require("fs");
const path = require("path");

const ROOT = path.resolve(__dirname, "..");
const SCREENSHOTS = path.join(ROOT, "homologation", "screenshots");
const ARTIFACTS = path.join(ROOT, "homologation", "artifacts");
fs.mkdirSync(SCREENSHOTS, { recursive: true });
fs.mkdirSync(ARTIFACTS, { recursive: true });

const WEB_URL = process.env.CONDOBASE_WEB_URL || "http://127.0.0.1:3000";
const API_URL = process.env.CONDOBASE_API_URL || "http://127.0.0.1:8000";
const ADMIN_EMAIL = process.env.CONDOBASE_ADMIN_EMAIL || "admin@condobase.local";
const ADMIN_PASSWORD = process.env.CONDOBASE_ADMIN_PASSWORD || "admin123";

function stamp() {
  const date = new Date();
  return date.toISOString().replace(/[-:]/g, "").replace(/\..+/, "").replace("T", "-");
}

async function apiLogin() {
  const response = await fetch(`${API_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email: ADMIN_EMAIL, password: ADMIN_PASSWORD }),
  });
  if (!response.ok) throw new Error(`API login failed: ${response.status} ${await response.text()}`);
  return response.json();
}

async function apiSearch(token, q) {
  const response = await fetch(`${API_URL}/units/search?q=${encodeURIComponent(q)}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) throw new Error(`API search failed: ${response.status} ${await response.text()}`);
  return response.json();
}

async function login(page) {
  await page.goto(`${WEB_URL}/login`, { waitUntil: "networkidle" });
  await page.locator("#email").fill(ADMIN_EMAIL);
  await page.locator("#password").fill(ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Entrar" }).click();
  await page.waitForURL("**/dashboard", { timeout: 15000 });
  await page.getByRole("heading", { name: "Dashboard" }).waitFor({ timeout: 15000 });
}

async function createUnitOnWeb(page, marker) {
  await page.goto(`${WEB_URL}/units?new=1`, { waitUntil: "networkidle" });
  const formHeading = page.getByRole("heading", { name: "Nova unidade" });
  await formHeading.waitFor({ timeout: 15000 });
  const inputs = page.locator("form input");
  const condominiumValue = await page.locator("form select").nth(0).evaluate((select) => select.value);
  await page.locator("form select").nth(0).selectOption(condominiumValue);
  await inputs.nth(0).fill("WEB");
  await inputs.nth(1).fill(marker);
  await inputs.nth(2).fill("Rua Web Homologacao");
  await inputs.nth(3).fill("303");
  await inputs.nth(4).fill(`Morador Web ${marker}`);
  await inputs.nth(5).fill("Proprietario Web");
  await inputs.nth(6).fill("Locador Web");
  await inputs.nth(7).fill("11977776666");
  await inputs.nth(8).fill(`web.${marker.toLowerCase()}@condobase.local`);
  await page.locator("form textarea").fill("Criada pela homologacao visual via Playwright.");
  await page.locator("form select").nth(1).selectOption("ativo");
  await page.getByRole("button", { name: "Salvar unidade" }).click();
  await formHeading.waitFor({ state: "detached", timeout: 15000 });
}

async function inspectPage(page) {
  return page.evaluate(() => {
    const buttons = [...document.querySelectorAll("button, a")].map((el) => {
      const rect = el.getBoundingClientRect();
      return {
        text: (el.textContent || "").trim().slice(0, 60),
        width: Math.round(rect.width),
        height: Math.round(rect.height),
        visible: rect.width > 0 && rect.height > 0,
      };
    });
    const surface = document.querySelector(".surface, .surface-floating");
    const styles = surface ? getComputedStyle(surface) : null;
    return {
      width: window.innerWidth,
      height: window.innerHeight,
      scrollWidth: document.documentElement.scrollWidth,
      hasHorizontalOverflow: document.documentElement.scrollWidth > window.innerWidth + 2,
      visibleButtonCount: buttons.filter((button) => button.visible).length,
      zeroSizeButtons: buttons.filter((button) => !button.visible).slice(0, 10),
      backdropFilter: styles ? styles.backdropFilter || styles.webkitBackdropFilter || "" : "",
      bodyColor: getComputedStyle(document.body).color,
      bodyBackground: getComputedStyle(document.body).backgroundImage || getComputedStyle(document.body).backgroundColor,
    };
  });
}

async function captureViewport(browser, viewport, token, marker) {
  const context = await browser.newContext({ viewport });
  const page = await context.newPage();
  await login(page);
  await page.goto(`${WEB_URL}/dashboard`, { waitUntil: "networkidle" });
  const dashboardPath = path.join(SCREENSHOTS, `dashboard-${viewport.name}.png`);
  await page.screenshot({ path: dashboardPath, fullPage: true });
  const dashboardInspection = await inspectPage(page);

  await page.goto(`${WEB_URL}/units`, { waitUntil: "networkidle" });
  const unitsPath = path.join(SCREENSHOTS, `units-${viewport.name}.png`);
  await page.screenshot({ path: unitsPath, fullPage: true });
  const unitsInspection = await inspectPage(page);
  await context.close();

  return {
    viewport: viewport.name,
    screenshots: { dashboard: dashboardPath, units: unitsPath },
    dashboardInspection,
    unitsInspection,
  };
}

async function main() {
  const id = stamp();
  const marker = `PW${id.slice(-6)}`;
  const browser = await chromium.launch({ headless: true });
  const result = {
    startedAt: new Date().toISOString(),
    webUrl: WEB_URL,
    apiUrl: API_URL,
    createdMarker: marker,
    steps: [],
    visual: [],
  };

  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
    const page = await context.newPage();
    await login(page);
    result.steps.push({ name: "login web admin", ok: true });
    await createUnitOnWeb(page, marker);
    result.steps.push({ name: "criar unidade pelo Web", ok: true, marker });
    await context.close();

    const tokens = await apiLogin();
    const matches = await apiSearch(tokens.access_token, marker);
    result.steps.push({
      name: "confirmar unidade Web via API",
      ok: matches.some((unit) => unit.lot_number === marker),
      matches: matches.map((unit) => ({ id: unit.id, block_letter: unit.block_letter, lot_number: unit.lot_number })),
    });

    const viewports = [
      { name: "desktop", width: 1440, height: 1000 },
      { name: "tablet", width: 834, height: 1112 },
      { name: "mobile", width: 390, height: 844 },
    ];
    for (const viewport of viewports) {
      result.visual.push(await captureViewport(browser, viewport, tokens.access_token, marker));
    }

    result.ok =
      result.steps.every((step) => step.ok) &&
      result.visual.every(
        (entry) =>
          !entry.dashboardInspection.hasHorizontalOverflow &&
          !entry.unitsInspection.hasHorizontalOverflow &&
          entry.dashboardInspection.visibleButtonCount > 0 &&
          entry.unitsInspection.visibleButtonCount > 0,
      );
  } finally {
    await browser.close();
  }

  result.finishedAt = new Date().toISOString();
  fs.writeFileSync(path.join(ARTIFACTS, "web-visual-results.json"), JSON.stringify(result, null, 2), "utf-8");
  console.log(JSON.stringify(result, null, 2));
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
