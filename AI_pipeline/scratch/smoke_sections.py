import time
t0 = time.time()
from src.agents.section_banks import reset_section_plans, get_section_topics_and_difficulties
print("import", round(time.time()-t0, 2))
t1 = time.time()
reset_section_plans(42)
print("reset", round(time.time()-t1, 2))
for sec in ["ANALYSE", "SOLVE", "DECIDE", "CREATE"]:
    t = get_section_topics_and_difficulties(sec)
    print(sec, [d for _, d in t])
print("done")
