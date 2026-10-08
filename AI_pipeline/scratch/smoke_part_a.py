from collections import Counter
from src.agents.part_a_blueprint import reset_part_a_plan
from src.diagrams.generator import DiagramGenerator
from src.schemas.question import DiagramMetadata

plan = reset_part_a_plan(seed=42)
kinds = []
for i, s in enumerate(plan):
    sk = s.get("slot_kind")
    vt = s.get("visual_type")
    d = s.get("diag") or {}
    kind = d.get("kind")
    print(f"{i+1:02d} {sk:9} diff={s['difficulty']:6} type={vt or '-'}: {s['question'][:55]}...")
    if kind:
        kinds.append(kind)
        meta = DiagramMetadata(
            type="pattern",
            description=d.get("desc", ""),
            spec={"kind": kind, "data": d.get("data", {})},
        )
        out = DiagramGenerator.generate_diagram(f"PARTA_SMOKE_{i+1}", meta)
        assert out and out.file_path, kind

vis = [s for s in plan if s.get("slot_kind") == "visual"]
assert len(vis) == 3, len(vis)
assert len({s["visual_type"] for s in vis}) == 3
print("visual kinds:", [s["visual_type"] for s in vis])
print("diagram kinds:", kinds)
print("SMOKE OK")
