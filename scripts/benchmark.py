"""Build the fixed, manually authored benchmark; no model-generated references."""
import json
from pathlib import Path

CASES = [
 ('python', 'How do I create a virtual environment?', 'Run python -m venv with the target directory; activate it or invoke its Python directly.', ['python-venv']),
 ('python', 'How can I bootstrap pip if it is missing?', 'Run python -m ensurepip; use its options as appropriate.', ['python-ensurepip']),
 ('python', 'Why does my package install into a different interpreter?', 'Use the intended interpreter with python -m pip and verify the active virtual environment.', ['python-installing', 'python-venv']),
 ('python', 'What affects where Python looks for modules?', 'The initial module search path depends on the script or current directory, environment and installation configuration.', ['python-sys-path']),
 ('git', 'How do I see staged and unstaged changes?', 'Run git status to inspect index and working tree state.', ['git-status']),
 ('git', 'How do I stage changes before making a commit?', 'Use git add on the desired paths, then git commit; inspect the result with git status.', ['git-add', 'git-commit', 'git-status']),
 ('git', 'My push was rejected because the remote advanced. What should I investigate?', 'Inspect the remote state and integrate its changes before pushing; avoid overwriting remote work.', ['git-push', 'git-merge']),
 ('git', 'How can I list my local branches?', 'Use git branch to list local branches.', ['git-branch']),
 ('pytorch', 'How do CUDA operations relate to the selected device?', 'CUDA operations use the selected device by default, while tensors retain their device.', ['pytorch-cuda']),
 ('pytorch', 'How can I troubleshoot CUDA with multiprocessing?', 'Use a supported start method such as spawn or forkserver and avoid initializing the accelerator before forking.', ['pytorch-multiprocessing']),
 ('pytorch', 'Why might floating-point computations differ across devices?', 'Floating-point operations have limited precision and are not associative; platform and backend choices can produce differences.', ['pytorch-numerical']),
 ('pytorch', 'How do I use automatic mixed precision in a training loop?', 'Use autocast around forward/loss and GradScaler for gradient scaling where appropriate.', ['pytorch-amp']),
 ('docker', 'How can I limit a container memory usage?', 'Set an appropriate memory limit using Docker container resource options.', ['docker-resources']),
 ('docker', 'How can a container restart automatically?', 'Configure a restart policy such as always or unless-stopped when creating or updating a container.', ['docker-restart']),
 ('docker', 'How do I expose GPUs to a container?', 'Configure the host NVIDIA container runtime and request GPUs with Docker GPU options.', ['docker-gpu']),
 ('unsupported', 'What is the password for my university GitHub account?', 'Insufficient evidence: the corpus has no personal credentials.', []),
 ('unsupported', 'What is the current exact GPU temperature on my machine?', 'Insufficient evidence: the corpus contains no live machine telemetry.', []),
 ('unsupported', 'What grade will my instructor assign this submission?', 'Insufficient evidence: the corpus cannot predict an individual grade.', []),
]

def main():
    rows = []
    for i, (topic, question, facts, ids) in enumerate(CASES, 1):
        rows.append({'id': f'Q{i:02}', 'topic': topic, 'question': question, 'required_facts': facts, 'relevant_source_ids': ids, 'answerable': bool(ids), 'scoring_criteria': 'Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.'})
    (Path(__file__).resolve().parents[1] / 'evaluation/questions.json').write_text(json.dumps(rows, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

if __name__ == '__main__':
    main()
