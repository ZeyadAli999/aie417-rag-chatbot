"""Local FastAPI transport for the conversational LabFix app."""
import asyncio
from contextlib import asynccontextmanager, suppress
from functools import lru_cache
import json
import os
from pathlib import Path
from statistics import mean, median
from typing import Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .config import ROOT
from .conversations import ChatStore
from .documents import load_documents
from .evaluation import result_path
from .pipeline import index_statistics
from .report import summarize
from .web_engine import WebEngine


class RenameRequest(BaseModel):
    title: str = Field(min_length=1, max_length=100)

    @field_validator('title')
    @classmethod
    def nonempty(cls, title):
        if not title.strip():
            raise ValueError('Enter a title.')
        return title.strip()


class TurnRequest(BaseModel):
    text: str = Field(default='', max_length=2000)
    mode: Literal['rag', 'baseline'] = 'rag'
    regenerate: bool = False


@lru_cache(maxsize=1)
def library():
    return load_documents()


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def experiments():
    entries = [{'id': 'task007', 'label': 'TASK-007 · Initial run', 'sets': ['original', 'challenge']}]
    labels = {'task011-qwen3-vulkan': 'TASK-011 · Qwen3 recovery',
              'task012-final': 'TASK-012 · Reliability',
              'task018-offline': 'TASK-018 · Offline release',
              'task019-safety': 'TASK-019 · Submission safety audit'}
    for task, label in labels.items():
        sets = [key for key in ('original', 'challenge', 'regression') if result_path(key, task).exists()]
        if not sets:
            continue
        entries.append({'id': task, 'label': label, 'sets': sets})
    return entries


def create_app(db_path=None, engine_factory=WebEngine, serve_frontend=True):
    @asynccontextmanager
    async def lifespan(application):
        application.state.store = ChatStore(db_path or os.environ.get('LABFIX_WEB_DB', ROOT / '.cache' / 'labfix-web.sqlite3'))
        application.state.engine = engine_factory()
        application.state.jobs = {}
        application.state.engine.start()
        try:
            yield
        finally:
            jobs = list(application.state.jobs.values())
            for task in jobs:
                task.cancel()
            if jobs:
                await asyncio.gather(*jobs, return_exceptions=True)
            await application.state.engine.close()

    app = FastAPI(title='LabFix AI', version='2.0', lifespan=lifespan)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=['127.0.0.1', 'localhost', 'testserver'])

    @app.middleware('http')
    async def same_origin(request, call_next):
        origin = request.headers.get('origin')
        if origin and request.method not in {'GET', 'HEAD', 'OPTIONS'}:
            parsed = urlsplit(origin)
            if parsed.scheme != 'http' or parsed.hostname not in {'localhost', '127.0.0.1'}:
                return JSONResponse({'detail': 'Only local browser requests are accepted.'}, status_code=403)
        return await call_next(request)

    @app.get('/api/readiness')
    async def readiness(request: Request):
        return request.app.state.engine.status()

    @app.get('/api/conversations')
    def conversations(request: Request, search: str = Query(default='', max_length=100)):
        return request.app.state.store.recent(search.strip())

    @app.post('/api/conversations', status_code=201)
    def create(request: Request):
        return request.app.state.store.create()

    @app.get('/api/conversations/{chat_id}')
    def conversation(chat_id: str, request: Request):
        data = request.app.state.store.get(chat_id)
        if data is None:
            raise HTTPException(404, 'Conversation not found.')
        return data

    @app.patch('/api/conversations/{chat_id}')
    async def rename(chat_id: str, body: RenameRequest, request: Request):
        if not request.app.state.store.rename(chat_id, body.title):
            raise HTTPException(404, 'Conversation not found.')
        return {'title': body.title}

    @app.delete('/api/conversations/{chat_id}')
    async def delete(chat_id: str, request: Request):
        if chat_id in request.app.state.jobs:
            raise HTTPException(409, 'Stop the running reply before deleting this conversation.')
        if not request.app.state.store.delete(chat_id):
            raise HTTPException(404, 'Conversation not found.')
        return {'deleted': True}

    @app.post('/api/conversations/{chat_id}/stop', status_code=202)
    async def stop(chat_id: str, request: Request):
        if request.app.state.store.get(chat_id) is None:
            raise HTTPException(404, 'Conversation not found.')
        task = request.app.state.jobs.get(chat_id)
        if task and not task.done() and not task.cancelling():
            task.cancel()
            return {'cancelled': True}
        return {'cancelled': False}

    @app.post('/api/conversations/{chat_id}/messages')
    async def send(chat_id: str, body: TurnRequest, request: Request):
        state = request.app.state
        if chat_id in state.jobs or len(state.jobs) >= 4:
            raise HTTPException(409, 'A reply is already running or the local queue is full.')
        if not body.text.strip() and not body.regenerate:
            raise HTTPException(422, 'Enter a question first.')
        try:
            current, history = state.store.begin(chat_id, body.text.strip(), body.regenerate)
        except KeyError as exc:
            raise HTTPException(404, 'Conversation not found.') from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        events = asyncio.Queue()

        async def emit(event, data):
            await events.put((event, data))

        async def run():
            try:
                await emit('accepted', {'user': current, 'regenerate': body.regenerate})
                content, meta = await state.engine.reply(current['content'], history, body.mode, emit)
                answer = state.store.finish(chat_id, current['number'], content, meta)
                await emit('final', {'message': answer})
            except asyncio.CancelledError:
                await emit('cancelled', {'message': 'Reply stopped.'})
            except (ValueError, RuntimeError) as error:
                await emit('error', {'message': str(error)})
            except Exception:
                await emit('error', {'message': 'The local runtime did not finish. Try again.'})
            finally:
                state.jobs.pop(chat_id, None)
                await events.put(None)

        task = asyncio.create_task(run())
        state.jobs[chat_id] = task
        await asyncio.sleep(0)

        async def stream():
            try:
                while (item := await events.get()) is not None:
                    name, data = item
                    yield f'event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n'
            finally:
                if not task.done():
                    task.cancel()
                    with suppress(asyncio.CancelledError):
                        await task

        return StreamingResponse(stream(), media_type='text/event-stream', headers={'Cache-Control': 'no-store'})

    @app.get('/api/library')
    def knowledge(search: str = Query(default='', max_length=120), topic: str = Query(default='', max_length=50)):
        docs = library()
        query = search.strip().casefold()
        return {'count': len(docs), 'index': index_statistics(docs),
                'topics': sorted({meta['topic'] for meta, _ in docs}),
                'documents': [
                    {**meta, 'preview': text[:360]} for meta, text in docs
                    if (not topic or meta['topic'] == topic)
                    and (not query or query in f"{meta['title']} {meta['id']} {text}".casefold())
                ]}

    @app.get('/api/library/{document_id}')
    def document(document_id: str):
        for meta, text in library():
            if meta['id'] == document_id:
                return {**meta, 'text': text}
        raise HTTPException(404, 'Document not found.')

    @app.get('/api/evaluations')
    def evaluation_catalog():
        return experiments()

    @app.get('/api/evaluation-conversations')
    def evaluation_conversations():
        root = ROOT / 'evaluation'
        release = root / 'experiments' / 'task018-offline'
        entries = []
        task013 = root / 'conversation' / 'task013-browser-summary.json'
        if task013.exists():
            entries.append({'label': 'TASK-013 historical browser run', **read_json(task013)})
        for task in ('014', '015', '016'):
            trace = read_json(root / 'conversation' / f'task{task}-live.json')
            if not isinstance(trace, dict) or not trace.get('cases'):
                continue
            cases = trace['cases']
            timings = [turn.get('metadata', {}).get('timings', {}).get('total')
                       for case in cases for turn in case['turns']]
            totals = [t for t in timings if isinstance(t, (int, float))]
            entries.append({'label': f'TASK-{task} historical live run', 'conversations': len(cases),
                            'turns': len(timings), 'median_seconds': median(totals) if totals else None})
        for dataset in ('historical', 'fresh'):
            path = release / f'{dataset}-summary.json'
            if path.exists():
                entries.append({'label': f'TASK-018 {dataset} replay', **read_json(path)})
        return entries

    @app.get('/api/evaluations/{experiment}/{set_name}')
    def evaluation(experiment: str, set_name: Literal['original', 'challenge', 'regression']):
        entry = next((item for item in experiments() if item['id'] == experiment), None)
        if entry is None or set_name not in entry['sets']:
            raise HTTPException(404, 'Saved evaluation not found.')
        path = result_path(set_name, None if experiment == 'task007' else experiment)
        result = read_json(path)
        reviews = path.with_name(f'{path.stem}-reviews.json')
        review_map = read_json(reviews) if reviews.exists() else {
            row['question']['id']: row['human_review'] for row in result['results'] if row.get('human_review')
        }
        scores = {}
        for kind in ('ai', 'ai_assisted', 'independent_human'):
            group = [review for review in review_map.values() if review['reviewer_type'] == kind]
            if group:
                scores[kind] = {'count': len(group), **{
                    mode: {metric: mean(item[mode][metric] for item in group) for metric in ('correctness', 'relevance')}
                    for mode in ('rag', 'baseline')
                }}
        runtime = path.parent / 'runtime.json'
        initial_runtime = path.parent / 'runtime' / 'smoke-cpu.json'
        memory = read_json(runtime) if runtime.exists() else (
            read_json(initial_runtime).get('memory', {}) if initial_runtime.exists() else {}
        )
        if experiment in {'task018-offline', 'task019-safety'}:
            capacity = path.parent / 'capacity.json'
            if experiment == 'task019-safety':
                capacity = capacity.parent.parent / 'task018-offline' / capacity.name
            if capacity.exists():
                memory = next((row.get('memory', {}) for row in read_json(capacity)
                               if row['context'] == result['settings']['context_budget']), {})
            cases = [
                {'question': row['question'], **{mode: {
                    key: row[mode][key] for key in ('answer', 'generation_seconds', 'total_seconds', 'insufficient')
                } for mode in ('rag', 'baseline')}}
                for row in result['results']
            ]
        else:
            cases = result['results']
        return {'experiment': entry, 'metrics': summarize(result), 'settings': result['settings'], 'memory': memory,
                'scores': scores, 'reviews': review_map, 'cases': cases}

    dist = Path(ROOT / 'web' / 'dist')
    if serve_frontend and dist.is_dir():
        app.mount('/', StaticFiles(directory=dist, html=True), name='frontend')
    return app


app = create_app()
