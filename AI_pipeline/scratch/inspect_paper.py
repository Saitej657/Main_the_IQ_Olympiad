import json

with open("output_papers/paper_61881522634a43ac82333a93.json", "r", encoding="utf-8") as f:
    data = json.load(f)

for i, q in enumerate(data["questions"]):
    print(f"Q{i+1}: Sec={q.get('section')}, Diff={q.get('difficulty')}, Ans={q.get('correct_answer')}")
    txt = q.get('question', '')[:120].encode('ascii', 'backslashreplace').decode('ascii')
    print(f"    Text: {txt}...")
    opts = {k: v.encode('ascii', 'backslashreplace').decode('ascii') for k, v in q.get('options', {}).items()}
    print(f"    Options: {opts}")
    if q.get("diagram"):
        print(f"    Diagram: {q.get('diagram').get('description')}")
    print()
