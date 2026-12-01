/* Exercise a dedicated local LabFix server with Playwright and real inference. */
const assert = require('node:assert/strict')
const { mkdirSync, writeFileSync } = require('node:fs')
const { join } = require('node:path')
const { performance } = require('node:perf_hooks')
const { spawnSync } = require('node:child_process')
const { chromium } = require(process.env.LABFIX_PLAYWRIGHT || 'playwright')

const output = process.argv[2] || 'docs/screenshots/task014'
const resultsFile = process.argv[3] || '.cache/task014-browser.json'
const root = 'http://127.0.0.1:' + (process.env.LABFIX_BROWSER_PORT || '8502')
const results = {turns: [], motion: {}, checks: [], memory: []}
const sleep = delay => new Promise(resolve => setTimeout(resolve, delay))

async function settle(page, selector) {
  await page.waitForFunction(query => {
    const element = document.querySelector(query)
    return element && element.getAnimations().every(animation => animation.playState !== 'running')
  }, selector)
}

function memory(label) {
  const gpu = spawnSync('nvidia-smi', ['--query-gpu=name,memory.total,memory.used', '--format=csv,noheader,nounits'], {encoding:'utf8', windowsHide:true})
  const process = spawnSync('powershell.exe', ['-NoProfile', '-Command', 'Get-Process python,llama-server -ErrorAction SilentlyContinue | Where-Object {$_.WorkingSet64 -gt 150MB} | Select-Object ProcessName,@{Name="working_set_mib";Expression={[Math]::Round($_.WorkingSet64/1MB,2)}} | ConvertTo-Json -Compress'], {encoding:'utf8', windowsHide:true})
  results.memory.push({label, device:gpu.stdout?.trim(), processes:process.stdout?.trim() ? JSON.parse(process.stdout) : []})
}

async function observeTurn(page, newCount) {
  await page.evaluate(count => {
    const selector = '[data-testid="assistant-message"] .answer-content'
    const input = document.querySelector('textarea')
    window.labfixTurn = null
    input.addEventListener('keydown', event => {
      if (event.key !== 'Enter') return
      const start = performance.now()
      const reading = {progressMs:null, textMs:null}
      const watch = new MutationObserver(() => {
        const elapsed = performance.now() - start
        if (reading.progressMs === null && document.querySelector('[data-testid="working-status"]')) reading.progressMs = elapsed
        if (document.querySelectorAll(selector).length >= count && document.querySelectorAll(selector)[count-1]?.textContent) {
          reading.textMs = elapsed
          window.labfixTurn = reading
          watch.disconnect()
        }
      })
      watch.observe(document.body, {childList:true, subtree:true, characterData:true})
    }, {once:true})
  }, newCount)
}

async function ask(page, question, captureProgress = false) {
  const assistant = page.getByTestId('assistant-message')
  const count = await assistant.count() + 1
  const input = page.getByRole('textbox', {name:'Message LabFix'})
  await input.fill(question)
  await observeTurn(page, count)
  await input.press('Enter')
  if (captureProgress) {
    await page.getByTestId('working-status').filter({hasText:'Writing the response'}).waitFor()
    await page.screenshot({path:join(output,'generating-desktop.png')})
  }
  await assistant.nth(count - 1).waitFor({timeout:120000})
  const measurement = await page.evaluate(() => window.labfixTurn)
  assert(measurement?.textMs > 0)
  results.turns.push({question,...measurement})
}

async function motion(page, control, changed) {
  await control.evaluate((button, target) => {
    window.labfixMotion = null
    button.addEventListener('click', () => {
      const start = performance.now()
      let firstChange, prior
      const frames = []
      function sample(clock) {
        const element = document.querySelector(target.selector)
        if (prior !== undefined) frames.push(clock - prior)
        prior = clock
        if (firstChange === undefined && element?.matches(target.state)) firstChange = performance.now() - start
        if (performance.now() - start < 310) requestAnimationFrame(sample)
        else window.labfixMotion = {firstChange, frameCount:frames.length, maxFrameMs:Math.max(...frames), framesAbove25ms:frames.filter(frame=>frame>25).length}
      }
      requestAnimationFrame(sample)
    }, {once:true})
  }, changed)
  await control.click()
  await page.waitForFunction(() => window.labfixMotion)
  return page.evaluate(() => window.labfixMotion)
}

async function openApp(page) {
  for (let i = 0; i < 300; i++) {
    try {if ((await fetch(root+'/api/readiness')).ok) break} catch {}
    await sleep(200)
  }
  const time = performance.now()
  await page.goto(root)
  await page.getByRole('heading',{name:'What are we debugging today?'}).waitFor()
  return performance.now() - time
}

async function main() {
  mkdirSync(output, {recursive:true})
  memory('before opening the browser')
  const browser = await chromium.launch({channel:'msedge',headless:true,args:['--disable-gpu']})
  try {
    const desktop = await browser.newPage({viewport:{width:1440,height:900}})
    const errors = []
    desktop.on('pageerror', error => errors.push(error.message))
    results.welcomeMs = await openApp(desktop)
    const before = await fetch(root+'/api/readiness').then(response=>response.json())
    results.initialReadiness = before.status
    await desktop.waitForFunction(() => Number(getComputedStyle(document.querySelector('.welcome')).opacity) > .99)
    await desktop.screenshot({path:join(output,'welcome-desktop.png')})
    await ask(desktop,'How can I bootstrap pip if it is missing?',true)
    results.runtime = await fetch(root+'/api/readiness').then(response=>response.json())
    await ask(desktop,'Are u sure tho?')
    await ask(desktop,'Just show the command I should run.')
    await settle(desktop,'.assistant-message:last-of-type')
    await desktop.screenshot({path:join(output,'conversation-desktop.png')})
    const composer = desktop.getByRole('textbox',{name:'Message LabFix'})
    await composer.fill('How do I make a Python virtual environment?')
    await desktop.screenshot({path:join(output,'composer-desktop.png')})
    await composer.clear()
    const reply = desktop.getByTestId('assistant-message').last()
    const citation = reply.getByRole('button',{name:'Bootstrapping pip',exact:true})
    const sourceButton = await citation.count() ? citation.first() : reply.getByRole('button',{name:'Sources',exact:true})
    results.motion.evidence = await motion(desktop,sourceButton,{selector:'.source-dialog',state:'[open]'})
    const drawer = desktop.getByRole('dialog',{name:'Retrieved evidence'})
    await drawer.waitFor()
    await desktop.screenshot({path:join(output,'sources-desktop.png')})
    await desktop.keyboard.press('Escape')
    await drawer.waitFor({state:'hidden'})
    const current = desktop.locator('.history-row.selected')
    await current.getByRole('button',{name:/Actions for/}).click()
    await desktop.getByRole('button',{name:'Rename',exact:true}).click()
    await desktop.getByRole('textbox',{name:'Conversation name'}).fill('Python · pip recovery')
    await desktop.getByRole('button',{name:'Save name'}).click()
    await desktop.getByRole('button',{name:'Python · pip recovery',exact:true}).waitFor()
    await desktop.screenshot({path:join(output,'sidebar-desktop.png')})
    results.motion.desktopSidebarClose = await motion(desktop,desktop.getByRole('button',{name:'Collapse sidebar'}),{selector:'.app',state:':not(.sidebar-open)'})
    await desktop.getByRole('button',{name:'Open sidebar'}).click()

    await desktop.getByRole('button',{name:'New chat',exact:true}).click()
    for (const question of [
      'How do I make and activate a Python virtual environment?',
      'I’m on Windows by the way.',
      'How can I see my local Git branches?',
      'Didn’t work.',
    ]) await ask(desktop,question)
    assert.match(await desktop.getByTestId('assistant-message').last().innerText(),/error|unexpected/i)
    await desktop.setViewportSize({width:1440,height:650})
    const field = desktop.getByRole('textbox',{name:'Message LabFix'})
    await field.fill('How can I limit a Docker container’s memory?')
    await field.press('Enter')
    await desktop.getByTestId('working-status').waitFor()
    await desktop.locator('.main-scroll').evaluate(el => {el.scrollTop = 0})
    await desktop.getByRole('button',{name:'Jump to latest reply'}).waitFor()
    await desktop.getByRole('button',{name:'Stop response'}).click()
    await desktop.getByText('Reply stopped.',{exact:true}).waitFor()
    assert((await desktop.locator('.main-scroll').evaluate(el=>el.scrollTop)) < 5)
    await desktop.setViewportSize({width:1440,height:900})
    results.checks.push('Cancel while reading older messages preserved the scroll position')
    memory('after browser workload')

    const pages = [
      ['Settings','Settings','settings'],
      ['Knowledge Library','Knowledge Library','library'],
      ['Evaluation','Evaluation','evaluation'],
    ]
    for (const [nav,heading,file] of pages) {
      await desktop.getByRole('button',{name:nav,exact:true}).click()
      await desktop.getByRole('heading',{name:heading,exact:true}).waitFor()
      if (file === 'library') await desktop.getByText('903',{exact:true}).waitFor()
      if (file === 'evaluation') await desktop.getByText('Retrieval and answer coverage').waitFor()
      await desktop.screenshot({path:join(output,file+'-desktop.png')})
    }

    const phone = await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true})
    phone.on('pageerror',error=>errors.push(error.message))
    await openApp(phone)
    await phone.waitForFunction(() => Number(getComputedStyle(document.querySelector('.welcome')).opacity) > .99)
    await phone.screenshot({path:join(output,'welcome-mobile.png')})
    results.motion.mobileSidebar = await motion(phone,phone.getByRole('button',{name:'Open sidebar'}),{selector:'.app',state:'.sidebar-open'})
    const side = phone.getByRole('dialog',{name:'Conversation sidebar'})
    await side.waitFor()
    await phone.screenshot({path:join(output,'sidebar-mobile.png')})
    await side.getByRole('button',{name:'Python · pip recovery',exact:true}).click()
    await phone.getByTestId('assistant-message').last().waitFor()
    await settle(phone,'.sidebar')
    await settle(phone,'.sidebar-scrim')
    await settle(phone,'.assistant-message:last-of-type')
    await phone.screenshot({path:join(output,'conversation-mobile.png')})
    await phone.getByTestId('assistant-message').last().getByRole('button',{name:'Sources',exact:true}).click()
    await phone.getByRole('heading',{name:'Sources',exact:true}).waitFor()
    await sleep(230)
    await phone.screenshot({path:join(output,'sources-mobile.png')})
    await phone.getByRole('button',{name:'Close sources'}).click()
    await phone.getByRole('dialog',{name:'Retrieved evidence'}).waitFor({state:'hidden'})
    await phone.getByRole('textbox',{name:'Message LabFix'}).fill('How do I make a Python virtual environment?')
    await phone.screenshot({path:join(output,'composer-mobile.png')})
    await phone.getByRole('button',{name:'Send message',exact:true}).click()
    await phone.getByTestId('working-status').filter({hasText:'Writing the response'}).waitFor()
    await phone.screenshot({path:join(output,'generating-mobile.png')})
    await phone.getByRole('button',{name:'Stop response'}).click()
    await phone.getByText('Reply stopped.',{exact:true}).waitFor()
    for (const [nav,heading,file] of pages) {
      await phone.getByRole('button',{name:'Open sidebar'}).click()
      await side.getByRole('button',{name:nav,exact:true}).click()
      await phone.getByRole('heading',{name:heading,exact:true}).waitFor()
      await settle(phone,'.sidebar')
      await settle(phone,'.sidebar-scrim')
      if (file === 'library') await phone.getByText('903',{exact:true}).waitFor()
      if (file === 'evaluation') await phone.getByText('Retrieval and answer coverage').waitFor()
      await phone.screenshot({path:join(output,file+'-mobile.png')})
    }
    await phone.emulateMedia({reducedMotion:'reduce'})
    await phone.getByRole('button',{name:'Open sidebar'}).click()
    assert.equal(await phone.locator('.sidebar').evaluate(el=>getComputedStyle(el).transitionDuration),'0s')
    assert.equal(await phone.evaluate(()=>document.documentElement.scrollWidth),390)
    assert.equal(errors.length,0)
    results.checks.push('390 px viewport has no horizontal overflow, reduced motion is honored, and no page errors were raised')
  } finally {
    writeFileSync(resultsFile,JSON.stringify(results,null,2)+'\n')
    await browser.close()
  }
}

main().catch(error=>{console.error(error);process.exitCode=1})
