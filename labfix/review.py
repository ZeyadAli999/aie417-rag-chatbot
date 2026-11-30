"""Validate and import reviewer records without modifying raw responses."""
import argparse
import json
from pathlib import Path

from .storage import write_json

REVIEW_TYPES = ('independent_human', 'ai_assisted', 'ai')


def validate_review(review, answerable):
    reviewer = review.get('reviewer')
    if review.get('reviewer_type') not in REVIEW_TYPES or not isinstance(reviewer, str) or not reviewer.strip():
        raise ValueError('Set a reviewer type and reviewer name or pseudonym.')
    for mode in ('rag', 'baseline'):
        scores = review[mode]
        for metric in ('correctness', 'relevance'):
            score = scores.get(metric)
            if type(score) is not int or score not in (0, 1, 2):
                raise ValueError(f'{mode} {metric} must be an integer from 0 to 2.')
        handled = scores.get('unsupported_handled')
        if (answerable and handled is not None) or (not answerable and type(handled) is not bool):
            raise ValueError(f'{mode} unsupported_handled must be null for answerable cases and true/false otherwise.')
    if review.get('evidence_support') not in ('supported', 'partial', 'unsupported', 'not_applicable'):
        raise ValueError('Provide an evidence_support judgment.')
    notes = review.get('evidence_notes')
    if not isinstance(notes, str) or not notes.strip():
        raise ValueError('Explain your evidence-support judgment in evidence_notes.')


def apply_reviews(result, reviews):
    rows = {row['question']['id']: row for row in result['results']}
    for case_id, review in reviews.items():
        if case_id not in rows:
            raise ValueError(f'{case_id} has no saved response.')
        if rows[case_id].get('human_review') is not None:
            raise ValueError(f'{case_id} already has a review. Edit a copy of the result to revise it.')
        validate_review(review, rows[case_id]['question']['answerable'])
    for case_id, review in reviews.items():
        rows[case_id]['human_review'] = review


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('results', type=Path)
    parser.add_argument('reviews', type=Path)
    args = parser.parse_args()
    result = json.loads(args.results.read_text(encoding='utf-8'))
    reviews = json.loads(args.reviews.read_text(encoding='utf-8'))
    apply_reviews(result, reviews)
    write_json(args.results, result)


if __name__ == '__main__':
    main()
