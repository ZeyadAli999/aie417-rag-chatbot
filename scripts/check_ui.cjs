/* Verify the running LabFix app with real answers and capture desktop screenshots. */
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require(process.env.LABFIX_PLAYWRIGHT_MODULE || 'playwright');

const baseUrl = process.env.LABFIX_APP_URL || 'http://127.0.0.1:8501';
const screenshotDir = process.env.LABFIX_SCREENSHOT_DIR || path.join(__dirname, '..', '.cache', 'ui-captures');
const experiment = process.env.LABFIX_TEST_EXPERIMENT;
const supported = process.env.LABFIX_TEST_QUESTION || 'How can I list my local branches?';
const unsupported = process.env.LABFIX_TEST_UNSUPPORTED || "What exact NVIDIA Windows driver version is the minimum supported by PyTorch 2.4.1's official cu124 wheel on an RTX 3050?";
const sourceTitle = process.env.LABFIX_TEST_SOURCE || 'Git branch';
const sourcePath = process.env.LABFIX_TEST_SOURCE_PATH || '/Documentation/git-branch.adoc';

async function submit(page, question) {
  const input = page.getByPlaceholder('Describe an error or ask a question');
  await input.fill(question);
  await input.press('Enter');
}

async function expectText(page, text) {
  await page.getByText(text, { exact: true }).first().waitFor({ timeout: 300_000 });
}

async function navigate(page, view, header) {
  await page.locator('[data-testid="stSidebar"]').getByText(view, { exact: true }).click();
  await page.getByRole('heading', { name: header, exact: true }).waitFor();
}

async function screenshot(page, name, heading) {
  await page.getByRole('heading', { name: heading, exact: true }).scrollIntoViewIfNeeded();
  await page.getByRole('button', { name: 'Stop', exact: true }).waitFor({ state: 'hidden' });
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  await page.screenshot({ path: path.join(screenshotDir, name + '.png'), animations: 'disabled' });
}

async function checkEvaluation(page) {
  await navigate(page, 'Evaluation', 'Evaluation');
  await expectText(page, '18/18 cases completed');
  await expectText(page, 'Hit@5');
  await expectText(page, 'Median generation (s)');
  await expectText(page, 'Answer quality review');
  if (experiment === 'task012-final') {
    await expectText(page, 'AI-only · 18 cases');
    await expectText(page, '18 completed cases awaiting independent human review.');
  }
  await screenshot(page, 'evaluation', 'Evaluation');
  await page.getByText('Challenge', { exact: true }).click();
  await expectText(page, '6/6 cases completed');
  if (experiment) {
    const experimentInput = page.getByRole('combobox', { name: 'Experiment' });
    if (experiment === 'task012-final') {
      await page.getByText('Regression', { exact: true }).click();
      await expectText(page, '7/7 cases completed');
      await page.getByText('Challenge', { exact: true }).click();
    }
    await experimentInput.click();
    await page.getByRole('option', { name: 'TASK-007 initial', exact: true }).click();
    await page.getByText(/Qwen\/Qwen2\.5-1\.5B-Instruct/).first().waitFor();
    if (experiment === 'task012-final') {
      await page.getByText('Challenge', { exact: true }).click();
    }
    await expectText(page, '6/6 cases completed');
    if (experiment === 'task012-final') {
      await experimentInput.click();
      await page.getByRole('option', { name: 'task011-qwen3-vulkan', exact: true }).click();
      await page.getByText(/256 output tokens · llama.cpp b12868/).first().waitFor();
    }
    await experimentInput.click();
    await page.getByRole('option', { name: experiment, exact: true }).click();
    await page.getByText(/Qwen\/Qwen3-4B-GGUF/).first().waitFor();
  }
  console.log('Both evaluation dashboards loaded complete saved results.');
}

async function main() {
  await fs.mkdir(screenshotDir, { recursive: true });
  const browser = await chromium.launch({ channel: process.env.LABFIX_BROWSER_CHANNEL || 'msedge',
    headless: true, args: ['--disable-gpu'] });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1080 }, deviceScaleFactor: 1 });
    await page.goto(baseUrl);
    if (process.argv.includes('--evaluation-only')) {
      await checkEvaluation(page);
      return;
    }
    await page.getByText('Compare with baseline', { exact: true }).click();
    await submit(page, supported);
    await expectText(page, 'Baseline · without retrieved documentation');
    if (experiment) {
      await expectText(page, 'Citation syntax and IDs verified against retrieved sources. Claim support requires review.');
      await page.getByText(/Qwen\/Qwen3-4B-GGUF/).first().waitFor();
    }
    const retrieved = page.getByText('Retrieved evidence (5 chunks)', { exact: true }).first();
    await retrieved.click();
    const source = page.getByRole('link', { name: sourceTitle, exact: true }).first();
    await source.waitFor();
    if (!(await source.getAttribute('href')).includes(sourcePath)) {
      throw new Error('The evidence link did not resolve to the expected pinned source.');
    }
    await screenshot(page, 'assistant', 'Troubleshoot a development issue');
    console.log('Real RAG and baseline response, evidence and pinned source link verified.');

    await navigate(page, 'Knowledge Library', 'Knowledge Library');
    await expectText(page, '903');
    const search = page.getByRole('textbox', { name: 'Search titles, IDs, or document text' });
    await search.fill('unless-stopped');
    await search.press('Enter');
    await page.getByRole('heading', { name: 'Start containers automatically', exact: true }).waitFor();
    await expectText(page, '1 matching document');
    await search.fill('');
    await search.press('Enter');
    await expectText(page, '24 matching documents');
    await screenshot(page, 'knowledge-library', 'Knowledge Library');
    console.log('Verified corpus totals, real index statistics and document search.');

    await checkEvaluation(page);

    await navigate(page, 'Assistant', 'Troubleshoot a development issue');
    await expectText(page, supported);
    await expectText(page, 'Baseline · without retrieved documentation');
    if (await page.getByRole('switch', { name: 'Compare with baseline' }).count()) {
      const toggle = page.getByRole('switch', { name: 'Compare with baseline' });
      if ((await toggle.getAttribute('aria-checked')) === 'true') await toggle.click();
    }
    await submit(page, unsupported);
    await expectText(page, unsupported);
    const turns = page.locator('[data-testid="stChatMessage"]');
    await turns.last().getByText('RAG · with sources', { exact: true }).waitFor({ timeout: 300_000 });
    const status = experiment === 'task012-final'
      ? 'The deterministic grounding check withheld the generated text.'
      : 'The model reported insufficient evidence.';
    const insufficiency = await turns.last().getByText(status, { exact: true }).count();
    if (!insufficiency) throw new Error('The real unsupported case did not show the insufficient-evidence state.');
    if (experiment === 'task012-final') {
      await turns.last().getByText(status, { exact: true }).scrollIntoViewIfNeeded();
      await page.screenshot({ path: path.join(screenshotDir, 'grounding.png'), animations: 'disabled' });
    }
    await submit(page, ' token'.repeat(290).trim());
    await expectText(page, 'Question exceeds the embedding limit of 256 tokens. Shorten it and try again.');
    await expectText(page, supported);
    console.log('Chat history survived navigation. Unsupported evidence and oversized question states verified.');
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
