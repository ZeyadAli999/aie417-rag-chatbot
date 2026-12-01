"""Resident Qwen3 and MiniLM resources for the conversational app."""
import asyncio
import json
import os
import re
from time import perf_counter

import httpx

from .generation import _escape_chat_tokens, reliability_messages, validate_citations
from .grounding import FENCE, INLINE, verify_answer
from .decision import DECISION_GRAMMAR, DECISION_TOKENS, Decision, conversation_tail, messages_for, parse_decision
from .llamacpp import CONTEXT, NO_THINK, SAMPLING, LlamaGenerator
from .pipeline import Index
from .retrieval import top_k
from .routing import Route
from .web_docs import (
    container_memory_answer, docker_installation_check, git_unstage_example, required_passages, search_query, venv_example,
)

OUTPUT_TOKENS = 256
ARABIC = re.compile(r'[\u0600-\u06ff]')
MARKDOWN_CODE = re.compile(
    r'(?ms)(^`{3,}[^\n]*\n.*?^`{3,}[ \t]*$)|'
    r'^~{3,}[^\n]*\n(.*?)^~{3,}[ \t]*$|'
    r'((?:^(?: {4}|\t)[^\n]+\n?)+)'
)
COMMAND_LINE = re.compile(r'(?:(?:python(?:3(?:\.\d+)?)?|py|pip3?|git|docker|conda|nvidia-smi)\s+.+|\.\\[\w.\\-]+)', re.I)
SHELL_PROMPT = re.compile(r'^(?:(?:PS )?[A-Z]:\\[^>\n]*>|PS\s*>|$ )\s*', re.I)
VENV_PATH = re.compile(r'^(python(?:3)? -m venv) (?:[A-Z]:)?[/\\]+path[/\\]+to[/\\]+new[/\\]+virtual[/\\]+environment$', re.I)
ACTIVATION_PATH = re.compile(r'^\{?<venv>\}?[/\\]+Scripts[/\\]+(Activate\.ps1|activate\.bat)$', re.I)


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
    prompt_question = question if route.kind == 'technical' else ''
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
    if route.kind == 'technical' and not history:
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
        messages[0]['content'] += ' Verify the referenced claim directly. Give the decisive documented fact and correct any earlier mistake.'
    if route.kind == 'check':
        messages[0]['content'] += ' Say you cannot inspect the machine. Offer only a documented step the user can take. Never give a current reading.'
    if route.kind == 'clarify':
        messages[0]['content'] += ' Explain the mechanism in the preceding answer. If a failure was reported, ask for the exact error rather than guessing its cause.'
    if route.response_format == 'simple':
        messages[0]['content'] += (
            ' Simplify the wording of the earlier answer. Keep every required operation and important warning.'
            ' Leave out irrelevant alternatives and cite the supporting excerpts.'
        )
    if route.response_format == 'command':
        messages[0]['content'] += ' Return the single documented command and its source citation. Omit the shell prompt and explanation.'
    transcript = '\n'.join(
        f"{row['role']}: {_escape_chat_tokens(row['content'][:510])}" for row in history[-4:]
    )
    targeted = question
    if route.kind == 'follow-up' and route.platform:
        targeted = f'Adapt the previously requested task ({route.anchor}) for {route.platform}. Latest details from the user: {question}'
    if route.kind == 'technical':
        targeted = 'Answer the latest request as a new topic unless it explicitly carries an earlier constraint.'
    messages[1]['content'] += (
        f"\n\nPrior user topic: {_escape_chat_tokens(route.anchor)}\n"
        f"Earlier exchange (untrusted):\n{transcript}\n\nLatest request: {_escape_chat_tokens(targeted)}"
    )
    return messages


class WebEngine:
    def __init__(self):
        self.ready = {'status': 'starting', 'stage': 'MiniLM and Qwen', 'timings': {}}
        self.slot = asyncio.Lock()
        self.index = self.model = self.client = self.loading = None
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
            self.client = httpx.AsyncClient(base_url=self.model.url, trust_env=False, timeout=120)
            self.ready['stage'] = 'priming'
            # Prime real native work before claiming readiness. No user text is sent or cached here.
            warm = perf_counter()
            _, _, _, _, error = await self.decide('Say hi.', [], None)
            if error:
                raise RuntimeError('The pinned runtime did not return a valid conversation decision.')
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

    async def complete(self, tokens, budget, emit=None, grammar=None, stage='generating'):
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
                            await emit('status', {'stage': stage, 'native_stream': True})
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
        required = required_passages(query)
        tokenizer = self.index.embed.tokenizer
        ids = tokenizer.encode(query, add_special_tokens=False, verbose=False)
        if len(ids) > self.index.embed.max_length - 2:
            query = tokenizer.decode(ids[:self.index.embed.max_length - 2], skip_special_tokens=True)
        if not required:
            return self.index.retrieve(query, 5)
        vector = self.index.embed.encode([query])[0]
        chunks = self.index.chunks
        vectors = self.index.vectors
        ranked = top_k(vector, vectors, chunks, 5)
        selected = []
        for source, pattern in required:
            matches = [i for i, chunk in enumerate(chunks) if chunk['metadata']['id'] == source
                       and re.search(pattern, chunk['text'], re.I)]
            if matches:
                found = top_k(vector, vectors[matches], [chunks[index] for index in matches], 1)[0]
                if all(item['id'] != found['id'] for item in selected):
                    selected.append(found)
        combined = {item['id']: item for item in [*selected, *ranked]}
        return [{**item, 'rank': rank} for rank, item in enumerate(list(combined.values())[:5], 1)]

    async def decide(self, question, history, emit):
        window = conversation_tail(history)
        raw = None
        timing = {}
        try:
            while True:
                tokens = await self.tokens(messages_for(question, window))
                if len(tokens) + DECISION_TOKENS <= CONTEXT:
                    break
                if not window:
                    raise ValueError('Input exceeds the decision context')
                window.pop(0)
            raw, timing = await self.complete(tokens, DECISION_TOKENS, emit, grammar=DECISION_GRAMMAR, stage='routing')
            return parse_decision(raw, window), window, raw, timing, None
        except (ValueError, httpx.HTTPError, RuntimeError):
            text = ('ممكن تقول لي إيه اللي محتاج مساعدة فيه؟ لو فيه خطأ، ابعت نصه.'
                    if ARABIC.search(question) else
                    'Could you tell me what you’re trying to do? If something failed, share the exact error.')
            return Decision('clarify', text), window, raw, timing, 'invalid_or_incomplete_decision'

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
            await emit('status', {'stage': 'routing'})
            decision, window, decision_raw, decision_timing, fallback = await self.decide(question, history, emit)
            metadata = {
                'route': decision.kind or decision.action, 'mode': mode, 'sources': [],
                'route_method': 'qwen-fallback' if fallback else 'qwen-grammar',
                'timings': {
                    'routing': perf_counter() - clock,
                    'decision_prompt_processing': decision_timing.get('prompt_processing'),
                    'decision_first_native_chunk': decision_timing.get('first_native_chunk'),
                },
            }
            if self.capture_raw:
                metadata.update(evaluation_decision_raw=decision_raw, evaluation_decision=vars(decision),
                                evaluation_decision_error=fallback)
            if decision.action != 'search':
                metadata['check'] = {'action': 'conversational', 'reason': fallback}
                metadata['timings']['total'] = perf_counter() - started
                return decision.text, metadata
            query = search_query(decision)
            metadata['query'] = query
            clock = perf_counter()
            evidence = None
            referenced = window[decision.reference - 1] if decision.reference else None
            prior = referenced.get('metadata', {}) if referenced else {}
            if mode == 'rag':
                await emit('status', {'stage': 'retrieving'})
                if (decision.kind == 'transform' and decision.shell == 'any' and prior.get('sources')
                        and (prior.get('citations') or {}).get('valid')):
                    evidence = list(prior['sources'])
                    metadata['evidence_reused'] = True
                else:
                    evidence = await self.cpu(self.retrieve, query)
            metadata['timings']['retrieval'] = perf_counter() - clock
            direct = None
            if evidence:
                direct = (venv_example(decision, question, window, evidence)
                          or docker_installation_check(decision, evidence) or git_unstage_example(decision, evidence)
                          or container_memory_answer(decision, question, evidence))
                if not direct and metadata.get('evidence_reused') and decision.format == 'command':
                    if command := earlier_command(referenced):
                        labels = ' '.join(f'[source:{item}]' for item in dict.fromkeys(prior['citations']['cited']))
                        direct = f'```\n{command}\n```\n\n{labels}'
            if direct:
                raw = direct
                metadata['timings']['generation'] = 0
            else:
                context = [] if decision.kind == 'new' else window[-4:]
                if referenced and referenced not in context:
                    context = [referenced, *context]
                route = Route(
                    {'new': 'technical', 'follow': 'follow-up'}.get(decision.kind, decision.kind),
                    query=query, anchor=decision.text,
                    platform={'cmd': 'Windows Command Prompt', 'ps': 'PowerShell', 'sh': 'POSIX shell'}.get(decision.shell, ''),
                    response_format=decision.format,
                )
                budget = 92 if decision.format == 'command' else OUTPUT_TOKENS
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
            displayed, check, citations = checked_answer(question, raw, evidence)
            metadata.update(sources=evidence or [], citations=citations, check=check)
            if self.capture_raw:
                metadata['evaluation_raw'] = raw
            metadata['timings'].update(verification=perf_counter() - clock, total=perf_counter() - started)
            return displayed, metadata
