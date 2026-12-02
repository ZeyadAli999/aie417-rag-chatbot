import { Children, isValidElement, useEffect, useRef, useState } from 'react'
import type { FormEvent, KeyboardEvent, ReactNode } from 'react'
import { ArrowUp, BookOpen, Check, ChevronRight, Code2, Copy, ExternalLink, GitBranch, Package, RotateCcw, Square, X } from 'lucide-react'
import { motion, useReducedMotion } from 'motion/react'
import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import hljs from 'highlight.js/lib/core'
import python from 'highlight.js/lib/languages/python'
import bash from 'highlight.js/lib/languages/bash'
import powershell from 'highlight.js/lib/languages/powershell'
import jsonLang from 'highlight.js/lib/languages/json'
import javascript from 'highlight.js/lib/languages/javascript'
import type { Evidence, Message, Mode, Stage } from './api'

Object.entries({python,bash,sh:bash,powershell,ps1:powershell,json:jsonLang,javascript,js:javascript})
  .forEach(([name, syntax]) => hljs.registerLanguage(name, syntax))

const labels: Record<Stage, string> = {
  sending: 'Sending', prewarming: 'Warming up the local model', queued: 'Waiting for the local model',
  routing: 'Reading the conversation',
  retrieving: 'Finding relevant sources', generating: 'Writing the response', verifying: 'Checking commands and citations',
}
const examples = [
  {icon: Package, label: 'Bootstrap pip', detail: 'Python environments', prompt: 'How can I bootstrap pip if it is missing?'},
  {icon: GitBranch, label: 'Sort out a rejected push', detail: 'Git workflows', prompt: 'My push was rejected because the remote advanced. What should I investigate?'},
  {icon: Code2, label: 'Limit container memory', detail: 'Docker setup', prompt: 'How can I limit a Docker container’s memory?'},
]

export function Orb({small = false, busy = false}: {small?: boolean; busy?: boolean}) {
  return <span className={`orb-shell ${small ? 'orb-small' : ''} ${busy ? 'orb-working' : ''}`} aria-hidden="true">
    <span className="orb-halo" /><span className="orb-sphere" />
  </span>
}

export function Welcome({onExample, disabled}: {onExample: (value: string) => void; disabled: boolean}) {
  const reduced = useReducedMotion()
  return <motion.section className="welcome" initial={reduced ? false : {opacity: 0, y: 6}}
    animate={{opacity: 1, y: 0}} transition={{duration: .24, ease: [.22, .72, .2, 1]}}>
    <Orb />
    <div className="welcome-copy">
      <h1>What are we <span>debugging today?</span></h1>
      <p>Get unstuck with Python, Git, Docker, and PyTorch.</p>
    </div>
    <div className="suggestions">
      {examples.map(({icon: Icon, label, detail, prompt}) => <button className="suggestion" key={label}
        type="button" disabled={disabled} onClick={() => onExample(prompt)}>
        <Icon size={19} /><span><strong>{label}</strong><small>{detail}</small></span><ChevronRight size={15} className="suggestion-arrow" />
      </button>)}
    </div>
  </motion.section>
}

function CopyButton({text, label}: {text: string; label: string}) {
  const [state, setState] = useState<'idle' | 'copied' | 'failed'>('idle')
  const reset = useRef<number | undefined>(undefined)
  useEffect(() => () => window.clearTimeout(reset.current), [])
  async function copy() {
    try { await navigator.clipboard.writeText(text); setState('copied') } catch { setState('failed') }
    window.clearTimeout(reset.current)
    reset.current = window.setTimeout(() => setState('idle'), 1800)
  }
  return <button type="button" className="icon-button copy-button" data-copy-state={state}
    title={state === 'copied' ? 'Copied' : state === 'failed' ? 'Copy unavailable' : label}
    aria-label={label} onClick={copy}>{state === 'copied' ? <Check size={16} /> : <Copy size={16} />}
    <span className="sr-only" role="status">{state === 'copied' ? 'Copied to clipboard' : state === 'failed' ? 'Copy unavailable' : ''}</span>
  </button>
}

function CodeBlock({children}: {children?: ReactNode}) {
  const child = Children.toArray(children)[0]
  const props = isValidElement<{className?: string; children?: ReactNode}>(child) ? child.props : {}
  const code = String(props.children ?? '').replace(/\n$/, '')
  const language = props.className?.replace('language-', '') ?? ''
  const colored = language && hljs.getLanguage(language) ? hljs.highlight(code, {language}).value : null
  return <div className="code-frame">
    <div className="code-header"><span>{language || 'Code'}</span><CopyButton text={code} label="Copy code" /></div>
    <pre>{colored ? <code dangerouslySetInnerHTML={{__html: colored}} /> : <code>{code}</code>}</pre>
  </div>
}

export function Answer({message, regenerate, onSource}: {
  message: Message; regenerate?: () => void; onSource: (sources: Evidence[], answer: string, sourceId?: string) => void
}) {
  const {metadata} = message
  const sources = metadata.sources ?? []
  const cited = new Set(metadata.citations?.cited ?? [])
  const titleFor = (id: string) => sources.find(source => source.metadata.id === id)?.metadata.title
  const markdown = message.content.replace(/\[source:([\w-]+)\]/g, (original, id: string) => (
    cited.has(id) && titleFor(id) ? `[${titleFor(id)!.replace(/[\[\]]/g, '')}](#source:${id})` : original
  ))
  return <article className="message assistant-message" data-testid="assistant-message">
    <div className="message-name"><Orb small /><strong>LabFix</strong>
      {metadata.mode === 'baseline' && <span className="soft-tag">Without retrieved documentation</span>}</div>
    <div className="answer-content" dir="auto">
      <Markdown remarkPlugins={[remarkGfm]} components={{
        pre: ({children}) => <CodeBlock>{children}</CodeBlock>,
        a: ({href, children}) => href?.startsWith('#source:')
          ? <button className="citation" onClick={() => onSource(sources, message.content, href.slice(8))} type="button"><BookOpen size={13} />{children}</button>
          : <a href={href} target="_blank" rel="noreferrer">{children}</a>,
      }}>{markdown}</Markdown>
    </div>
    <div className="answer-actions">
      {sources.length > 0 && <button type="button" className="source-control" onClick={() => onSource(sources, message.content)}><BookOpen size={15} /> Sources</button>}
      <CopyButton text={message.content} label="Copy response" />
      {regenerate && <button type="button" className="icon-button" title="Regenerate response" aria-label="Regenerate response"
        onClick={regenerate}><RotateCcw size={16} /></button>}
      {metadata.timings && <details className="message-details"><summary>Details</summary>
        <dl>{Object.entries(metadata.timings).map(([key,value]) => value == null ? null
          : <div key={key}><dt>{key.replaceAll('_', ' ')}</dt><dd>{typeof value === 'number' ? value.toFixed(key.includes('tokens') ? 0 : 3) : String(value)}</dd></div>)}</dl>
        {metadata.query && <p>Search: {metadata.query}</p>}
      </details>}
    </div>
  </article>
}

export function UserMessage({content}: {content: string}) {
  return <article className="message user-message" data-testid="user-message"><p dir="auto">{content}</p></article>
}

export function Working({stage}: {stage: Stage}) {
  return <div className="working" role="status" data-testid="working-status"><Orb small busy /><span>{labels[stage]}…</span></div>
}

export function Composer({onSend, onStop, disabled, stage, mode}: {
  onSend: (text: string) => void; onStop: () => void; disabled: boolean; stage?: Stage; mode: Mode
}) {
  const [draft, setDraft] = useState('')
  const input = useRef<HTMLTextAreaElement>(null)
  useEffect(() => {
    if (input.current) {
      input.current.style.height = 'auto'
      input.current.style.height = `${Math.min(140, input.current.scrollHeight)}px`
    }
  }, [draft])
  function submit(event?: FormEvent) {
    event?.preventDefault()
    if (!disabled && !stage && draft.trim()) { onSend(draft.trim()); setDraft('') }
  }
  function key(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault(); submit()
    }
  }
  return <div className="composer-wrap">
    <form className="composer" onSubmit={submit}>
      <textarea ref={input} aria-label="Message LabFix" placeholder="Ask LabFix…" value={draft} dir="auto"
        onChange={event => setDraft(event.target.value)} onKeyDown={key} rows={1} maxLength={2000} />
      {stage ? <button className="send-button stop-button" type="button" aria-label="Stop response" onClick={onStop}><Square size={16} fill="currentColor" /></button>
        : <button className="send-button" type="submit" aria-label="Send message" disabled={disabled || !draft.trim()}><ArrowUp size={22} /></button>}
    </form>
    <div className="composer-footer"><span>{mode === 'baseline' ? 'Without retrieved documentation' : 'Runs locally'}</span><span>Shift + Enter for a new line</span></div>
  </div>
}

export function Sources({sources, answer, selected, onClose}: {sources: Evidence[]; answer: string; selected?: string; onClose: () => void}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const reduced = useReducedMotion()
  const [closing, setClosing] = useState(false)
  useEffect(() => {
    const element = dialog.current
    element?.showModal()
    if (selected && sources[0]?.metadata.id !== selected) {
      element?.querySelector(`[data-source="${CSS.escape(selected)}"]`)?.scrollIntoView({block: 'start'})
    }
    return () => element?.close()
  }, [selected, sources])
  useEffect(() => {
    if (!closing) return
    const timer = window.setTimeout(onClose, 190)
    return () => window.clearTimeout(timer)
  }, [closing, onClose])
  function close() {if (reduced) onClose(); else setClosing(true)}
  const cited = new Set(Array.from(answer.matchAll(/\[source:([\w-]+)\]/g), match => match[1]))
  const groups = new Map<string, Evidence[]>()
  for (const source of sources) {
    const list = groups.get(source.metadata.id) ?? []
    list.push(source)
    groups.set(source.metadata.id, list)
  }
  return <dialog ref={dialog} className="source-dialog" data-closing={closing} aria-label="Retrieved evidence"
    onCancel={event => {event.preventDefault(); close()}}
    onClick={event => {if (event.target === event.currentTarget) close()}}>
    <section className="source-panel">
      <header><h2>Sources</h2><button onClick={close} className="icon-button" aria-label="Close sources"><X size={20} /></button></header>
      <p>Documentation retrieved for this reply. Citation checks confirm source IDs. Review the passages for claim support.</p>
      {[...groups.values()].map(group => {
        const source = group[0]
        const id = source.metadata.id
        return <article className={`source-item ${selected === id ? 'selected-source' : ''}`} data-source={id} key={id}>
          <div className="source-heading">
            <div><h3>{source.metadata.title}</h3><small>{cited.has(id) ? 'Cited in reply' : 'Retrieved'} · {source.metadata.topic}</small></div>
            <a href={source.metadata.url} aria-label={'Open official source: ' + source.metadata.title}
              target="_blank" rel="noreferrer"><ExternalLink size={16} /></a>
          </div>
          <blockquote>{source.text.split('\n').map((line, index) => {
          const excerpt = line.trim()
          return <span key={index}>{excerpt.length >= 12 && answer.includes(excerpt) ? <mark>{line}</mark> : line}{'\n'}</span>
          })}</blockquote>
          {group.length > 1 && <details><summary>More from this document</summary>
            {group.slice(1).map(item => <blockquote key={item.id}>{item.text}</blockquote>)}</details>}
          <details><summary>Retrieval details</summary><p>Rank {source.rank} · Cosine {source.similarity.toFixed(3)} · {source.metadata.license}</p></details>
        </article>
      })}
    </section>
  </dialog>
}
