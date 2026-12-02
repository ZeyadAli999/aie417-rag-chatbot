import { useEffect, useState } from 'react'
import { BookOpen, ExternalLink, Search } from 'lucide-react'
import Markdown from 'react-markdown'
import { request } from './api'
import type { SourceMeta } from './api'

interface LibraryData {
  count: number; index: {chunks: number; fingerprint: string} | null; topics: string[];
  documents: (SourceMeta & {preview: string})[];
}

export function Library() {
  const [search, setSearch] = useState('')
  const [topic, setTopic] = useState('')
  const [data, setData] = useState<LibraryData>()
  const [problem, setProblem] = useState('')
  const [selected, setSelected] = useState<(SourceMeta & {text: string})>()
  useEffect(() => {
    const abort = new AbortController()
    const params = new URLSearchParams({search, topic})
    const delay = window.setTimeout(() => {
      request<LibraryData>('/api/library?' + params, {signal: abort.signal})
        .then(result => {setData(result); setProblem('')})
        .catch(error => {if (!abort.signal.aborted) setProblem(error.message)})
    }, search ? 160 : 0)
    return () => {abort.abort(); window.clearTimeout(delay)}
  }, [search, topic])

  async function preview(id: string) {
    try {setSelected(await request('/api/library/' + id))}
    catch (error) {setProblem((error as Error).message)}
  }

  return <section className="data-page">
    <div className="page-heading"><span className="page-icon"><BookOpen size={20} /></span><h1>Knowledge Library</h1></div>
    <p className="page-intro">Browse the documentation LabFix uses when it answers technical questions.</p>
    {data && <div className="stat-row">
      <div><strong>{data.count}</strong><span>Source documents</span></div>
      <div><strong>{data.index?.chunks ?? '—'}</strong><span>Indexed passages</span></div>
      <div><strong>{data.topics.length}</strong><span>Topics</span></div>
    </div>}
    <div className="data-filters">
      <label className="library-search"><Search size={17} /><input maxLength={120} aria-label="Search documentation" placeholder="Search documentation" value={search} onChange={event => setSearch(event.target.value)} /></label>
      <select aria-label="Filter topic" value={topic} onChange={event => setTopic(event.target.value)}><option value="">All topics</option>
        {data?.topics.map(item => <option key={item}>{item}</option>)}</select>
    </div>
    {problem && <p role="alert">{problem}</p>}
    {!data && !problem && <p role="status">Loading the library…</p>}
    {data?.documents.length === 0 && <p role="status">No documents match these filters.</p>}
    <div className="doc-grid">
      {data?.documents.map(doc => <article className="data-card doc-card" key={doc.id}>
        <span className="eyebrow">{doc.topic}</span><h2>{doc.title}</h2><p>{doc.preview
          .split('\n').filter(line => !line.trim().startsWith(':') && !/^[\s=*\-`]{3,}$/.test(line))
          .join(' ').replace(/[*=]{3,}/g, '').replace(/\s+/g, ' ').trim()}…</p>
        <small>{doc.license} · {doc.revision}</small>
        <div><button className="text-action" onClick={() => void preview(doc.id)}>Read document</button>
          <a href={doc.url} target="_blank" rel="noreferrer">Official source <ExternalLink size={13} /></a></div>
      </article>)}
    </div>
    {selected && <DocumentPreview data={selected} onClose={() => setSelected(undefined)} />}
  </section>
}

function DocumentPreview({data, onClose}: {data: SourceMeta & {text: string}; onClose: () => void}) {
  const [dialog, setDialog] = useState<HTMLDialogElement | null>(null)
  useEffect(() => {dialog?.showModal(); return () => dialog?.close()}, [dialog])
  return <dialog ref={setDialog} className="document-dialog" aria-label={data.title} onCancel={onClose}>
    <header><h2>{data.title}</h2><button className="text-action" onClick={onClose}>Close</button></header>
    <div className="answer-content"><Markdown>{data.text}</Markdown></div>
  </dialog>
}

interface Entry {id: string; label: string; sets: string[]}
interface SavedAnswer {answer: string; generation_seconds: number; total_seconds?: number; insufficient: boolean}
interface ConversationRun {label: string; conversations: number; turns: number; median_seconds: number | null; technical_median_seconds?: number | null; timing_scope?: string}
interface SavedEvaluation {
  metrics: {
    cases: number; answerable_cases: number; k: number; hit_at_k: number | null; recall_at_k: number | null;
    valid_rag_citation_ids: number; rag_citation_eligible_cases: number; answerable_nonabstaining_nonempty: number;
    modes: Record<'rag' | 'baseline', {median_generation_seconds: number; median_total_seconds?: number}>;
  };
  scores: Record<string, {count: number; rag: {correctness: number; relevance: number}; baseline: {correctness: number; relevance: number}}>;
  cases: {question: {id: string; question: string; answerable: boolean}; rag: SavedAnswer; baseline: SavedAnswer}[];
  memory: {peak_process_plus_server_rss_mib?: number; peak_rss_mib?: number; peak_device_used_mib?: number; peak_cuda_allocated_mib?: number};
}
const percent = (value: number | null) => value === null ? '—' : (100 * value).toFixed(0) + '%'
const ratio = (numerator: number, denominator: number) => denominator ? numerator / denominator : null

function Bar({label, value, caption, max = 1, muted = false}: {label: string; value: number | null; caption: string; max?: number; muted?: boolean}) {
  return <div className={'chart-row' + (muted ? ' muted' : '')}>
    <div><strong>{label}</strong><span>{caption}</span></div>
    <div className="chart-rail" aria-hidden="true"><span style={{width: ((value ?? 0) / max * 100) + '%'}} /></div>
  </div>
}

export function Evaluation() {
  const [entries, setEntries] = useState<Entry[]>([])
  const [experiment, setExperiment] = useState('task012-final')
  const [setName, setSetName] = useState('original')
  const [result, setResult] = useState<SavedEvaluation>()
  const [comparison, setComparison] = useState<[Entry, SavedEvaluation][]>([])
  const [conversationRuns, setConversationRuns] = useState<ConversationRun[]>([])
  const [problem, setProblem] = useState('')
  const chosen = entries.find(item => item.id === experiment)
  useEffect(() => {
    request<Entry[]>('/api/evaluations').then(items => {
      setEntries(items)
      if (items.some(item => item.id === 'task018-offline' && item.sets.includes('original'))) setExperiment('task018-offline')
    }).catch(error => setProblem(error.message))
    request<ConversationRun[]>('/api/evaluation-conversations').then(setConversationRuns).catch(() => {})
  }, [])
  useEffect(() => {
    if (!entries.length) return
    const abort = new AbortController()
    setResult(undefined)
    setProblem('')
    const matches = entries.filter(item => item.sets.includes(setName))
    Promise.allSettled(matches.map(async item => [item, await request<SavedEvaluation>(
      '/api/evaluations/' + item.id + '/' + setName, {signal: abort.signal},
    )] as [Entry, SavedEvaluation])).then(results => {
      if (abort.signal.aborted) return
      const available = results.flatMap(item => item.status === 'fulfilled' ? [item.value] : [])
      setComparison(available)
      const next = available.find(([item]) => item.id === experiment)?.[1]
      setResult(next)
      if (!next) setProblem('The chosen benchmark could not be loaded.')
    })
    return () => abort.abort()
  }, [entries, experiment, setName])
  const metrics = result?.metrics

  return <section className="data-page evaluation">
    <h1>Evaluation</h1><p className="page-intro">Compare saved benchmarks, reviewed answers, and conversation replays.</p>
    <div className="data-filters">
      <label className="select-label">Experiment<select value={experiment} onChange={event => {
        setExperiment(event.target.value)
        const sets = entries.find(item => item.id === event.target.value)?.sets
        if (sets && !sets.includes(setName)) setSetName(sets[0])
      }}>{entries.map(item => <option key={item.id} value={item.id}>{item.label}</option>)}</select></label>
      <label className="select-label">Question set<select value={setName} onChange={event => setSetName(event.target.value)}>
        {chosen?.sets.map(item => <option value={item} key={item}>{item[0].toUpperCase() + item.slice(1)}</option>)}</select></label>
    </div>
    {problem && <p role="alert">{problem}</p>}
    {!problem && !result && <p role="status">Loading saved measurements…</p>}
    {result && metrics && <>
      <div className="evaluation-grid">
        <section className="data-card"><h2>Retrieval and answer coverage</h2><p>{metrics.cases} benchmark questions · {metrics.answerable_cases} with judged retrieval</p>
          <Bar label={'Hit@' + metrics.k} value={metrics.hit_at_k} caption={percent(metrics.hit_at_k)} />
          <Bar label={'Recall@' + metrics.k} value={metrics.recall_at_k} caption={percent(metrics.recall_at_k)} />
          <Bar label="Nonempty answers without abstention" value={ratio(metrics.answerable_nonabstaining_nonempty, metrics.answerable_cases)}
            caption={metrics.answerable_nonabstaining_nonempty + ' / ' + metrics.answerable_cases} />
          <Bar label="Valid citation IDs" value={ratio(metrics.valid_rag_citation_ids, metrics.rag_citation_eligible_cases)}
            caption={metrics.valid_rag_citation_ids + ' / ' + metrics.rag_citation_eligible_cases} />
          <p className="metric-note">A nonempty answer can still be wrong. Citation validity checks source IDs.</p>
        </section>
        <section className="data-card"><h2>Latency and memory</h2><p>Median {metrics.modes.rag.median_total_seconds === undefined ? 'generation' : 'total'} latency</p>
          {(['rag','baseline'] as const).map(mode => <Bar key={mode} label={mode === 'rag' ? 'RAG' : 'Baseline'} muted={mode === 'baseline'}
            max={Math.max(1, ...Object.values(metrics.modes).map(value => value.median_total_seconds ?? value.median_generation_seconds))}
            value={metrics.modes[mode].median_total_seconds ?? metrics.modes[mode].median_generation_seconds}
            caption={(metrics.modes[mode].median_total_seconds ?? metrics.modes[mode].median_generation_seconds).toFixed(2) + ' s'} />)}
          <dl className="facts">
            {Object.entries(result.memory).filter(([key, value]) => key.includes('peak') && typeof value === 'number').map(([key, value]) =>
              <div key={key}><dt>{key.replace(/_mib$/, '').replaceAll('_', ' ')}</dt><dd>{value.toFixed(0)} MiB</dd></div>)}
          </dl>
          {!Object.keys(result.memory).some(key => key.includes('peak')) && <p className="metric-note">No peak memory measurement in this saved run.</p>}
        </section>
        <section className="data-card"><h2>Reviewed answers</h2>
          {Object.entries(result.scores).map(([kind, score]) => <div key={kind} className="score-group">
            <p>{kind === 'ai' ? 'AI review' : kind === 'ai_assisted' ? 'AI-assisted review' : 'Independent human review'} · {score.count} questions · scale 0–2</p>
            {(['correctness', 'relevance'] as const).map(metric => <dl className="facts" key={metric}>
              <div><dt>{metric}</dt><dd>RAG {score.rag[metric].toFixed(2)} · Baseline {score.baseline[metric].toFixed(2)}</dd></div>
            </dl>)}
          </div>)}
          {!Object.keys(result.scores).length && <p>No saved review for this set.</p>}
        </section>
        <section className="data-card"><h2>Experiments at a glance</h2><p>Hit rate on the selected question set</p>
          {comparison.map(([item, snapshot]) => <Bar key={item.id} label={item.label} value={snapshot.metrics.hit_at_k}
            caption={percent(snapshot.metrics.hit_at_k)} muted={item.id !== experiment} />)}
        </section>
      </div>
      {conversationRuns.length > 0 && <section className="data-card"><h2>Multi-turn conversations</h2>
        <p className="metric-note">Automatic replay counts and timings. Answer correctness is reviewed separately.</p>
        <dl className="facts">{conversationRuns.map(run => <div key={run.label}>
          <dt>{run.label}</dt><dd>{run.conversations} chats · {run.turns} turns
            {run.median_seconds !== null && ' · ' + run.median_seconds.toFixed(2) + ' s ' + (run.timing_scope ? 'browser' : 'server') + ' median'}
            {run.technical_median_seconds != null && ' · ' + run.technical_median_seconds.toFixed(2) + ' s technical median'}</dd>
        </div>)}</dl>
      </section>}
      <section className="data-card question-cases"><h2>Question responses</h2>
        {result.cases.map(row => <details key={row.question.id}><summary>{row.question.question}</summary>
          <div className="eval-answer-grid">{(['rag','baseline'] as const).map(mode => <article key={mode}>
            <h3>{mode === 'rag' ? 'RAG' : 'Baseline'}</h3><div className="answer-content"><Markdown>{row[mode].answer || 'No answer recorded.'}</Markdown></div>
            <small>{(row[mode].total_seconds ?? row[mode].generation_seconds).toFixed(2)} s {row[mode].total_seconds === undefined ? 'generation' : 'total'}</small>
          </article>)}</div>
        </details>)}
      </section>
    </>}
  </section>
}
