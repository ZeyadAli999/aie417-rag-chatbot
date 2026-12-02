import json
from statistics import mean, median

import streamlit as st

from .evaluation import result_path
from .config import ROOT
from .review import REVIEW_TYPES, apply_reviews

REVIEW_LABELS = {'independent_human': 'Independent human', 'ai_assisted': 'AI-assisted', 'ai': 'AI-only'}


def answer_card(title, response, generation_limit=None):
    with st.container(border=True):
        st.markdown(f'**{title}**')
        withheld = response.get('verification', {}).get('action') == 'withheld'
        if response.get('insufficient') and not withheld:
            st.info('The model reported insufficient evidence.')
        citations = response.get('citations')
        if citations and not citations['valid'] and (not response.get('insufficient') or citations.get('invalid') or citations.get('malformed')):
            st.warning('The response did not pass citation ID validation. Check the evidence before using it.')
        elif citations and citations['valid']:
            st.caption('Citation syntax and IDs verified against retrieved sources. Claim support requires review.')
        st.markdown(response['answer'] or '*The model returned an empty response.*')
        if withheld:
            st.caption('The deterministic grounding check withheld the generated text.')
        if generation_limit and response.get('generated_tokens', 0) >= generation_limit:
            st.caption(f'Output reached the {generation_limit}-token limit.')
        timing = f"Retrieval {response['retrieval_seconds']:.3f} s · Generation {response['generation_seconds']:.3f} s"
        if 'verification_seconds' in response:
            timing += f" · Verification {response['verification_seconds']:.4f} s · Total {response['total_seconds']:.3f} s"
        st.caption(timing)
        evidence = response.get('evidence', [])
        if evidence:
            with st.expander(f'Retrieved evidence ({len(evidence)} chunks)'):
                for chunk in evidence:
                    source = chunk['metadata']
                    st.markdown(f"**[{source['title']}]({source['url']})**")
                    st.caption(f"Rank {chunk['rank']} · {source['id']} · Cosine similarity {chunk['similarity']:.3f}")
                    st.text(chunk['text'])


def _measured(rows, k):
    metrics = [row['retrieval_metrics'] for row in rows if row['retrieval_metrics']['hit'] is not None]
    cols = st.columns(3)
    for column, label, key in zip(cols, (f'Hit@{k}', f'Recall@{k}'), ('hit', 'recall')):
        column.metric(label, f"{mean(item[key] for item in metrics):.1%}" if metrics else 'Pending')
    citation_checks = [
        row['rag']['citations'] for row in rows
        if row['rag'].get('citations') and (not row['rag'].get('insufficient')
           or row['rag']['citations'].get('cited') or row['rag']['citations'].get('malformed'))
    ]
    valid = sum(check['valid'] for check in citation_checks)
    cols[2].metric('Valid RAG citation IDs', f'{valid}/{len(citation_checks)}' if citation_checks else 'No eligible answers')
    st.caption(f'{len(metrics)} completed answerable cases contribute to retrieval scores. Uncited RAG abstentions are excluded from citation checks.')
    st.markdown('**Latency and reported insufficiency**')
    timing = []
    for mode, label in (('rag', 'RAG'), ('baseline', 'Baseline')):
        entry = {
            'Mode': label,
            'Median retrieval (s)': round(median(row[mode]['retrieval_seconds'] for row in rows), 3),
            'Median generation (s)': round(median(row[mode]['generation_seconds'] for row in rows), 3),
            'Insufficient-evidence marker': f"{sum(bool(row[mode].get('insufficient')) for row in rows)}/{len(rows)}",
        }
        if all('verification_seconds' in row[mode] for row in rows):
            entry['Median verify (ms)'] = round(1000 * median(row[mode]['verification_seconds'] for row in rows), 3)
            entry['Median total (s)'] = round(median(row[mode]['total_seconds'] for row in rows), 3)
        timing.append(entry)
    st.table(timing)
    st.caption('The marker counts displayed responses with an explicit insufficiency opener. Reviewers judge whether the handling was appropriate.')


def _reviewed(rows):
    st.subheader('Answer quality review')
    reviews = [row['human_review'] for row in rows if row.get('human_review')]
    independent = sum(review['reviewer_type'] == 'independent_human' for review in reviews)
    st.caption(f'{len(rows) - independent} completed cases awaiting independent human review.')
    if not reviews:
        st.info('Correctness, relevance, evidence support, and unsupported-question handling are pending review.')
        return
    for kind in REVIEW_TYPES:
        group = [review for review in reviews if review.get('reviewer_type') == kind]
        if not group:
            continue
        st.markdown(f"**{REVIEW_LABELS[kind]} · {len(group)} cases**")
        summary = []
        for mode in ('rag', 'baseline'):
            unsupported = [review[mode]['unsupported_handled'] for review in group if review[mode]['unsupported_handled'] is not None]
            summary.append({
                'Mode': mode.upper() if mode == 'rag' else 'Baseline',
                'Correctness (0–2)': round(mean(review[mode]['correctness'] for review in group), 2),
                'Relevance (0–2)': round(mean(review[mode]['relevance'] for review in group), 2),
                'Unsupported cases handled': f'{sum(unsupported)}/{len(unsupported)}' if unsupported else 'No cases reviewed',
            })
        st.table(summary)
        supported = [review['evidence_support'] for review in group if review['evidence_support'] != 'not_applicable']
        if supported:
            st.caption(f"RAG evidence support · {supported.count('supported')} supported · {supported.count('partial')} partial · {supported.count('unsupported')} unsupported")


def completed_experiments():
    root = ROOT / 'evaluation' / 'experiments'
    return sorted({path.parent.name for path in root.glob('*/results.json')})


def evaluation_view():
    st.header('Evaluation')
    historical = 'TASK-007 initial'
    experiments = completed_experiments()
    selected = st.selectbox('Experiment', [historical, *experiments], index=len(experiments))
    sets = ['Original', 'Challenge']
    if selected != historical and result_path('regression', selected).exists():
        sets.append('Regression')
    benchmark = st.segmented_control('Benchmark', sets, default='Original', required=True)
    path = result_path(benchmark.lower()) if selected == historical else result_path(benchmark.lower(), selected)
    if not path.exists():
        st.info(f'No saved results for the {benchmark.lower()} benchmark. Results appear here as real cases complete.')
        return
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        rows = data['results']
        k = data['settings']['k']
        reviews = path.with_name(f'{path.stem}-reviews.json')
        if reviews.exists():
            apply_reviews(data, json.loads(reviews.read_text(encoding='utf-8')))
    except (OSError, ValueError, TypeError, KeyError) as error:
        st.error(f'Could not read saved evaluation results. {error}')
        return
    st.caption(f"{len(rows)}/{data.get('total_cases', len(rows))} cases completed")
    if model := data['settings'].get('generation_model'):
        settings = data['settings']
        runtime = settings.get('runtime', {})
        st.caption(f"{model} · {settings.get('precision', '')} · {settings.get('generation_device', '')}"
                   f" · {settings.get('max_new_tokens', '')} output tokens"
                   + (f" · llama.cpp {runtime['release']}" if runtime else ''))
    if not rows:
        st.info('The runner has yet to save a completed case.')
        return
    _measured(rows, k)
    st.caption('Automatic citation counts describe syntax and membership only. The scores below come from labeled reviewers.')
    _reviewed(rows)
    st.subheader('Per-question results')
    for row in rows:
        question = row['question']
        with st.expander(f"{question['id']} · {question['question']}"):
            st.caption('Answerable' if question['answerable'] else 'Unsupported by corpus')
            st.markdown(f"**Required facts** · {question['required_facts']}")
            review = row.get('human_review')
            if review:
                st.caption(f"{REVIEW_LABELS[review['reviewer_type']]} · {review['reviewer']}")
                st.write(f"Evidence support · {review['evidence_support']}")
                st.text(review['evidence_notes'])
            else:
                st.caption('Review pending')
            rag, baseline = st.columns(2)
            for column, mode, label in ((rag, 'rag', 'RAG'), (baseline, 'baseline', 'Baseline')):
                with column:
                    if review:
                        scores = review[mode]
                        st.caption(f"Correctness {scores['correctness']}/2 · Relevance {scores['relevance']}/2")
                        if scores['unsupported_handled'] is not None:
                            st.caption('Unsupported question recognized' if scores['unsupported_handled'] else 'Unsupported question missed')
                    answer_card(label, row[mode], data['settings'].get('max_new_tokens'))
