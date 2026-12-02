import os
from collections import Counter

import streamlit as st

from labfix.config import GENERATION_MODEL, MAX_NEW_TOKENS
from labfix.generation import PROMPT_BUILDERS
from labfix.grounding import CAPABILITY
from labfix.dashboard import evaluation_view, answer_card
from labfix.documents import load_documents
from labfix.pipeline import Pipeline, index_statistics

EXAMPLES = (
    'Why does pip install into a different Python?',
    'Why was my Git push rejected?',
    'How can I limit a Docker container’s memory?',
)


@st.cache_resource
def get_pipeline(embedding_device, generation_device, precision, max_new_tokens, backend, profile):
    return Pipeline(embedding_device, generation_device, precision, max_new_tokens, backend, profile)


def configured_generation():
    backend = os.getenv('LABFIX_BACKEND', 'qwen3')
    profile = os.getenv('LABFIX_PROMPT', 'reliability-v1' if backend == 'qwen3' else 'historical')
    if backend not in {'qwen25', 'qwen3'} or profile not in PROMPT_BUILDERS:
        raise ValueError('Unknown LABFIX_BACKEND or LABFIX_PROMPT.')
    budget = int(os.getenv('LABFIX_MAX_NEW_TOKENS', str(MAX_NEW_TOKENS)))
    if not 1 <= budget <= MAX_NEW_TOKENS:
        raise ValueError(f'LABFIX_MAX_NEW_TOKENS must be between 1 and {MAX_NEW_TOKENS}.')
    if backend == 'qwen3':
        from labfix.llamacpp import settings
        runtime = settings()
        device = 'CPU' if not runtime['gpu_layers'] else f"{runtime['device']} · {runtime['gpu_layers']} GPU layers"
        caption = (f"{runtime['model']} · llama.cpp {runtime['release']} · Q4_K_M · {device}"
                   f" · {runtime['context']} context · non-thinking · seed {runtime['sampling']['seed']}")
    else:
        device = os.getenv('LABFIX_GENERATION_DEVICE', os.getenv('LABFIX_DEVICE', 'cpu'))
        caption = f"{GENERATION_MODEL} · Transformers · {device} · {os.getenv('LABFIX_GENERATION_PRECISION', 'float32')}"
    return backend, profile, budget, f'{caption} · {budget} output tokens'


def show_turn(turn):
    with st.chat_message('user'):
        st.text(turn['question'])
    with st.chat_message('assistant'):
        if turn.get('rag') and turn.get('baseline'):
            grounded, baseline = st.columns(2)
            with grounded:
                answer_card('RAG · with sources', turn['rag'], turn.get('generation_limit'))
            with baseline:
                answer_card('Baseline · without retrieved documentation', turn['baseline'], turn.get('generation_limit'))
        elif turn.get('rag'):
            answer_card('RAG · with sources', turn['rag'], turn.get('generation_limit'))
        if turn.get('error'):
            st.error(turn['error'])


def assistant():
    st.header('Troubleshoot a development issue')
    st.caption(CAPABILITY)
    try:
        backend, profile, max_new_tokens, model_label = configured_generation()
    except ValueError as error:
        st.error(str(error))
        return
    st.caption(model_label)
    compare = st.sidebar.toggle('Compare with baseline')
    k = st.sidebar.slider('Evidence chunks', 1, 15, 5)
    history = st.session_state.setdefault('labfix_history', [])
    example = None
    if not history:
        st.subheader('Try an example')
        for label, column in zip(EXAMPLES, st.columns(len(EXAMPLES))):
            if column.button(label, width='stretch'):
                example = label
    for turn in history:
        show_turn(turn)
    question = st.chat_input('Describe an error or ask a question', max_chars=2000) or example
    if not question or not question.strip():
        return
    turn = {'question': question.strip()}
    history.append(turn)
    with st.spinner('Preparing evidence and generating an answer…'):
        try:
            turn['generation_limit'] = max_new_tokens
            pipeline = get_pipeline(
                os.getenv('LABFIX_EMBEDDING_DEVICE', 'cpu'),
                os.getenv('LABFIX_GENERATION_DEVICE', os.getenv('LABFIX_DEVICE', 'cpu')),
                os.getenv('LABFIX_GENERATION_PRECISION', 'float32'),
                max_new_tokens,
                backend, profile,
            )
            turn['rag'] = pipeline.answer(turn['question'], k=k)
            if compare:
                turn['baseline'] = pipeline.answer(turn['question'], rag=False)
        except (OSError, RuntimeError, ValueError) as error:
            turn['error'] = str(error)
    st.rerun()


def library():
    st.header('Knowledge Library')
    try:
        documents = load_documents()
    except (OSError, ValueError) as error:
        st.error(str(error))
        return
    topic_counts = Counter(meta['topic'] for meta, _ in documents)
    stats = index_statistics(documents)
    columns = st.columns(3)
    columns[0].metric('Verified source documents', len(documents))
    columns[1].metric('Topics', len(topic_counts))
    columns[2].metric('Indexed chunks', stats['chunks'] if stats else 'Pending')
    if stats:
        st.caption(f"{stats['dimensions']} embedding dimensions · Largest chunk {stats['max_chunk_tokens']} tokens")
    else:
        st.caption('Chunk statistics appear after the pinned model builds a valid index.')
    search, filter_box = st.columns([2, 1])
    query = search.text_input('Search titles, IDs, or document text').strip().casefold()
    topic = filter_box.selectbox('Topic', ['All topics', *sorted(topic_counts)])
    filtered = [
        (meta, content) for meta, content in documents
        if (topic == 'All topics' or meta['topic'] == topic)
        and (not query or query in f"{meta['title']} {meta['id']} {content}".casefold())
    ]
    document_label = 'document' if len(filtered) == 1 else 'documents'
    st.caption(f'{len(filtered)} matching {document_label}')
    for meta, content in filtered:
        with st.container(border=True):
            st.subheader(meta['title'])
            st.caption(f"{meta['topic']} · {meta['id']} · {meta['license']}")
            st.caption(f"Revision {meta['revision']}")
            st.link_button('Open upstream source', meta['url'])
            with st.expander('Preview'):
                st.text(content[:950] + ('…' if len(content) > 950 else ''))


def main():
    st.set_page_config(page_title='LabFix AI', layout='wide')
    st.sidebar.title('LabFix AI')
    st.sidebar.caption('Development environment troubleshooting')
    view = st.sidebar.radio('View', ['Assistant', 'Knowledge Library', 'Evaluation'])
    {'Assistant': assistant, 'Knowledge Library': library, 'Evaluation': evaluation_view}[view]()


main()
