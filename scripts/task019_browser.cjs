/* Verify read-only command delivery and local sources in real Edge. */
const assert = require('node:assert/strict')
const { mkdirSync, writeFileSync } = require('node:fs')
const { dirname } = require('node:path')
const { chromium } = require(process.env.LABFIX_PLAYWRIGHT || 'playwright')
const origin = 'http://127.0.0.1:8502'

async function main() {
  const output = process.argv[2] || '.cache/task019-browser.json'
  const browser = await chromium.launch({channel: 'msedge', headless: true, args: ['--disable-gpu']})
  const report = {turns: [], blockedOrigins: []}
  try {
    const context = await browser.newContext({viewport: {width: 1440, height: 900}, serviceWorkers: 'block'})
    await context.route('**/*', route => {
      const requested = new URL(route.request().url()).origin
      if (requested === origin) return route.continue()
      report.blockedOrigins.push(requested)
      return route.abort('internetdisconnected')
    })
    const page = await context.newPage()
    await page.goto(origin)
    const state = await fetch(origin + '/api/readiness')
    assert.equal(state.status, 200)
    report.readiness = await state.json()
    const input = page.getByRole('textbox', {name: 'Message LabFix'})
    for (const text of ['How do I see staged and unstaged changes?',
                        'And how can I inspect just the staged patch first?',
                        'Just the command please.']) {
      const start = performance.now()
      await input.fill(text)
      await input.press('Enter')
      const message = page.getByTestId('assistant-message').nth(report.turns.length)
      const content = await message.locator('.answer-content').innerText({timeout: 90_000})
      report.turns.push({text, content, secondsToVisibleAnswer: (performance.now() - start) / 1000})
      assert(!/git\s+(?:add|restore|reset)\b/.test(content))
    }
    assert.match(report.turns[0].content, /git status/)
    const final = page.getByTestId('assistant-message').last()
    assert.equal((await final.locator('pre code').innerText()).trim(), 'git diff --cached')
    await final.getByRole('button', {name: 'Sources', exact: true}).click()
    const source = page.getByRole('dialog', {name: 'Retrieved evidence'})
    await source.locator('[data-source="git-status"]').first().waitFor()
    assert.match(await source.locator('[data-source="git-status"]').first().innerText(), /git diff --cached/)
    report.inspectedLocalSource = 'git-status'
    await page.keyboard.press('Escape')
    await source.waitFor({state: 'hidden'})
    await page.getByRole('button', {name: 'Evaluation', exact: true}).click()
    await page.getByText('Retrieval and answer coverage').waitFor()
    assert.equal(await page.getByLabel('Experiment').inputValue(), 'task019-safety')
    report.evaluationExperiment = 'task019-safety'
    const blocked = await page.evaluate(() => fetch('https://labfix-offline-probe.invalid/').then(() => false, () => true))
    assert(blocked && report.blockedOrigins.includes('https://labfix-offline-probe.invalid'))
  } catch (error) {
    report.failure = error.message
    throw error
  } finally {
    mkdirSync(dirname(output), {recursive: true})
    writeFileSync(output, JSON.stringify(report, null, 2) + '\n')
    await browser.close()
  }
}

main().catch(error => { console.error(error); process.exitCode = 1 })
