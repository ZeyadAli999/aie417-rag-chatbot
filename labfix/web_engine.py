"""Resident Qwen3 and MiniLM resources for the conversational app."""
import asyncio
from dataclasses import replace
import json
import os
import re
from time import perf_counter

import httpx

from .generation import _escape_chat_tokens, reliability_messages, validate_citations
from .grounding import FENCE, INLINE, LIVE_ANSWER, verify_answer
from .intent import ARABIC, ConversationalRouter, explicit_kind, localized, normalized
from .llamacpp import CONTEXT, NO_THINK, SAMPLING, LlamaGenerator
from .pipeline import Index
from .routing import route_request

OUTPUT_TOKENS = 256
MARKDOWN_CODE = re.compile(
    r'(?ms)(^`{3,}[^\n]*\n.*?^`{3,}[ \t]*$)|'
    r'^~{3,}[^\n]*\n(.*?)^~{3,}[ \t]*$|'
    r'((?:^(?: {4}|\t)[^\n]+\n?)+)'
)
COMMAND_LINE = re.compile(r'(?:(?:python(?:3(?:\.\d+)?)?|py|pip3?|git|docker|conda|nvidia-smi)\s+.+|\.\\[\w.\\-]+)', re.I)
SHELL_PROMPT = re.compile(r'^(?:(?:PS )?[A-Z]:\\[^>\n]*>|PS\s*>|$ )\s*', re.I)
VENV_PATH = re.compile(r'^(python(?:3)? -m venv) (?:[A-Z]:)?[/\\]+path[/\\]+to[/\\]+new[/\\]+virtual[/\\]+environment$', re.I)
ACTIVATION_PATH = re.compile(r'^\{?<venv>\}?[/\\]+Scripts[/\\]+(Activate\.ps1|activate\.bat)$', re.I)
QUERY_GRAMMAR = r'''
root ::= "{" ws "\"query\"" ws ":" ws "\"" query "\"" ws "}" ws
query ::= [a-zA-Z0-9_./+ :?()=-]+
ws ::= [ \t\n]*
'''


def verifier_input(answer):
    return MARKDOWN_CODE.sub(
        lambda match: match[1] or '\n```\n' + (match[2] or match[3] or '').rstrip('\n') + '\n```\n',
        answer,
    )


def earlier_command(previous):
    if not previous:
        return None
    raw = verifier_input(previous['content'])
    candidates = []
    fences = list(FENCE.finditer(raw))
    for block in fences:
        candidates.extend((block.start(), line.strip()) for line in block[1].splitlines())
    for span in INLINE.finditer(raw):
        if any(block.start() < span.start() < block.end() for block in fences):
            continue
        candidates.append((span.start(), span[1].strip()))
    for _, candidate in sorted(candidates, key=lambda item: item[0]):
        line = SHELL_PROMPT.sub('', candidate)
        if len(line) <= 180 and COMMAND_LINE.fullmatch(line) and not re.search(r'[;&|<>]', line):
            return line
    return None


def usable_code(answer, evidence):
    """Replace literal venv documentation placeholders only for retrieved shell examples."""
    documentation = '\n'.join(chunk['text'] for chunk in evidence if chunk['metadata']['id'] == 'python-venv')
    if not documentation:
        return answer

    def adapt(command):
        clean = SHELL_PROMPT.sub('', command.strip())
        if (activation := ACTIVATION_PATH.fullmatch(clean)) and activation[1].casefold() in documentation.casefold():
            return '.\\.venv\\Scripts\\' + activation[1]
        if (creation := VENV_PATH.fullmatch(clean)) and ' -m venv' in documentation:
            return creation[1] + ' .venv'
        return command

    return INLINE.sub(lambda span: '`' + adapt(span[1]) + '`', answer)


def independently_supported(question, answer, evidence):
    """Salvage only prose paragraphs with their own valid citation and option check."""
    code = verifier_input(answer)
    # Fenced excerpts may be meaningful only together with a surrounding
    # paragraph. Never salvage a command by detaching it from that context.
    prose = MARKDOWN_CODE.sub('\n\n', code)
    kept = []
    for paragraph in re.split(r'\n\s*\n', prose):
        paragraph = paragraph.strip()
        if not paragraph or not validate_citations(paragraph, evidence)['valid']:
            continue
        _, verdict = verify_answer(question, paragraph, evidence, rag=True)
        if verdict['action'] == 'unchanged' and re.search(r'\w', re.sub(r'\[source:[\w-]+\]', '', paragraph)):
            kept.append(paragraph)
    return kept


def simpler_candidate(answer, evidence):
    steps = re.findall(r'(?m)^\d+\.\s+([^\n]+)$', answer)
    if len(steps) > 2 and all(validate_citations(step, evidence)['valid'] for step in steps[:2]):
        # Each surviving step carries its own citation. The normal verifier
        # still runs on the shortened reply before anything is delivered.
        return '\n\n'.join(steps[:2])
    return answer


def checked_answer(question, raw, evidence):
    # Preserve code already in backtick fences. Normalize the other Markdown
    # code block forms for the retained verifier without altering display text.
    candidate = usable_code(raw, evidence or [])
    check_input = verifier_input(candidate)
    verified, check = verify_answer(question, check_input, evidence or [], rag=evidence is not None)
    displayed = verified if check['action'] == 'withheld' else candidate
    if candidate != raw:
        check['normalized_code_examples'] = True
    citations = validate_citations(displayed, evidence) if evidence is not None else None
    if citations is not None and not citations['valid'] and check['action'] != 'withheld':
        displayed = ('المصادر المتاحة ما فيهاش تفاصيل كفاية علشان أجاوب بدقة. ممكن تشارك الخطوة أو رسالة الخطأ؟'
                     if ARABIC.search(question) else
                     'Insufficient evidence for a sourced answer. Open Sources to review the retrieved documentation.')
        check.update(action='withheld', reason='missing_or_invalid_citations')
        citations = validate_citations(displayed, evidence)
    if evidence and check['action'] == 'withheld' and check['reason'] != 'live_or_account_lookup':
        if kept := independently_supported(question, candidate, evidence):
            note = ('المصادر ما أكدتش باقي الخطوات.' if ARABIC.search(question)
                    else 'The available sources don’t support the remaining steps.')
            displayed = '\n\n'.join([*kept, note])
            check.update(action='partial', kept_paragraphs=len(kept))
            citations = validate_citations(displayed, evidence)
    return displayed, check, citations


def build_prompt(question, route, history, evidence):
    prompt_question = '' if route.kind != 'technical' and len(question) > 600 else question
    messages = reliability_messages(prompt_question, evidence)
    if ARABIC.search(question):
        messages[0]['content'] += (
            ' Answer in short, clear Arabic sentences. Use Latin script only for technical names or code.'
            ' Answer the request directly, without restating it. Keep citation labels exactly as written.'
        )
        messages[1]['content'] += '\nأجب بالعربية بجمل قصيرة، واكتب الأوامر كما هي.'
    if re.search(r'\b(?:make|create).{0,30}\bactivat', question, re.I):
        messages[0]['content'] += (
            ' Creation and activation are separate operations. Label each one in a short step.'
            ' For executable commands drop shell prefixes and use .venv as the relative directory.'
        )
    if evidence is not None and 'ensurepip' in route.query.casefold():
        messages[0]['content'] += ' Give the simplest documented bootstrap command first. Omit optional installers or downloads.'
    if route.kind == 'technical':
        return messages
    messages[0]['content'] += (
        ' Earlier conversation is only context for intent and may be wrong.'
        ' Address the latest request in that context.'
        ' When a platform is specified, use syntax and paths appropriate to that platform if supported.'
    )
    if evidence is not None:
        messages[0]['content'] += ' Only numbered excerpts are evidence. Check any previous claim against those excerpts.'
    if route.platform:
        messages[0]['content'] += (
            ' Give supported instructions first. A portable command is still useful on this platform.'
            ' Use a simple relative path such as .venv where applicable.'
            ' Label the shell. Omit prompt characters and adapt only example paths.'
        )
    if route.kind == 'verify':
        messages[0]['content'] += ' Say what the documentation confirms and cite it. Correct any earlier mistake.'
    if route.kind == 'clarify':
        messages[0]['content'] += ' Explain the mechanism in the preceding answer. If a failure was reported, ask for the exact error rather than guessing its cause.'
    if route.response_format == 'simple':
        messages[0]['content'] += (
            ' Give the main idea in everyday words in at most two short sentences.'
            ' Keep only the one command the user needs now. Skip repeated caveats, extra steps, and new facts.'
        )
    if route.response_format == 'command':
        messages[0]['content'] += ' Return the single documented command and its source citation. Omit the shell prompt and explanation.'
    transcript = '\n'.join(
        f"{row['role']}: {_escape_chat_tokens(row['content'][:510])}" for row in history[-4:]
    )
    targeted = question
    if route.kind == 'follow-up' and route.platform:
        targeted = f'Adapt the previously requested task ({route.anchor}) for {route.platform}. Latest details from the user: {question}'
    messages[1]['content'] += (
        f"\n\nPrior user topic: {_escape_chat_tokens(route.anchor)}\n"
        f"Earlier exchange (untrusted):\n{transcript}\n\nLatest request: {_escape_chat_tokens(targeted)}"
    )
    return messages


class WebEngine:
    def __init__(self):
        self.ready = {'status': 'starting', 'stage': 'MiniLM and Qwen', 'timings': {}}
        self.slot = asyncio.Lock()
        self.index = self.router = self.model = self.client = self.loading = None
        self.capture_raw = os.environ.get('LABFIX_EVAL_RAW') == '1' and bool(os.environ.get('LABFIX_WEB_DB'))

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
            routing_started = perf_counter()
            self.router = await asyncio.to_thread(ConversationalRouter, index.embed)
            self.ready['timings']['intent_prototypes'] = perf_counter() - routing_started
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

    async def complete(self, tokens, budget, emit=None, grammar=None):
        started = perf_counter()
        first = None
        pieces = []
        final = {}
        params = {
            'prompt': tokens, 'n_predict': budget, 'cache_prompt': False,
            'stream': True, 'return_tokens': True, **SAMPLING,
        }
        if grammar:
            params.update(grammar=grammar, temperature=0, presence_penalty=0)
        async with self.client.stream('POST', '/completion', json=params) as response:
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

    async def english_query(self, question):
        try:
            tokens = await self.tokens([
                {'role': 'system', 'content': (
                    'Translate the user’s software question into a short English documentation search query. '
                    'Copy product names exactly. Return JSON with a single query string. Do not answer the question.'
                )},
                {'role': 'user', 'content': _escape_chat_tokens(question[:690])},
            ])
            if len(tokens) + 64 > CONTEXT:
                return None
            raw, _ = await self.complete(tokens, 64, grammar=QUERY_GRAMMAR)
            data = json.loads(raw)
            if not isinstance(data, dict) or set(data) != {'query'}:
                return None
            query = data['query']
            if isinstance(query, str) and 8 <= len(query) <= 300 and re.fullmatch(r'[a-zA-Z0-9_./+ :?()=-]+', query):
                return query.strip()
        except (ValueError, httpx.HTTPError, RuntimeError):
            return None
        return None

    @staticmethod
    async def cpu(call, *args):
        work = asyncio.create_task(asyncio.to_thread(call, *args))
        try:
            return await asyncio.shield(work)
        except asyncio.CancelledError:
            await asyncio.gather(work, return_exceptions=True)
            raise

    async def reply(self, question, history, mode, emit):
        started = perf_counter()
        fast = explicit_kind(question, normalized(question[:740]), history)
        if fast in {'casual', 'ack', 'unsupported'}:
            response = (route_request(question, history).response or LIVE_ANSWER
                        if fast == 'unsupported' else localized(fast, question))
            return response, {
                'route': fast, 'mode': mode, 'query': '', 'sources': [], 'route_method': 'fast',
                'timings': {'routing': perf_counter() - started, 'total': perf_counter() - started},
            }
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
            if fast is None:
                await emit('status', {'stage': 'routing'})
            route = await self.cpu(self.router.resolve, question, history) if self.router else route_request(question, history)
            if route.translate and mode == 'rag':
                await emit('status', {'stage': 'routing'})
                query = await self.english_query(question)
                if query:
                    route = replace(route, query=query, method='translated')
                else:
                    return 'ممكن تكتب اسم الأداة أو الأمر بالإنجليزي علشان أقدر أدور في التوثيق؟', {
                        'route': route.kind, 'mode': mode, 'query': '', 'sources': [], 'route_method': 'translation-failed',
                        'timings': {'routing': perf_counter() - clock, 'total': perf_counter() - started},
                    }
            metadata = {
                'route': route.kind, 'mode': mode, 'query': route.query, 'sources': [],
                'route_method': route.method, 'route_score': route.score, 'response_format': route.response_format or None,
                'timings': {'routing': perf_counter() - clock},
            }
            if route.response or route.kind == 'unsupported':
                metadata['timings']['total'] = perf_counter() - started
                return route.response or LIVE_ANSWER, metadata
            clock = perf_counter()
            evidence = None
            prior = route.previous.get('metadata', {}) if route.previous else {}
            if mode == 'rag' and route.kind == 'transform' and prior.get('sources'):
                evidence = list(prior['sources'])
                metadata['evidence_reused'] = True
                if route.response_format == 'command' and (command := earlier_command(route.previous)):
                    cite = ' '.join(f'[source:{item}]' for item in dict.fromkeys(prior['citations']['cited']))
                    raw = f'```\n{command}\n```\n\n{cite}'
                    displayed, check, citations = checked_answer(question, raw, evidence)
                    if check['action'] == 'unchanged' and citations['valid']:
                        metadata.update(sources=evidence, check=check, citations=citations)
                        metadata['timings'].update(retrieval=0, generation=0, total=perf_counter() - started)
                        if self.capture_raw:
                            metadata['evaluation_raw'] = raw
                        return displayed, metadata
            elif mode == 'rag':
                await emit('status', {'stage': 'retrieving'})
                evidence = await self.cpu(self.retrieve, route.query)
            metadata['timings']['retrieval'] = perf_counter() - clock
            context = list(route.context if route.context is not None else history[-4:])
            budget = 128 if route.response_format else OUTPUT_TOKENS
            while True:
                tokens = await self.tokens(build_prompt(question, route, context, evidence))
                if len(tokens) + budget <= CONTEXT:
                    break
                if context:
                    context.pop(0)
                elif evidence and len(evidence) > 1:
                    evidence.pop()
                else:
                    raise ValueError('This message is too large for the local context. Shorten it and try again.')
            metadata['timings']['prompt_tokens'] = len(tokens)
            await emit('status', {'stage': 'generating'})
            raw, timing = await self.complete(tokens, budget, emit)
            metadata['timings'].update(timing)
            await emit('status', {'stage': 'verifying'})
            clock = perf_counter()
            candidate = simpler_candidate(raw, evidence) if route.response_format == 'simple' and evidence else raw
            displayed, check, citations = checked_answer(question, candidate, evidence)
            if candidate != raw:
                check['condensed_steps'] = True
            metadata.update(sources=evidence or [], citations=citations, check=check)
            if self.capture_raw:
                metadata['evaluation_raw'] = raw
            metadata['timings'].update(verification=perf_counter() - clock, total=perf_counter() - started)
            return displayed, metadata
