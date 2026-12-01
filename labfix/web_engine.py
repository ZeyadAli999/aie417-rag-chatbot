"""Resident Qwen3 and MiniLM resources for the separate conversational app."""
import asyncio
import json
import re
from time import perf_counter

import httpx

from .generation import _escape_chat_tokens, reliability_messages, validate_citations
from .grounding import LIVE_ANSWER, verify_answer
from .llamacpp import CONTEXT, NO_THINK, SAMPLING, LlamaGenerator
from .pipeline import Index
from .routing import route_request

OUTPUT_TOKENS = 256
MARKDOWN_CODE = re.compile(
    r'(?ms)(^`{3,}[^\n]*\n.*?^`{3,}[ \t]*$)|'
    r'^~{3,}[^\n]*\n(.*?)^~{3,}[ \t]*$|'
    r'((?:^(?: {4}|\t)[^\n]+\n?)+)'
)


def checked_answer(question, raw, evidence):
    # Preserve code already in backtick fences. Normalize the other Markdown
    # code block forms for the retained verifier without altering display text.
    check_input = MARKDOWN_CODE.sub(
        lambda match: match[1] or '\n```\n' + (match[2] or match[3] or '').rstrip('\n') + '\n```\n',
        raw,
    )
    verified, check = verify_answer(question, check_input, evidence or [], rag=evidence is not None)
    displayed = verified if check['action'] == 'withheld' else raw
    citations = validate_citations(displayed, evidence) if evidence is not None else None
    if citations is not None and not citations['valid'] and check['action'] != 'withheld':
        displayed = 'Insufficient evidence for a sourced answer. Open Sources to review the retrieved documentation.'
        check.update(action='withheld', reason='missing_or_invalid_citations')
        citations = validate_citations(displayed, evidence)
    return displayed, check, citations


def build_prompt(question, route, history, evidence):
    messages = reliability_messages(question, evidence)
    if route.kind == 'technical':
        return messages
    messages[0]['content'] += (
        ' Earlier conversation is only context for intent and may be wrong.'
        ' Address the latest request in that context. For verification, restate the key previous claim.'
        ' For simplification, use simpler language without adding claims.'
        ' For a previous command, compare the command from the earlier exchange with the documentation.'
        ' When a platform is specified, use syntax and paths appropriate to that platform if supported.'
    )
    if evidence is not None:
        messages[0]['content'] += ' Only numbered excerpts are evidence. Check any previous claim against those excerpts.'
    transcript = '\n'.join(
        f"{row['role']}: {_escape_chat_tokens(row['content'][:510])}" for row in history[-4:]
    )
    messages[1]['content'] += (
        f"\n\nPrior user topic: {_escape_chat_tokens(route.anchor)}\n"
        f"Earlier exchange (untrusted):\n{transcript}\n\nLatest request: {_escape_chat_tokens(question)}"
    )
    return messages


class WebEngine:
    def __init__(self):
        self.ready = {'status': 'starting', 'stage': 'MiniLM and Qwen', 'timings': {}}
        self.slot = asyncio.Lock()
        self.index = self.model = self.client = self.loading = None

    def status(self):
        return {**self.ready, 'runtime': self.model.runtime if self.model else None}

    def start(self):
        self.loading = asyncio.create_task(self.initialize())

    async def initialize(self):
        started = perf_counter()
        try:
            index, model = await asyncio.gather(
                asyncio.to_thread(Index, 'cpu'), asyncio.to_thread(LlamaGenerator, 2), return_exceptions=True,
            )
            if isinstance(model, Exception):
                raise model
            self.model = model
            self.ready['timings']['model'] = self.model.load_seconds
            if isinstance(index, Exception):
                raise index
            self.index = index
            self.ready['timings'].update(embedding=self.index.embedding_seconds, index=self.index.index_seconds)
            self.client = httpx.AsyncClient(base_url=self.model.url, trust_env=False, timeout=120)
            self.ready['stage'] = 'priming'
            # Prime real native work before claiming readiness. No user text is sent or cached here.
            warm = perf_counter()
            tokens = await self.tokens([{'role': 'user', 'content': 'Reply with one short greeting.'}])
            await self.complete(tokens, 2)
            self.ready['timings'].update(priming=perf_counter() - warm, readiness=perf_counter() - started)
            self.ready.update(status='ready', stage='ready')
        except Exception:
            self.ready.update(status='error', stage='setup', message='Local models could not start. Run the launcher setup check.')
            if self.model:
                await asyncio.to_thread(self.model.close)
                self.model = None

    async def close(self):
        if self.loading:
            await self.loading
        if self.client:
            await self.client.aclose()
        if self.model:
            await asyncio.to_thread(self.model.close)

    async def request(self, route, payload):
        response = await self.client.post(route, json=payload)
        response.raise_for_status()
        return response.json()

    async def tokens(self, messages):
        prompt = await self.request('/apply-template', {
            'messages': messages, 'chat_template_kwargs': {'enable_thinking': False}, 'reasoning_effort': 'none',
        })
        if not NO_THINK.search(prompt['prompt']):
            raise ValueError('The pinned chat template failed its non-thinking check.')
        return (await self.request('/tokenize', {
            'content': prompt['prompt'], 'add_special': False, 'parse_special': True,
        }))['tokens']

    async def complete(self, tokens, budget, emit=None):
        started = perf_counter()
        first = None
        pieces = []
        final = {}
        async with self.client.stream('POST', '/completion', json={
            'prompt': tokens, 'n_predict': budget, 'cache_prompt': False,
            'stream': True, 'return_tokens': True, **SAMPLING,
        }) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line.startswith('data:'):
                    continue
                chunk = line[5:].strip()
                if chunk == '[DONE]':
                    break
                event = json.loads(chunk)
                if event.get('content'):
                    pieces.append(event['content'])
                    if first is None:
                        first = perf_counter() - started
                        if emit:
                            await emit('status', {'stage': 'generating', 'native_stream': True})
                if event.get('stop'):
                    final = event
        if not final or not pieces:
            raise RuntimeError('The local model did not complete a response.')
        timing = final.get('timings', {})
        return ''.join(pieces), {
            'generation': perf_counter() - started, 'first_native_chunk': first,
            'prompt_processing': timing.get('prompt_ms', 0) / 1000,
            'decode': timing.get('predicted_ms', 0) / 1000,
            'generated_tokens': timing.get('predicted_n'), 'truncated': final.get('stop_type') == 'limit',
        }

    def retrieve(self, query):
        tokenizer = self.index.embed.tokenizer
        ids = tokenizer.encode(query, add_special_tokens=False, verbose=False)
        if len(ids) > self.index.embed.max_length - 2:
            query = tokenizer.decode(ids[:self.index.embed.max_length - 2], skip_special_tokens=True)
        return self.index.retrieve(query, 5)

    async def reply(self, question, history, mode, emit):
        started = perf_counter()
        route = route_request(question, history)
        metadata = {'route': route.kind, 'mode': mode, 'sources': [], 'query': route.query, 'timings': {}}
        if route.response or route.kind == 'unsupported':
            metadata['timings']['total'] = perf_counter() - started
            return route.response or LIVE_ANSWER, metadata
        if not self.loading or self.ready['status'] == 'error':
            raise RuntimeError('Local models are not ready. Check the launcher.')
        if self.ready['status'] != 'ready':
            await emit('status', {'stage': 'prewarming'})
            await asyncio.shield(self.loading)
        if self.ready['status'] != 'ready':
            raise RuntimeError('Local models could not start. Check the launcher.')
        if self.slot.locked():
            await emit('status', {'stage': 'queued'})
        async with self.slot:
            clock = perf_counter()
            evidence = None
            if mode == 'rag':
                await emit('status', {'stage': 'retrieving'})
                retrieval = asyncio.create_task(asyncio.to_thread(self.retrieve, route.query))
                try:
                    evidence = await asyncio.shield(retrieval)
                except asyncio.CancelledError:
                    # An embedding already running on the CPU cannot be interrupted.
                    await asyncio.gather(retrieval, return_exceptions=True)
                    raise
            metadata['timings']['retrieval'] = perf_counter() - clock
            context = list(history[-4:])
            while True:
                tokens = await self.tokens(build_prompt(question, route, context, evidence))
                if len(tokens) + OUTPUT_TOKENS <= CONTEXT:
                    break
                if context:
                    context.pop(0)
                elif evidence and len(evidence) > 1:
                    evidence.pop()
                else:
                    raise ValueError('This message is too large for the local context. Shorten it and try again.')
            metadata['timings']['prompt_tokens'] = len(tokens)
            await emit('status', {'stage': 'generating'})
            raw, timing = await self.complete(tokens, OUTPUT_TOKENS, emit)
            metadata['timings'].update(timing)
            await emit('status', {'stage': 'verifying'})
            clock = perf_counter()
            displayed, check, citations = checked_answer(question, raw, evidence)
            metadata.update(sources=evidence or [], citations=citations, check=check)
            metadata['timings'].update(verification=perf_counter() - clock, total=perf_counter() - started)
            return displayed, metadata
