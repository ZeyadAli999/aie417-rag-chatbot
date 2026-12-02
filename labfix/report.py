"""Export automatic benchmark metrics and an unscored review worksheet."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import mean, median

from .config import ROOT
from .evaluation import BENCHMARK_FILES, SETS, result_path
from .review import apply_reviews
from .storage import atomic_write, write_json


def summarize(result):
    rows = result['results']
    judged = [row['retrieval_metrics'] for row in rows if row['retrieval_metrics']['hit'] is not None]
    citation_checks = [
        row['rag']['citations'] for row in rows
        if row['rag'].get('citations') and (not row['rag']['insufficient']
           or row['rag']['citations']['cited'] or row['rag']['citations'].get('malformed'))
    ]
    unsupported = [row for row in rows if not row['question']['answerable']]
    substantive_proxy = [row for row in rows if not row['rag']['insufficient'] and row['rag']['answer'].strip()]
    modes = {}
    for mode in ('rag', 'baseline'):
        modes[mode] = {
            'insufficient_marker_count': sum(row[mode]['insufficient'] for row in rows),
            'unsupported_insufficient_marker_count': sum(row[mode]['insufficient'] for row in unsupported),
            'median_retrieval_seconds': median(row[mode]['retrieval_seconds'] for row in rows),
            'median_generation_seconds': median(row[mode]['generation_seconds'] for row in rows),
            'median_generated_tokens': median(row[mode]['generated_tokens'] for row in rows),
            'output_token_limit_count': sum(
                row[mode]['generated_tokens'] >= result['settings']['max_new_tokens'] for row in rows
            ),
        }
        if all('truncated' in row[mode] for row in rows):
            modes[mode].update(
                truncated_count=sum(row[mode]['truncated'] for row in rows),
                median_prompt_processing_seconds=median(row[mode]['prompt_processing_seconds'] for row in rows),
                median_decode_tokens_per_second=median(row[mode]['tokens_per_second'] for row in rows),
            )
        if all('verification' in row[mode] for row in rows):
            modes[mode].update(
                median_verification_seconds=median(row[mode]['verification_seconds'] for row in rows),
                median_total_seconds=median(row[mode]['total_seconds'] for row in rows),
                verification_withheld_count=sum(row[mode]['verification']['action'] == 'withheld' for row in rows),
                raw_insufficient_marker_count=sum(row[mode]['raw_insufficient'] for row in rows),
            )
    return {
        'cases': len(rows), 'responses': 2 * len(rows), 'answerable_cases': len(judged),
        'unsupported_cases': len(unsupported), 'k': result['settings']['k'],
        'hit_at_k': mean(item['hit'] for item in judged) if judged else None,
        'recall_at_k': mean(item['recall'] for item in judged) if judged else None,
        'valid_rag_citation_ids': sum(check['valid'] for check in citation_checks),
        'rag_citation_eligible_cases': len(citation_checks),
        'invalid_id_cases': sum(bool(check['invalid']) for check in citation_checks),
        'rag_syntax_valid_cases': sum(check.get('syntax_valid', bool(check['cited'])) for check in citation_checks),
        'rag_in_context_id_cases': sum(check.get('ids_in_context', bool(check['cited']) and not check['invalid'])
                                       for check in citation_checks),
        'answerable_nonabstaining_nonempty': sum(row['question']['answerable'] for row in substantive_proxy),
        'nonabstaining_nonempty_rag_cases': len(substantive_proxy),
        'valid_id_nonabstaining_nonempty_rag_cases': sum(
            bool((row['rag'].get('citations') or {}).get('valid')) for row in substantive_proxy
        ),
        'modes': modes,
        'independent_reviewed_cases': sum(
            (row.get('human_review') or {}).get('reviewer_type') == 'independent_human' for row in rows
        ),
        'ai_reviewed_cases': sum(
            (row.get('human_review') or {}).get('reviewer_type') in {'ai', 'ai_assisted'} for row in rows
        ),
    }


def _text_block(text):
    longest = max((len(run) for run in re.findall(r'`+', text)), default=0)
    fence = '`' * max(3, longest + 1)
    display = '\n'.join(line.rstrip() for line in text.split('\n'))
    return f'{fence}text\n{display}\n{fence}'


def worksheet(results):
    parts = [
        '# LabFix AI answer review worksheet',
        'Read the reference facts and the exact retrieved chunks before scoring. '
        'Use 0 for incorrect or irrelevant, 1 for partial, and 2 for correct or relevant. '
        'Record a reviewer name or pseudonym and reviewer type before importing scores. '
        'The blanks indicate that independent human review is pending.',
    ]
    for set_name, result in results.items():
        parts.append(f'## {set_name.capitalize()} benchmark')
        for row in result['results']:
            question = row['question']
            parts.extend([
                f"### {question['id']} · {question['question']}",
                f"**Corpus coverage** · {'Answerable' if question['answerable'] else 'Unsupported'}",
                f"**Reference facts** · {question['required_facts']}",
                f"**Scoring criteria** · {question['scoring_criteria']}",
                "**Relevant source IDs** · " + (', '.join(question['relevant_source_ids']) or 'None'),
            ])
            for mode, heading in (('rag', 'RAG'), ('baseline', 'Baseline')):
                answer = row[mode]
                parts.extend([f'#### {heading} answer', _text_block(answer['answer'])])
                if answer.get('verification', {}).get('action') == 'withheld':
                    parts.extend([f"Check · {answer['verification']['reason']}",
                                  'Original model output', _text_block(answer['raw_answer'])])
            if review := row.get('human_review'):
                parts.extend([
                    f"**Recorded reviewer** · {review['reviewer']} ({review['reviewer_type']})",
                    f"**Correctness / relevance** · RAG {review['rag']['correctness']}/{review['rag']['relevance']}; "
                    f"baseline {review['baseline']['correctness']}/{review['baseline']['relevance']}.",
                    f"**Evidence support** · {review['evidence_support']}. {review['evidence_notes']}",
                ])
            parts.append('#### Retrieved evidence')
            for chunk in row['rag']['evidence']:
                meta = chunk['metadata']
                parts.extend([
                    f"{chunk['rank']}. [{meta['title']}]({meta['url']}) · {meta['id']} · cosine {chunk['similarity']:.4f}",
                    _text_block(chunk['text']),
                ])
            parts.append(
                '| Reviewer input | RAG | Baseline |\n| --- | --- | --- |\n'
                '| Correctness (0–2) | | |\n| Relevance (0–2) | | |\n'
                '| Unsupported handled (yes/no or N/A) | | |\n\n'
                '**Evidence support and notes** ____________________\n\n'
                '**Reviewer and type** ____________________'
            )
    return '\n\n'.join(parts) + '\n'


def load_completed(set_name, path):
    frozen = (ROOT / 'evaluation' / BENCHMARK_FILES[set_name]).read_bytes()
    lf = frozen.replace(b'\r\n', b'\n')
    checkout_hashes = {sha256(lf).hexdigest(), sha256(lf.replace(b'\n', b'\r\n')).hexdigest()}
    result = json.loads(path.read_text(encoding='utf-8'))
    settings = result['settings']
    if (
        settings['set'] != set_name
        or settings['benchmark_sha256'] not in checkout_hashes
        or [row['question'] for row in result['results']] != json.loads(frozen)
    ):
        raise ValueError(f'The {set_name} results do not match the complete frozen benchmark.')
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--original', type=Path, default=result_path('original'))
    parser.add_argument('--challenge', type=Path, default=result_path('challenge'))
    parser.add_argument('--regression', type=Path)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'evaluation')
    args = parser.parse_args()
    results = {name: load_completed(name, getattr(args, name)) for name in SETS}
    if args.regression:
        results['regression'] = load_completed('regression', args.regression)
    for name, result in results.items():
        path = getattr(args, name)
        reviews = path.with_name(f'{path.stem}-reviews.json')
        if reviews.exists():
            apply_reviews(result, json.loads(reviews.read_text(encoding='utf-8')))
    settings = [result['settings'] for result in results.values()]
    if any(item.get('experiment') for item in settings) and args.output_dir.resolve() == (ROOT / 'evaluation').resolve():
        parser.error('Use a separate --output-dir for an improved experiment.')
    comparison_keys = {'embedding_revision', 'generation_revision', 'embedding_device', 'generation_device',
                       'precision', 'k', 'max_new_tokens', 'do_sample', 'index_fingerprint', 'thread_limits'}
    comparison_keys.update(('runtime', 'prompt_profile', 'backend', 'prompt_builder_sha256', 'verifier_sha256'))
    if any(settings[0].get(key) != other.get(key) for other in settings[1:] for key in comparison_keys):
        raise ValueError('Benchmark runtime settings differ.')
    summary = {name: summarize(result) for name, result in results.items()}
    write_json(args.output_dir / 'automatic-metrics.json', summary)
    text = worksheet(results)
    atomic_write(args.output_dir / 'review-worksheet.md', lambda output: output.write(text.encode('utf-8')))
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
