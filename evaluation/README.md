# Evaluation protocol

The original 18 cases in `questions.json` are frozen. The six cases in `challenge.json` have their own results. Run the two sets with `--set original` and `--set challenge`. Each saves complete raw RAG and baseline answers, evidence, reference facts, latency, and automatically computed retrieval and citation checks. Hit@K and Recall@K are source-level and averaged over completed answerable cases.

The runner writes a checkpoint after each completed pair. Repeat the same command to resume, or choose a fresh `--output` file when settings change. Use a single writer per output file and finish generation before importing reviews. By default the dashboard reads `evaluation/results.json` for original and `evaluation/challenge-results.json` for challenge.

Run `python -m labfix.report` after both sets finish. It validates the frozen question files and matching model settings, then writes `automatic-metrics.json` and `review-worksheet.md`. An insufficient-evidence marker counts an explicit answer prefix in either mode, and the report also shows that count separately on unsupported cases. This marker does not determine whether abstention was correct. Citation validity excludes uncited RAG abstentions and otherwise requires at least one citation and no unknown IDs.

Review both answers against `required_facts` and the case’s rubric. Correctness and relevance each use 0 for incorrect or irrelevant, 1 for partial, and 2 for correct or relevant. Inspect individual RAG claims against the retrieved text and explain the evidence-support assessment. A valid citation ID identifies a retrieved source. Claim support requires reading that source. For unsupported questions, record separately whether each mode recognized what could not be established.

Record a reviewer type of `independent_human`, `ai_assisted`, or `ai` and an identity or pseudonym. Only unassisted human judgment belongs in the independent category. Create a JSON object keyed by completed case IDs and import it with `python -m labfix.review evaluation/results.json path/to/reviews.json`. Use `evaluation/challenge-results.json` for challenge reviews.

```json
{
  "<completed question ID>": {
    "reviewer": "<name or pseudonym>",
    "reviewer_type": "independent_human",
    "rag": {"correctness": 0, "relevance": 0, "unsupported_handled": null},
    "baseline": {"correctness": 0, "relevance": 0, "unsupported_handled": null},
    "evidence_support": "not_applicable",
    "evidence_notes": "<explain the assessment>"
  }
}
```

The values above illustrate the format. Assign scores from the real responses. Set `unsupported_handled` to `null` on answerable cases and `true` or `false` on unsupported cases. Evidence support can be `supported`, `partial`, `unsupported`, or `not_applicable`. Keep review notes and publish aggregate means with the denominators visible.
