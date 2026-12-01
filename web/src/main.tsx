import { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BookOpen, ChartNoAxesColumnIncreasing, ChevronDown, Ellipsis, Flame, MessageSquare, PanelLeft, Plus, Search, Settings2, X } from 'lucide-react'
import { Answer, Composer, Sources, UserMessage, Welcome, Working } from './ChatView'
import { json, request, streamTurn } from './api'
import type { Conversation, Evidence, Message, Mode, Readiness, Screen, Stage } from './api'
import './styles.css'

const Library = lazy(() => import('./DataViews').then(module => ({default: module.Library})))
const Evaluation = lazy(() => import('./DataViews').then(module => ({default: module.Evaluation})))

const navigation = [
  {screen: 'library', label: 'Knowledge Library', icon: BookOpen},
  {screen: 'evaluation', label: 'Evaluation', icon: ChartNoAxesColumnIncreasing},
  {screen: 'settings', label: 'Settings', icon: Settings2},
] as const

function App() {
  const [screen, setScreen] = useState<Screen>('chat')
  const [sidebar, setSidebar] = useState(() => window.matchMedia('(min-width: 920px)').matches)
  const [history, setHistory] = useState<Conversation[]>([])
  const [search, setSearch] = useState('')
  const [active, setActive] = useState<string>()
  const [messages, setMessages] = useState<Message[]>([])
  const [runtime, setRuntime] = useState<Readiness>()
  const [mode, setMode] = useState<Mode>('rag')
  const [stage, setStage] = useState<Stage>()
  const [notice, setNotice] = useState('')
  const [pending, setPending] = useState('')
  const [opening, setOpening] = useState(false)
  const [menu, setMenu] = useState<string>()
  const [edit, setEdit] = useState<{kind: 'rename' | 'delete'; chat: Conversation}>()
  const [title, setTitle] = useState('')
  const [evidence, setEvidence] = useState<{sources: Evidence[]; answer: string; selected?: string}>()
  const scroll = useRef<HTMLDivElement>(null)
  const shouldFollow = useRef(true)
  const activeRef = useRef<string | undefined>(undefined)
  const busy = useRef(false)
  const stopRequested = useRef(false)
  const dialog = useRef<HTMLDialogElement>(null)

  const refresh = useCallback((signal?: AbortSignal) => request<Conversation[]>(
    '/api/conversations?search=' + encodeURIComponent(search.trim()), {signal},
  ).then(setHistory).catch(error => {if (!signal?.aborted) setNotice(error.message)}), [search])

  useEffect(() => {
    const abort = new AbortController()
    const delay = window.setTimeout(() => {void refresh(abort.signal)}, search ? 160 : 0)
    return () => {abort.abort(); window.clearTimeout(delay)}
  }, [refresh, search])

  useEffect(() => {
    let cancelled = false
    let timer: number
    async function poll() {
      try {
        const data = await request<Readiness>('/api/readiness')
        if (cancelled) return
        setRuntime(data)
        timer = window.setTimeout(poll, data.status === 'starting' ? 650 : 6000)
      } catch {
        if (cancelled) return
        setRuntime({status: 'error', stage: 'disconnected', timings: {}, message: 'The localhost API is unreachable.'})
        timer = window.setTimeout(poll, 2500)
      }
    }
    void poll()
    return () => {cancelled = true; window.clearTimeout(timer)}
  }, [])

  useEffect(() => {
    const saved = localStorage.getItem('labfix.active-chat')
    if (saved) void open(saved)
  }, [])

  useEffect(() => {
    if (shouldFollow.current && scroll.current) scroll.current.scrollTop = scroll.current.scrollHeight
  }, [messages, pending, stage, notice, screen])

  useEffect(() => {
    const modal = dialog.current
    if (edit) modal?.showModal()
    return () => modal?.close()
  }, [edit])

  function choose(id?: string) {
    activeRef.current = id
    setActive(id)
    if (id) localStorage.setItem('labfix.active-chat', id)
    else localStorage.removeItem('labfix.active-chat')
  }

  function closeOnSmall() {
    if (window.matchMedia('(max-width: 919px)').matches) setSidebar(false)
  }

  async function open(id: string) {
    if (busy.current || id === activeRef.current && screen === 'chat') return
    setNotice('')
    setOpening(true)
    choose(id)
    setMessages([])
    setScreen('chat')
    setEvidence(undefined)
    closeOnSmall()
    shouldFollow.current = true
    try {
      const data = await request<{messages: Message[]}>('/api/conversations/' + id)
      if (activeRef.current === id && !busy.current) setMessages(data.messages)
    } catch (error) {
      if (activeRef.current === id) {choose(); setNotice((error as Error).message)}
    } finally {if (activeRef.current === id || !activeRef.current) setOpening(false)}
  }

  function newChat() {
    if (busy.current) return
    choose()
    setMessages([])
    setOpening(false)
    setNotice('')
    setEvidence(undefined)
    setScreen('chat')
    closeOnSmall()
    shouldFollow.current = true
  }

  async function stop() {
    stopRequested.current = true
    if (!activeRef.current) return
    try {await request('/api/conversations/' + activeRef.current + '/stop', json('POST'))}
    catch (error) {setNotice((error as Error).message)}
  }

  async function send(value: string, regenerate = false, turnMode = mode) {
    if (busy.current || opening || runtime?.status === 'error') return
    busy.current = true
    stopRequested.current = false
    shouldFollow.current = true
    setNotice('')
    setPending(regenerate ? '' : value)
    setStage('sending')
    try {
      const id = activeRef.current || (await request<Conversation>('/api/conversations', json('POST'))).id
      choose(id)
      if (stopRequested.current) {setNotice('Reply stopped.'); return}
      let userNumber = 0
      await streamTurn(id, {text: value, mode: turnMode, regenerate}, ([event, data]) => {
        if (event === 'status') setStage(data.stage)
        if (event === 'accepted') {
          userNumber = data.user.number
          setPending('')
          if (!data.regenerate) setMessages(previous => [...previous, data.user])
          if (stopRequested.current) void stop()
        }
        if (event === 'final') setMessages(previous => [...previous.filter(message => message.number <= userNumber), data.message])
        if (event === 'error' || event === 'cancelled') setNotice(data.message)
      })
    } catch (error) {setNotice((error as Error).message)}
    finally {
      busy.current = false
      setStage(undefined)
      setPending('')
      void refresh()
    }
  }

  async function updateConversation(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!edit) return
    try {
      const url = '/api/conversations/' + edit.chat.id
      if (edit.kind === 'rename') await request(url, json('PATCH', {title}))
      else {
        await request(url, json('DELETE'))
        if (activeRef.current === edit.chat.id) newChat()
      }
      setEdit(undefined)
      void refresh()
    } catch (error) {
      setEdit(undefined)
      setNotice((error as Error).message)
    }
  }

  const showWelcome = !opening && !messages.length && !pending && !stage
  const currentTitle = history.find(chat => chat.id === active)?.title
  return <div className={'app ' + (sidebar ? 'sidebar-open' : '')}>
    {sidebar && <button type="button" className="sidebar-scrim" aria-label="Close sidebar" onClick={() => setSidebar(false)} />}
    <aside id="conversation-sidebar" className="sidebar" aria-label="Conversation sidebar" inert={!sidebar}
      onKeyDown={event => {if (event.key === 'Escape' && window.matchMedia('(max-width: 919px)').matches) setSidebar(false)}}>
      <div className="brand-row">
        <button className="brand" onClick={newChat} disabled={Boolean(stage)}><span className="brand-mark"><Flame size={20} /></span>
          <span>LabFix<span className="brand-ai"> AI</span></span></button>
        <button className="icon-button sidebar-toggle" aria-label="Collapse sidebar" title="Collapse sidebar" onClick={() => setSidebar(false)}><PanelLeft size={18} /></button>
      </div>
      <button className="new-chat" onClick={newChat} disabled={Boolean(stage)}><Plus size={19} /> New chat</button>
      <div className="sidebar-history">
        <label className="sidebar-search"><Search size={16} /><input aria-label="Search conversations" placeholder="Search conversations" value={search} maxLength={100} onChange={event => setSearch(event.target.value)} /></label>
        <h2>{search ? 'Search results' : 'Recent'}</h2>
        <div className="history-list">
          {history.map(chat => <div className={'history-row ' + (chat.id === active && screen === 'chat' ? 'selected' : '')} key={chat.id}>
            <button className="history-title" title={chat.title} onClick={() => void open(chat.id)} disabled={Boolean(stage)}><MessageSquare size={16} /><span>{chat.title}</span></button>
            <button className="icon-button history-menu" aria-label={'Actions for ' + chat.title} aria-expanded={menu === chat.id}
              onClick={() => setMenu(menu === chat.id ? undefined : chat.id)} disabled={Boolean(stage)}><Ellipsis size={17} /></button>
            {menu === chat.id && <div className="history-popover">
              <button onClick={() => {setMenu(undefined); setTitle(chat.title); setEdit({kind: 'rename', chat})}}>Rename</button>
              <button onClick={() => {setMenu(undefined); setEdit({kind: 'delete', chat})}}>Delete</button>
            </div>}
          </div>)}
          {!history.length && <p className="empty-history">{search ? 'No matching chats' : 'Your chats will appear here'}</p>}
        </div>
      </div>
      <nav className="sidebar-nav" aria-label="LabFix tools">
        {navigation.map(({screen: next, label, icon: Icon}) => <button key={next} aria-current={screen === next ? 'page' : undefined}
          onClick={() => {setScreen(next); closeOnSmall()}}><Icon size={18} />{label}</button>)}
      </nav>
      <div className="sidebar-footer"><span /> Local workspace</div>
    </aside>
    <main className={'main ' + (screen === 'chat' && showWelcome ? 'welcome-main' : '')}>
      <header className="topbar">
        <div className="flex min-w-0 items-center gap-3">
          {!sidebar && <button className="icon-button" aria-label="Open sidebar" aria-controls="conversation-sidebar" aria-expanded={false}
            title="Open sidebar" onClick={() => setSidebar(true)}><PanelLeft size={20} /></button>}
          <button className="top-home" aria-label="Back to chat" onClick={() => setScreen('chat')}>{sidebar ? 'Chat' : 'LabFix AI'}</button>
          {screen === 'chat' && active && currentTitle && <span className="top-title">{currentTitle}</span>}
        </div>
        <button className={'readiness ' + (runtime?.status ?? 'starting')} data-testid="readiness" data-ready={runtime?.status ?? 'starting'}
          title={runtime?.message} onClick={() => setScreen('settings')}>
          <span className="status-dot" />{runtime?.status === 'ready' ? 'Model ready' : runtime?.status === 'error' ? 'Runtime unavailable' : 'Starting model'}<ChevronDown size={13} />
        </button>
      </header>
      <div className="main-scroll" ref={scroll} onScroll={event => {
        const el = event.currentTarget
        shouldFollow.current = el.scrollHeight - el.scrollTop - el.clientHeight < 92
      }}>
        {screen === 'chat' && (showWelcome ? <Welcome onExample={value => void send(value)} disabled={runtime?.status === 'error'} />
          : <section className="message-list" aria-label="Conversation">
            {opening && <p className="working" role="status">Opening conversation…</p>}
            {messages.map((message, i) => message.role === 'user' ? <UserMessage key={message.id} content={message.content} />
              : <Answer key={message.id} message={message} onSource={(sources, answer, selected) => setEvidence({sources, answer, selected})}
                regenerate={!stage && i === messages.length - 1 ? () => void send('', true, message.metadata.mode) : undefined} />)}
            {pending && <UserMessage content={pending} />}
            {stage && <Working stage={stage} />}
          </section>)}
        <Suspense fallback={<div className="data-page" role="status">Loading…</div>}>
          {screen === 'library' && <Library />}
          {screen === 'evaluation' && <Evaluation />}
        </Suspense>
        {screen === 'settings' && <section className="data-page">
          <h1>Settings</h1><p className="page-intro">Manage the local runtime and your next conversation turn.</p>
          <div className="data-card">
            <h2>Answer mode</h2><p>By default, technical answers use the indexed documentation. Turn retrieval off to compare replies with the same local model and conversation context.</p>
            <label className="select-label">Next turn<select value={mode} onChange={event => setMode(event.target.value as Mode)}>
              <option value="rag">Use retrieved documentation</option><option value="baseline">Without retrieved documentation</option>
            </select></label>
          </div>
          <div className="data-card"><h2>Local runtime</h2><p>{runtime?.message || (runtime?.status === 'ready' ? 'Ready to answer.' : 'Initializing ' + (runtime?.stage ?? 'the backend') + '…')}</p>
            {runtime?.runtime && <dl className="facts">
              <div><dt>Model</dt><dd>{runtime.runtime.model}</dd></div><div><dt>llama.cpp</dt><dd>{runtime.runtime.release}</dd></div>
              <div><dt>Device</dt><dd>{runtime.runtime.device} · {runtime.runtime.gpu_layers} GPU layers</dd></div>
              <div><dt>Context</dt><dd>{runtime.runtime.context} tokens</dd></div>
            </dl>}
            <details><summary>Initialization timings</summary><dl className="facts">
              {Object.entries(runtime?.timings ?? {}).map(([key, value]) => <div key={key}><dt>{key.replaceAll('_', ' ')}</dt><dd>{value.toFixed(3)} s</dd></div>)}
            </dl></details>
          </div>
        </section>}
      </div>
      {notice && <div className="notice" role="status">{notice}<button className="icon-button" aria-label="Dismiss notice" onClick={() => setNotice('')}><X size={16} /></button></div>}
      {screen === 'chat' && <Composer onSend={value => void send(value)} onStop={() => void stop()} stage={stage} disabled={opening || runtime?.status === 'error'} mode={mode} />}
    </main>
    {evidence && <Sources {...evidence} onClose={() => setEvidence(undefined)} />}
    <dialog className="action-dialog" ref={dialog} onCancel={() => setEdit(undefined)} aria-labelledby="action-heading">
      {edit && <form onSubmit={event => void updateConversation(event)}>
        <h2 id="action-heading">{edit.kind === 'rename' ? 'Rename conversation' : 'Delete conversation?'}</h2>
        {edit.kind === 'rename' ? <input autoFocus aria-label="Conversation name" required maxLength={100} value={title} onChange={event => setTitle(event.target.value)} />
          : <p>“{edit.chat.title}” and its messages will be deleted from this device.</p>}
        <div className="flex justify-end gap-3"><button type="button" onClick={() => setEdit(undefined)}>Cancel</button>
          <button className="primary-action" type="submit">{edit.kind === 'rename' ? 'Save name' : 'Delete chat'}</button></div>
      </form>}
    </dialog>
  </div>
}

createRoot(document.getElementById('root')!).render(<App />)
