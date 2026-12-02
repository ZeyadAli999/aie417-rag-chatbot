/* Exercise the real offline web application in Edge with outbound requests blocked. */
const assert = require('node:assert/strict')
const { mkdirSync, readFileSync, writeFileSync } = require('node:fs')
const { join } = require('node:path')
const { chromium } = require(process.env.LABFIX_PLAYWRIGHT || 'playwright')

const origin = 'http://127.0.0.1:' + (process.env.LABFIX_BROWSER_PORT || '8502')
const screenshotDir = process.env.LABFIX_BROWSER_SCREENSHOTS || '.cache/task018-browser-screenshots'
const reportPath = process.env.LABFIX_BROWSER_REPORT || '.cache/task018-browser-report.json'
const persistedPath = process.env.LABFIX_BROWSER_PERSISTENCE || '.cache/task018-browser-chat.json'
const restart = process.argv.includes('--restart')
const interactions = process.argv.includes('--interactions')
const report = restart || interactions ? JSON.parse(readFileSync(reportPath)) : { checks: [], cases: [], errors: [], blockedURLs: [] }
const fixture = path => JSON.parse(readFileSync('evaluation/conversation/' + path + '.json'))

async function request(path) {
  const response = await fetch(origin + path)
  assert(response.ok, path + ' returned ' + response.status)
  return response.json()
}

async function open(page) {
  for (let i = 0; i < 240; i++) {
    try {
      const ready = await request('/api/readiness')
      await page.goto(origin)
      return ready.status
    } catch (error) {
      if (i === 239) throw error
      await new Promise(resolve => setTimeout(resolve, 200))
    }
  }
}

async function ask(page, text) {
  const previous = await page.getByTestId('assistant-message').count()
  const input = page.getByRole('textbox', { name: 'Message LabFix' })
  await input.fill(text)
  await input.evaluate((element, previous) => {
    window.turnTiming = null
    element.addEventListener('keydown', event => {
      if (event.key !== 'Enter') return
      const start = performance.now()
      let progress = null
      const observer = new MutationObserver(() => {
        if (progress === null && document.querySelector('[data-testid="working-status"]')) progress = performance.now() - start
        const answer = document.querySelectorAll('[data-testid="assistant-message"] .answer-content')[previous]
        if (answer?.textContent) {
          window.turnTiming = { progress_ms: progress, first_verified_text_ms: performance.now() - start }
          observer.disconnect()
        }
      })
      observer.observe(document.body, { subtree: true, childList: true, characterData: true })
    }, { once: true })
  }, previous)
  await input.press('Enter')
  await page.waitForFunction(() => window.turnTiming, null, { timeout: 90000 })
  const id = await page.evaluate(() => localStorage.getItem('labfix.active-chat'))
  const data = await request('/api/conversations/' + id)
  const message = data.messages.at(-1)
  assert.equal(message.role, 'assistant')
  return {
    text, ...await page.evaluate(() => window.turnTiming), answer: message.content,
    route: message.metadata.route, timings: message.metadata.timings,
    citation_ids: message.metadata.citations?.cited ?? [], source_count: message.metadata.sources.length,
  }
}

async function replay(page, scenario) {
  const result = { id: scenario.id, turns: [] }
  report.cases.push(result)
  for (const turn of scenario.turns) {
    result.turns.push(await ask(page, turn.text))
    console.log(scenario.id, result.turns.length)
  }
  return result
}

async function browserPage(browser, width, height) {
  const context = await browser.newContext({ viewport: { width, height }, serviceWorkers: 'block', reducedMotion: 'reduce' })
  await context.route('**/*', route => {
    if (new URL(route.request().url()).origin === origin) return route.continue()
    report.blockedURLs.push(new URL(route.request().url()).origin)
    return route.abort('internetdisconnected')
  })
  const page = await context.newPage()
  page.on('pageerror', error => report.errors.push(error.message))
  return page
}

async function regular(browser) {
  const desktop = await browserPage(browser, 1440, 900)
  report.initialReadiness = await open(desktop)
  await desktop.getByRole('heading', { name: 'What are we debugging today?' }).waitFor()
  await desktop.screenshot({ path: join(screenshotDir, 'welcome-desktop.png') })
  const historical = fixture('task018-owner-replays').find(test => test.id === 'task014-owner-pdf')
  const oldRun = await replay(desktop, historical)
  const sources = desktop.getByRole('button', { name: 'Sources', exact: true })
  assert(oldRun.turns.some(turn => turn.citation_ids.length && turn.source_count))
  await sources.last().click()
  const drawer = desktop.getByRole('dialog', { name: 'Retrieved evidence' })
  assert((await drawer.locator('blockquote').first().innerText()).length >= 60)
  await desktop.screenshot({ path: join(screenshotDir, 'sources-desktop.png') })
  await desktop.keyboard.press('Escape')
  await drawer.waitFor({ state: 'hidden' })
  report.checks.push('Real cited answers, local source excerpts and Escape dismissal')
  report.readiness = await request('/api/readiness')
  await desktop.getByRole('button', { name: 'New chat', exact: true }).click()
  const fresh = fixture('task018-fresh').find(test => test.id === 'docker-crash')
  await replay(desktop, fresh)
  await desktop.getByRole('button', { name: 'New chat', exact: true }).click()
  const git = fixture('task018-owner-replays').find(test => test.id === 'task018-latest-owner-pdf')
  const gitRun = await replay(desktop, { id: 'owner-git-browser-excerpt', turns: git.turns.slice(3, 7) })
  const last = desktop.getByTestId('assistant-message').last()
  const code = last.locator('pre code')
  const commandAnswer = gitRun.turns.at(-1).answer
  assert.match(commandAnswer, /git restore --staged/)
  assert((await code.count()) > 0)
  await desktop.screenshot({ path: join(screenshotDir, 'conversation-desktop.png') })
  const before = await desktop.getByTestId('assistant-message').count()
  await last.getByRole('button', { name: 'Regenerate response' }).click()
  await desktop.getByTestId('working-status').waitFor()
  await desktop.getByTestId('working-status').waitFor({ state: 'hidden', timeout: 90000 })
  assert.equal(await desktop.getByTestId('assistant-message').count(), before)
  const chatId = await desktop.evaluate(() => localStorage.getItem('labfix.active-chat'))
  await desktop.reload()
  await desktop.getByTestId('assistant-message').nth(before - 1).waitFor()
  assert.match(await desktop.getByTestId('assistant-message').last().innerText(), /git restore --staged/)
  writeFileSync(persistedPath, JSON.stringify({ id: chatId, messages: before * 2 }))
  report.checks.push('Command block rendering, regeneration without duplicate turns and reload persistence')

  const mobile = await browserPage(browser, 390, 844)
  await open(mobile)
  await mobile.getByRole('button', { name: 'Open sidebar' }).click()
  await mobile.getByRole('button', { name: git.turns[3].text, exact: true }).click()
  await mobile.getByTestId('assistant-message').last().waitFor()
  assert.equal(await mobile.evaluate(() => document.documentElement.scrollWidth), 390)
  await mobile.screenshot({ path: join(screenshotDir, 'conversation-mobile.png') })
  report.checks.push('Saved conversation opens from history at 390 × 844 with no page overflow')

  await verifyInteractions(desktop)
}

async function verifyInteractions(desktop) {
  await desktop.getByRole('button', { name: 'Evaluation', exact: true }).click()
  await desktop.getByText('Retrieval and answer coverage').waitFor()
  assert.equal(await desktop.getByLabel('Experiment').inputValue(), 'task018-offline')
  await desktop.getByText('TASK-018 fresh replay', { exact: true }).waitFor()
  await desktop.screenshot({ path: join(screenshotDir, 'evaluation-desktop.png'), fullPage: true })
  await desktop.getByLabel('Experiment').selectOption('task007')
  await desktop.getByText('Retrieval and answer coverage').waitFor()
  await desktop.getByRole('button', { name: 'Knowledge Library', exact: true }).click()
  await desktop.getByText('903', { exact: true }).waitFor()
  await desktop.getByRole('button', { name: 'Read document' }).first().click()
  await desktop.getByRole('dialog').waitFor({ state: 'visible' })
  await desktop.getByRole('button', { name: 'Close', exact: true }).click()
  report.checks.push('Offline Evaluation loads release and initial benchmarks; library loads the 903-chunk index and document text')

  await desktop.getByRole('button', { name: 'New chat', exact: true }).click()
  const input = desktop.getByRole('textbox', { name: 'Message LabFix' })
  await input.fill('Explain how Docker restart policies work.')
  await input.press('Shift+Enter')
  assert((await input.inputValue()).endsWith('\n'))
  await input.press('Enter')
  await desktop.getByRole('button', { name: 'Stop response' }).click()
  await desktop.getByText('Reply stopped.', { exact: true }).waitFor()
  assert.equal(await desktop.getByTestId('assistant-message').count(), 0)
  report.checks.push('Shift+Enter inserts a newline; Enter submits; cancellation displays no assistant answer')
  const blocked = await desktop.evaluate(() => fetch('https://labfix-offline-probe.invalid/').then(() => false, () => true))
  assert(blocked && report.blockedURLs.includes('https://labfix-offline-probe.invalid'))
  delete report.failure
}

async function verifyRestart(browser) {
  const saved = JSON.parse(readFileSync(persistedPath))
  const page = await browserPage(browser, 1440, 900)
  report.restartInitialReadiness = await open(page)
  report.restartFirstTechnical = await ask(page, 'How can I list my local branches?')
  assert.match(report.restartFirstTechnical.answer, /git branch/)
  await page.getByRole('button', { name: 'I accidentally staged a file. How do I undo that?', exact: true }).click()
  await page.getByTestId('assistant-message').last().waitFor()
  const persisted = await request('/api/conversations/' + saved.id)
  assert.equal(persisted.messages.length, saved.messages)
  assert.match(persisted.messages.at(-1).content, /git restore --staged/)
  assert(persisted.messages.at(-1).metadata.sources.length > 0)
  report.checks.push('New browser and restarted backend restored the persisted chat, command and local evidence')
  report.restartReadiness = await request('/api/readiness')
  await page.getByRole('button', { name: 'Evaluation', exact: true }).click()
  await page.getByText('TASK-018 historical replay', { exact: true }).waitFor()
  await page.screenshot({ path: join(screenshotDir, 'evaluation-desktop.png') })
  await page.getByRole('heading', { name: 'Multi-turn conversations' }).locator('..').screenshot({
    path: join(screenshotDir, 'conversation-evaluation.png'),
  })
  report.checks.push('The restarted dashboard displays the completed historical and fresh replay summaries')
}

async function main() {
  mkdirSync(screenshotDir, { recursive: true })
  const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--disable-gpu'] })
  try {
    if (restart) await verifyRestart(browser)
    else if (interactions) {
      const desktop = await browserPage(browser, 1440, 900)
      await open(desktop)
      await verifyInteractions(desktop)
    } else await regular(browser)
    assert.deepEqual(report.errors, [])
  } catch (error) {
    report.failure = error.message
    throw error
  } finally {
    writeFileSync(reportPath, JSON.stringify(report, null, 2) + '\n')
    await browser.close()
  }
}

main().catch(error => { console.error(error); process.exitCode = 1 })
