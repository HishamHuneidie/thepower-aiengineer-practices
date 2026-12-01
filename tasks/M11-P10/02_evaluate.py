"""
Evaluate the chatbot on the reserved test questions.

The threshold is calculated only with assess/validation_questions.json.
The questions in assess/test_questions.json are never used to choose it.
"""

# imports


import importlib
import json
from pathlib import Path
from tabulate import tabulate
from colorize import colorize
from database import search
from reranking import reranking, assess, calculate_threshold
import reranking as reranking_module


rag = importlib.import_module('01_rag')


# configs


BASE = Path(__file__).resolve().parent
TEST_FILE = BASE / 'assess' / 'test_questions.json'
RESULTS_FILE = BASE / 'assess' / 'test_results.json'


def load_test_questions() -> list[dict]:
    with open(TEST_FILE, encoding='utf-8') as file:
        return json.load(file)['test']


def evaluate() -> None:
    conn = rag.conn

    # 1. Threshold: validation set only
    threshold = calculate_threshold(conn)
    reranking_module.threshold = threshold
    print()
    print(colorize(f'Threshold (validation set): {threshold:.4f}', 'yellow'))
    print()

    # 2. Test set: threshold fixed, never recalculated
    questions = load_test_questions()
    results = []

    for index, item in enumerate(questions, start=1):
        question, has_answer = item['question'], item['has_answer']

        rows = search(conn, question, True)
        ranked = reranking(rows)
        accepted = assess(conn, ranked)
        answered = bool(accepted)
        response = rag.respond(accepted, question) if answered else rag.REJECTION
        is_correct = answered == has_answer

        status = colorize('OK', 'green') if is_correct else colorize('FAIL', 'red')
        print(colorize(f'[{index}/{len(questions)}] {question}', 'purple'))
        print(f'Expected: {"answer" if has_answer else "reject"} | '
              f'Got: {"answer" if answered else "reject"} | {status}')
        print(tabulate(
            [
                [
                    row.chunk.id,
                    rag.wrap_cell_content(row.chunk.content, 'green' if row in accepted else 'red'),
                    row.chunk.reference.path,
                    colorize(f'{row.score:.4f}', 'green' if row in accepted else 'red'),
                ]
                for row in ranked
            ],
            headers=['Chunk ID', 'Chunk content', 'Document', 'Score'],
            tablefmt='rounded_grid',
        ))
        print(colorize('Response: ', 'green'))
        print(rag.wrap_response(response))
        print(colorize('Sources: ', 'green') + (', '.join(sorted({row.chunk.reference.path for row in accepted})) or '-'))
        print()

        results.append({
            'question': question,
            'has_answer': has_answer,
            'answered': answered,
            'correct': is_correct,
            'top_score': ranked[0].score if ranked else None,
            'chunks': [
                {
                    'id': row.chunk.id,
                    'document': row.chunk.reference.path,
                    'score': row.score,
                    'accepted': row in accepted,
                    'content': row.chunk.content,
                }
                for row in ranked
            ],
            'response': response,
            'sources': sorted({row.chunk.reference.path for row in accepted}),
        })

    # 3. Summary
    with_answer = [r for r in results if r['has_answer']]
    without_answer = [r for r in results if not r['has_answer']]
    hits = sum(r['answered'] for r in with_answer)
    rejections = sum(not r['answered'] for r in without_answer)
    total_correct = hits + rejections

    print(tabulate(
        [
            ['Threshold (validation)', f'{threshold:.4f}'],
            ['Answered correctly (with answer)', f'{hits}/{len(with_answer)}'],
            ['Rejected correctly (without answer)', f'{rejections}/{len(without_answer)}'],
            ['False answers', len(without_answer) - rejections],
            ['False rejections', len(with_answer) - hits],
            ['Accuracy', f'{total_correct}/{len(results)} ({total_correct / len(results):.0%})'],
        ],
        headers=['Test summary', 'Value'],
        tablefmt='rounded_grid',
    ))

    with open(RESULTS_FILE, 'w', encoding='utf-8') as file:
        json.dump({
            'threshold': threshold,
            'summary': {
                'answered_correctly': hits,
                'with_answer': len(with_answer),
                'rejected_correctly': rejections,
                'without_answer': len(without_answer),
                'accuracy': total_correct / len(results),
            },
            'results': results,
        }, file, ensure_ascii=False, indent=2)

    print(colorize(f'Results saved in {RESULTS_FILE.relative_to(BASE)}', 'gray'))


if __name__ == '__main__':
    evaluate()
