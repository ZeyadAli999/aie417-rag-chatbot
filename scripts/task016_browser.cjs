/* Real Edge replay of the contextual failure and PyTorch follow-ups. */
const assert = require('node:assert/strict')
const { writeFileSync } = require('node:fs')
const { chromium } = require(process.env.LABFIX_PLAYWRIGHT || 'playwright')

const origin = 'http://127.0.0.1:8502'
const scenarios = [
  [
    "I accidentally staged a file that I don't want to commit. How do I undo that without losing my changes?",
    'U SURE',
    'Will that delete my file?',
    'Nah, I wanna keep the file but remove it from staging.',
    'Just tell me what to type.',
    'What if I only want to give it 512 MB?',
  ],
  [
    "Why can my GPU run out of memory even when PyTorch isn't using all of it?",
    'Would clearing the cache solve everything?',
    "What should I try first if that doesn't help?",
  ],
]

async function ask(page, text) {
  const previous = await page.getByTestId('assistant-message').count()
  const input = page.getByRole('textbox', { name: 'Message LabFix' })
  await input.fill(text)
  await input.evaluate((element, previous) => {
    window.timing16 = null
    element.addEventListener('keydown', event => {
      if (event.key !== 'Enter') return
      const start = performance.now()
      let progress = null
      const observer = new MutationObserver(() => {
        if (progress === null && document.querySelector('[data-testid="working-status"]')) progress = performance.now() - start
        const answer = document.querySelectorAll('[data-testid="assistant-message"] .answer-content')[previous]
        if (answer && answer.textContent) {
          window.timing16 = { progress_ms: progress, first_text_ms: performance.now() - start }
          observer.disconnect()
        }
      })
      observer.observe(document.body, { subtree: true, childList: true, characterData: true })
    }, { once: true })
  }, previous)
  await input.press('Enter')
  await page.waitForFunction(() => window.timing16, { timeout: 90000 })
  const id = await page.evaluate(() => localStorage.getItem('labfix.active-chat'))
  const history = await fetch(origin + '/api/conversations/' + id).then(response => response.json())
  const message = history.messages.at(-1)
  assert.equal(message.role, 'assistant')
  return { text, ...await page.evaluate(() => window.timing16), answer: message.content,
    route: message.metadata.route, timings: message.metadata.timings,
    recovery: message.metadata.evaluation_recovery, validation_error: message.metadata.evaluation_decision_error,
    sources: message.metadata.sources.map(source => source.id), check: message.metadata.check }
}

async function main() {
  const output = process.argv[2] || '.cache/task016-browser.json'
  const browser = await chromium.launch({ channel: 'msedge', headless: true, args: ['--disable-gpu'] })
  const report = { cases: [], errors: [] }
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
    page.on('pageerror', error => report.errors.push(error.message))
    await page.goto(origin)
    await page.getByTestId('readiness').filter({ hasText: 'Model ready' }).waitFor({ timeout: 90000 })
    report.readiness = await fetch(origin + '/api/readiness').then(response => response.json())
    for (const scenario of scenarios) {
      const results = []
      for (const turn of scenario) results.push(await ask(page, turn))
      report.cases.push(results)
      await page.getByRole('button', { name: 'New chat', exact: true }).click()
    }
    assert.deepEqual(report.errors, [])
  } finally {
    writeFileSync(output, JSON.stringify(report, null, 2) + '\n')
    await browser.close()
  }
}

main().catch(error => { console.error(error); process.exitCode = 1 })
