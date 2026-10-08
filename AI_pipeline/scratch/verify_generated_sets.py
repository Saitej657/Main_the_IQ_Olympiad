import json
from pathlib import Path

p2 = json.loads(Path('output_papers/paper_19cac42596b84c4cb73ef70b.json').read_text(encoding='utf-8'))
p3 = json.loads(Path('output_papers/paper_93b24569272647d08109eead.json').read_text(encoding='utf-8'))

k2 = [q['correct_answer'] for q in p2['questions']]
k3 = [q['correct_answer'] for q in p3['questions']]

print('Key Set 2 (50 items):', ''.join(k2))
print('Key Set 3 (50 items):', ''.join(k3))
print('Keys match?:', k2 == k3)
print('Identical slots count out of 50:', sum(1 for a, b in zip(k2, k3) if a == b))

print('\nCounts Set 2:', {ch: k2.count(ch) for ch in 'ABCD'})
print('Counts Set 3:', {ch: k3.count(ch) for ch in 'ABCD'})

print('\n--- Set 2 Section A (Questions 1-10) ---')
for q in p2['questions'][:10]:
    top = q.get('topic', 'N/A')
    diff = q.get('difficulty', 'N/A')
    ans = q['correct_answer']
    print(f"Q{q['q_number']}: Ans={ans}, Diff={diff} | {top}")

print('\n--- Set 3 Section A (Questions 1-10) ---')
for q in p3['questions'][:10]:
    top = q.get('topic', 'N/A')
    diff = q.get('difficulty', 'N/A')
    ans = q['correct_answer']
    print(f"Q{q['q_number']}: Ans={ans}, Diff={diff} | {top}")
