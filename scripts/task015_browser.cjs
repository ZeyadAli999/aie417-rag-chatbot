/* Measure genuine local browser turns without changing the application layout. */
const assert = require('node:assert/strict')
const { spawnSync } = require('node:child_process')
const { writeFileSync } = require('node:fs')
const { chromium } = require(process.env.LABFIX_PLAYWRIGHT || 'playwright')

const root = 'http://127.0.0.1:' + (process.env.LABFIX_BROWSER_PORT || '8502')
const result = { turns: [], memory: [], checks: [] }
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms))

function sampleMemory(label) {
  const gpu = spawnSync('nvidia-smi', ['--query-gpu=name,memory.total,memory.used','--format=csv,noheader,nounits'], {encoding:'utf8',windowsHide:true})
  const rss = spawnSync('powershell.exe', ['-NoProfile','-Command','Get-Process python,llama-server -ErrorAction SilentlyContinue | Where-Object {$_.WorkingSet64 -gt 150MB} | Select-Object Id,ProcessName,@{Name="working_set_mib";Expression={[Math]::Round($_.WorkingSet64/1MB,2)}} | ConvertTo-Json -Compress'], {encoding:'utf8',windowsHide:true})
  result.memory.push({label, device:gpu.stdout?.trim(), processes:rss.stdout?.trim() ? JSON.parse(rss.stdout) : []})
}

async function ask(page, text) {
  const messages = page.getByTestId('assistant-message')
  const count = await messages.count()
  const input = page.getByRole('textbox',{name:'Message LabFix'})
  await input.fill(text)
  await input.evaluate((element, count) => {
    window.measuredAnswer = null
    element.addEventListener('keydown', event => {
      if (event.key !== 'Enter') return
      const started = performance.now()
      let statusMs = null
      const observer = new MutationObserver(() => {
        const elapsed = performance.now() - started
        if (statusMs === null && document.querySelector('[data-testid="working-status"]')) statusMs = elapsed
        const answer = document.querySelectorAll('[data-testid="assistant-message"] .answer-content')[count]
        if (answer?.textContent) {
          window.measuredAnswer = {statusMs, textMs:elapsed}
          observer.disconnect()
        }
      })
      observer.observe(document.body,{subtree:true,childList:true,characterData:true})
    }, {once:true})
  }, count)
  await input.press('Enter')
  await messages.nth(count).waitFor({timeout:120000})
  await page.waitForFunction(() => window.measuredAnswer)
  const id = await page.evaluate(() => localStorage.getItem('labfix.active-chat'))
  const conversation = await fetch(root + '/api/conversations/' + id).then(response => response.json())
  const reply = conversation.messages.at(-1)
  result.turns.push({text,...await page.evaluate(() => window.measuredAnswer),route:reply.metadata.route,
    timings:reply.metadata.timings,sourceCount:reply.metadata.sources.length,answer:reply.content})
  return reply
}

async function main() {
  sampleMemory('before browser launch')
  const browser = await chromium.launch({channel:'msedge',headless:true,args:['--disable-gpu']})
  try {
    const page = await browser.newPage({viewport:{width:1440,height:900}})
    const errors = []
    page.on('pageerror', error => errors.push(error.message))
    for (let retry=0; retry<300; retry++) {
      try {if ((await fetch(root+'/api/readiness')).ok) break} catch {}
      await sleep(200)
    }
    await page.goto(root)
    await page.getByRole('heading',{name:'What are we debugging today?'}).waitFor()
    result.initialReadiness = await page.getByTestId('readiness').getAttribute('data-ready')
    const social = await ask(page,'Long day here. Could really use a hand.')
    assert.equal(social.metadata.sources.length,0)
    assert.doesNotMatch(social.content,/\bSam\b/i)
    result.readiness = await fetch(root+'/api/readiness').then(response=>response.json())
    await ask(page,'I staged the wrong file in Git. How do I keep my edits but unstage it?')
    await ask(page,'Can you double check what that changes?')
    await ask(page,'How does Docker keep a container from using all the RAM?')
    await ask(page,'Does that apply even if I never set any flags?')
    await ask(page,'Can you check whether Docker is running here?')
    sampleMemory('after warm browser turns')
    await page.getByRole('button',{name:'New chat',exact:true}).click()
    const isolated = await ask(page,'Can you show that line again?')
    assert.equal(isolated.metadata.sources.length,0)
    const input = page.getByRole('textbox',{name:'Message LabFix'})
    await input.fill('Explain Git status.')
    await input.press('Enter')
    await page.getByTestId('working-status').waitFor()
    await page.getByRole('button',{name:'Stop response'}).click()
    await page.getByText('Reply stopped.',{exact:true}).waitFor()
    assert.equal(await page.getByTestId('assistant-message').count(),1)
    assert.deepEqual(errors,[])
    result.checks.push('Isolated new chat; real cancellation did not append a partial assistant answer; no browser errors')
  } finally {
    writeFileSync(process.argv[2] || '.cache/task015-browser.json',JSON.stringify(result,null,2)+'\n')
    await browser.close()
  }
}

main().catch(error=>{console.error(error);process.exitCode=1})
