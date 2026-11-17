# The IQ Olympiad — Autonomous Cognitive Question Generation & Evaluation Pipeline
## Complete Architectural & Technical Specification

---

## 1. System Overview & Architectural Philosophy

The **IQ Olympiad Question Generation Pipeline** is an enterprise-grade, multi-agent AI system designed to generate, validate, balance, typeset, and evaluate high-caliber cognitive mathematics olympiad assessments for students in **Classes 7 through 12**.

Unlike conventional curriculum-based exam engines that rely on rote formula memorization or arbitrary LLM text synthesis, this pipeline is engineered around three foundational paradigms:

1. **Strictly Cognitive & Age-Fair**: Problems require zero advanced high-school or university mathematics (e.g., calculus, matrices, trigonometry, cyclic invariants, or quadratic inequalities are strictly prohibited). Instead, questions demand deep first-principles reasoning, multi-step invariant tracking, spatial manipulation, and deductive synthesis using Class 7 accessible arithmetic.
2. **Decoupled 3-Agent Architecture with Independent Veto Power**: The pipeline isolates generation from evaluation. No single agent possesses unchecked authority:
   - **Agent 1 (Question Setter)**: Retrieves knowledge and drafts candidate questions.
   - **Quality Gate Engine (G1–G7)**: A decoupled, multi-tier validator that subjects every question to 7 rigorous automated gates, including SymPy symbolic verification.
   - **Agent 2 (Paper Assembler & Typesetter)**: Consumes *only* pre-approved items, certifies holistic paper balance, and compiles publication-ready artifacts (JSON and print-ready PDFs). **Agent 2 is strictly forbidden from repairing question defects or altering candidate math.**
   - **Agent 3 (Results Evaluator)**: Deterministically scores student answer sheets against canonical schemas without LLM inference, ensuring sub-millisecond latency and zero non-determinism.
3. **Multi-Stage Self-Healing & Quota Calibration**: Employs an iterative feedback loop where rejection diagnostics from quality gates are fed directly back into prompt instructions for up to $N$ retries. If statistical drift occurs at the paper level, active quota-repair routines dynamically reconstruct mismatched items.

---

## 2. End-to-End Architectural Diagram

```mermaid
flowchart TD
    subgraph Phase1["Phase 1: Pre-Retrieval Slot Planning"]
        A[Client Request / API Trigger] --> B[Generation Slot Planner<br/>generation_slots.py]
        B --> C[Slot Allocation Matrix<br/>50 Slots: 10 per Section<br/>13 Easy / 25 Medium / 12 Hard]
        C --> D[QuestionBank History Check<br/>10-Paper Lookback<br/>Banned Skeletons, Visuals & Fingerprints]
    end

    subgraph Phase2["Phase 2: Agent 1 - Retrieval & Generation"]
        D --> E[Agent 1: Knowledge Agent<br/>knowledge_agent.py]
        E -->|Multi-Query RRF Search| F[(Qdrant Vector Store<br/>examiq_cognitive_knowledge)]
        F -->|Raw Chunk Hits| E
        E -->|Synthesized Context & Rules| G[Question Generator Agent<br/>question_generator.py]
        G -->|Visual Blueprint Lock or LLM Synthesis| H[Canonical Question Candidate<br/>CanonicalQuestion Schema]
        G -->|Diagram Spec| I[Diagram Generator<br/>diagrams/generator.py]
        I -->|Rendered PNG File| H
    end

    subgraph Phase3["Phase 3: The 7 Quality Gates (G1-G7)"]
        H --> G1[Gate 1: Section Alignment & Fairness]
        G1 --> G2[Gate 2: Mathematical Solvability<br/>SymPy Solver & Invariant Checks]
        G2 --> G3[Gate 3: Option & Answer Key Integrity<br/>Single Truth & Distractor Sanity]
        G3 --> G4[Gate 4: Reasoning Depth & Difficulty<br/>Independent ML/Heuristic Classifier]
        G4 --> G5[Gate 5: Novelty & One-Template-Per-Paper<br/>SHA-256 + Skeleton Jaccard < 0.62]
        G5 --> G6[Gate 6: Presentation & LaTeX Integrity<br/>Physical PNG & MathValidator]
        G6 --> G7[Gate 7: Clarity, Ambiguity & Anti-Leakage<br/>Objective Function & Zero Leakage]
        
        G1 -.->|Failure Diagnostics| G
        G2 -.->|Failure Diagnostics| G
        G3 -.->|Failure Diagnostics| G
        G4 -.->|Failure Diagnostics| G
        G5 -.->|Failure Diagnostics| G
        G6 -.->|Failure Diagnostics| G
        G7 -.->|Failure Diagnostics| G
    end

    subgraph Phase4["Phase 4: Auxiliary Validation"]
        G7 --> AV[Cognitive Validator Agent<br/>cognitive_validator.py<br/>Bounded Authority]
        AV -->|Approved Pool Entry| POOL[Approved Question Pool<br/>ExamIQPipelineOrchestrator]
    end

    subgraph Phase5["Phase 5: Assembly & Quota Repair"]
        POOL --> REC[Assembly Uniqueness Reconciliation<br/>Pairwise Jaccard & Table De-duplication]
        REC --> REP_V[Visual Diversity Repair<br/>Part A >= 3 Visual Kinds]
        REP_V --> REP_D[Difficulty Quota Repair<br/>13 Easy / 25 Medium / 12 Hard]
        REP_D --> PV[Paper-Level Validator<br/>paper_validator.py]
    end

    subgraph Phase6["Phase 6: Agent 2 - Assembly & Publishing"]
        PV --> A2[Agent 2: Paper Assembler<br/>agent2_paper.py]
        A2 --> PDF1[Student Exam PDF<br/>Without Answer Keys]
        A2 --> PDF2[Teacher Answer Key PDF<br/>With Step-by-Step Proofs]
        A2 --> JSON_OUT[Canonical JSON Schema<br/>output_papers/paper_xxx.json]
        A2 --> MONGO[(MongoDB Database<br/>ai_papers / ai_questions)]
    end

    subgraph Phase7["Phase 7: Agent 3 - Student Evaluation"]
        JSON_OUT --> A3[Agent 3: Results Evaluator<br/>agent3_evaluator.py]
        SUB[Student Submission Answers] --> A3
        A3 --> EVAL[Deterministic Evaluation Result<br/>Marks, Section Breakdown, Accuracy]
    end
```

---

## 3. The 3-Agent Core Breakdown

### 3.1 Agent 1: Question Setter & Knowledge Grounding
Agent 1 is a composite entity composed of two specialized sub-agents working in series:
- **`KnowledgeAgent` (`src/agents/knowledge_agent.py`)**:
  - Connects to the Qdrant vector database collection (`examiq_cognitive_knowledge`).
  - Executes **Diversified Reciprocal Rank Fusion (RRF)** across 4 multi-aspect queries per slot (conceptual principle, rule/strategy, constraints, alternative source).
  - Enforces session-memory exclusions: recently used chunk IDs and concept names are injected into the query to prevent topical clumping.
  - Synthesizes cognitive patterns and rules via Gemini (`temperature <= 0.1`) without copying original worked stems.
- **`QuestionGeneratorAgent` (`src/agents/question_generator.py`)**:
  - Generates the complete MCQ candidate comprising: stem, four options (A, B, C, D), designated single correct answer, step-by-step verification, and diagram specifications.
  - **Deterministic Visual Locking**: For visual puzzles (spatial rotations, figure sequences, dice views, paper folds, painted cubes), Agent 1 completely bypasses unstructured LLM hallucination and routes through `part_a_blueprint.py` / `section_banks.py` to ensure the stem, programmatic diagram spec, and answer options stay strictly coupled.
  - **Generation Modes**:
    1. `RAG_GROUNDED`: Sourced directly from high-confidence vector chunks.
    2. `HYBRID`: Combines vector retrieval rules with parametric knowledge.
    3. `MODEL_KNOWLEDGE`: Parametric generation with zero retrieved chunk grounding.
    4. `FALLBACK_DETERMINISTIC`: Programmatically assembled via combinatorial builders when LLM generation fails quality gates.

### 3.2 The Decoupled Cognitive Gate Engine (G1–G7)
Situated directly between Agent 1 and Agent 2, the `CognitiveGateEngine` (`src/quality_gates/cognitive_gate_engine.py`) acts as the supreme quality arbiter. Candidate items are strictly evaluated against 7 sequential quality gates. If a candidate fails any gate, it is rejected with actionable error diagnostics and passed back to Agent 1 for targeted regeneration.

### 3.3 Agent 2: Paper Assembler, Balancer & Typesetter
Implemented in `src/agents/agent2_paper.py`:
- **Strict Role Boundary**: Agent 2 consumes *only* pre-approved questions from the Approved Question Pool. It is **never** permitted to modify question text, re-solve math, or repair broken options.
- **Paper-Level Balancer**: Coordinates with `PaperLevelValidator` to certify that the entire paper obeys section balance, difficulty ramp quotas, answer key dispersion, and visual diversity.
- **Typesetter & Publisher**: Compiles the validated paper into:
  1. **Student Exam PDF**: Formatted with high-resolution vector/bitmap diagrams co-located with questions; strictly suppresses answer keys and solutions.
  2. **Answer Key PDF**: Formatted with comprehensive step-by-step derivations, option keys, and cognitive skill metadata.
  3. **Canonical JSON File**: Written to disk (`output_papers/paper_{id}.json`).
  4. **MongoDB Persistence**: Ingests into `ai_papers` and `ai_questions` collections.

### 3.4 Agent 3: Results Evaluator
Implemented in `src/agents/agent3_evaluator.py`:
- **Deterministic Scoring Engine**: Evaluates student submissions (`StudentSubmission`) against the canonical paper schema (`ExamPaperSchema`).
- **Zero LLM Dependency**: Operates with $O(N)$ algorithmic complexity, eliminating inference cost, latency, and hallucinations during exam grading.
- **Granular Analytics**: Returns overall score, percentage, question-by-question correctness, marks awarded, and breakdown by cognitive section (THINK, ANALYSE, SOLVE, DECIDE, CREATE).

### 3.5 Auxiliary Agent: Cognitive Validator Agent
Implemented in `src/agents/cognitive_validator.py`:
- Acts as an LLM auditor (`gemini-3.6-flash`, `temperature <= 0.1`) that inspects candidate questions for subtle edge-case flaws (hidden ambiguities, cultural bias, or age inappropriateness).
- **Hard Architectural Constraints**:
  - **Cannot mutate `correct_answer`**: If the validator attempts to reassign the answer key, its edit is discarded.
  - **Cannot rescue invalid math**: If SymPy or the deterministic solver flagged a failure, the Cognitive Validator cannot override the failure to a pass.

---

## 4. The 7 Cognitive Quality Gates (G1–G7) — Deep Technical Breakdown

| Gate | Module Name | Primary Objective | Failure Criteria |
| :--- | :--- | :--- | :--- |
| **G1: Alignment & Fairness** | `gate1_alignment.py` | Verify cognitive section fidelity and eliminate rote curriculum recall. | • Mismatched cognitive cues for section.<br>• External rote recall (e.g., historical dates, chemistry formulas, biology trivia). |
| **G2: Solvability & Proof** | `gate2_solvability.py`<br>`math_solver.py` | Prove mathematical and logical solvability via symbolic computation. | • SymPy solver detects mathematical impossibility or discrepancy.<br>• Contradictory premises (e.g., $A > B$ and $B > A$).<br>• Verification missing or $< 20$ chars. |
| **G3: Option Integrity** | `gate3_options.py`<br>`independent_verifier.py` | Enforce single-truth invariant and distractor domain sanity. | • Option keys $\neq \{A, B, C, D\}$.<br>• Duplicate option values.<br>• Cop-out options ("None of the above", "All of the above", "Cannot be determined").<br>• Multiple options satisfying stem. |
| **G4: Depth & Age-Fairness** | `gate4_depth.py`<br>`production_classifiers.py` | Enforce Class 7 ceiling and reject trivial 1-step readouts. | • Advanced machinery detected (calculus, trigonometry, matrices, quadratic equations, $\pi$ formulas).<br>• 1-step lookups or stems that state their own rule.<br>• Predicted difficulty diverges from slot target. |
| **G5: Novelty & Uniqueness** | `gate5_novelty.py`<br>`template_uniqueness.py` | Guarantee absolute uniqueness within paper and across past exams. | • SHA-256 fingerprint collision.<br>• Structural skeleton token Jaccard similarity $\ge 0.62$.<br>• Qdrant cosine similarity $\ge 0.88$ to corpus.<br>• Reused number signature ($\ge 3$ identical numbers). |
| **G6: Presentation & LaTeX** | `gate6_presentation.py`<br>`diagram_validator.py` | Validate physical diagram rendering and mathematical typography. | • Diagram missing from disk or empty ($< 500$ bytes).<br>• THINK visual incoherence between stem, diagram, and options.<br>• Unbalanced LaTeX brackets, dollar signs, or invalid syntax. |
| **G7: Clarity & Anti-Leakage** | `gate7_clarity.py`<br>`production_reliability.py` | Prevent answer leakage and ensure objective evaluative criteria. | • Subjective evaluative words ("best", "optimal") without explicit objective criteria (e.g., "lowest cost").<br>• Stem leaks answer text ($\ge 4$ characters).<br>• Programmer syntax (e.g., `2*n` instead of $2n$).<br>• Missing ending punctuation. |

---

## 5. Paper-Level Validation & Quota Repair Loops

Generating 50 individually valid questions does not guarantee an Olympiad-standard exam paper. `PaperLevelValidator` (`src/quality_gates/paper_validator.py`) enforces strict macroeconomic properties across the complete 50-item set.

### 5.1 Strict Quota Specifications (50-Question Production Paper)

1. **Total Question Count**: Exactly **50** questions.
2. **Section Quotas**: Exactly **10** questions per section:
   - Part A: **THINK** (Pattern Deduction, Spatial Reasoning, Visual Logic)
   - Part B: **ANALYSE** (Data Interpretation, Relational Logic, Table Analysis)
   - Part C: **SOLVE** (Mathematical Modeling, Multi-Step Word Problems)
   - Part D: **DECIDE** (Critical Judgment, Sufficiency, Constraint Satisfaction)
   - Part E: **CREATE** (Generative Rules, Inverse Problems, Configuration Logic)
3. **Difficulty Balance (Independently Predicted)**:
   - **Easy**: Exactly **13** questions (26%)
   - **Medium**: Exactly **25** questions (50%)
   - **Hard**: Exactly **12** questions (24%)
   - *Note*: Every single question's label must match the classification from `IndependentDifficultyClassifier`. Re-labeling metadata without modifying problem structure is strictly blocked.
4. **Per-Section Difficulty Distribution**:
   - `THINK`: 3 Easy, 5 Medium, 2 Hard
   - `ANALYSE`: 3 Easy, 5 Medium, 2 Hard
   - `SOLVE`: 3 Easy, 5 Medium, 2 Hard
   - `DECIDE`: 2 Easy, 5 Medium, 3 Hard
   - `CREATE`: 2 Easy, 5 Medium, 3 Hard
5. **Part A Visual Diversity**:
   - Part A (THINK) must contain at least **3 distinct visual pool types** drawn from:
     - `arrow_series`, `counting_figures`, `matchstick`, `paper_fold`, `mirror_clock`, `painted_cube`, `dice_views`, `odd_one_out`, `mirror_arrow`, `cube_stacking`.
6. **Answer Key Dispersion & Anti-Pattern Rules**:
   - No individual letter (A, B, C, or D) may account for $> 45\%$ of answers ($> 22$ questions).
   - **Period-4 cycle check**: Matches across $Q_i == Q_{i+4}$ must not exceed $65\%$ (prevents repeating ABCDABCD patterns).
   - **Period-2 cycle check**: Matches across $Q_i == Q_{i+2}$ must not exceed $70\%$ (prevents alternating ABABAB patterns).

### 5.2 Self-Healing Quota Repair Loops

When a 50-question draft fails `PaperLevelValidator`, the orchestrator executes up to 6 rounds of automated repair rather than discarding the paper:
- **Visual Repair (`_repair_think_visuals`)**: Scans THINK questions lacking visuals, pulls missing visual types from `VISUAL_POOL`, generates programmatic PNG assets, and re-rolls stems until the target difficulty matches.
- **Difficulty Quota Repair (`_repair_difficulty_quotas`)**: Identifies deficit tiers (e.g., need 2 Mediums) and excess tiers (e.g., have 2 excess Easys). It replaces excess questions using deterministic builders configured with forced difficulty algorithms until the independent classifier confirms an exact match.
- **Assembly Reconciliation**: Re-checks all 50 items against pairwise token Jaccard similarity and table snippets. Any item with Jaccard $\ge 0.62$ is regenerated with a fresh builder.

---

## 6. Complete Parameter Reference Guide

### 6.1 Environment Variables & Configuration (`src/config.py`)

| Parameter Name | Data Type | Default Value | Hard Constraint | Purpose & Operational Impact |
| :--- | :--- | :--- | :--- | :--- |
| `GEMINI_API_KEY` | `string` | `""` | Required for LLM | Google GenAI API key for Gemini 3.6 Flash and embeddings. |
| `GEMINI_FLASH_MODEL` | `string` | `gemini-3.6-flash` | Valid Gemini model | Primary LLM engine for Agent 1 drafting, Agent 2 parsing, and Cognitive Validator. |
| `GEMINI_EMBEDDING_MODEL`| `string` | `gemini-embedding-2` | Dimension matching | Vector embedding model for corpus indexing and Qdrant queries. |
| `EMBEDDING_DIMENSION` | `integer` | `768` | 768 | Dense vector dimension for Qdrant collection vectors. |
| `MAX_AGENT_TEMPERATURE` | `float` | `0.3` | **Ceiling $\le 0.3$** | Absolute hard ceiling enforced on all agent temperatures to prevent hallucination. |
| `AGENT_1_TEMPERATURE` | `float` | `0.1` | $\le 0.3$ | Generation temperature for Agent 1 Knowledge synthesis. |
| `AGENT_2_TEMPERATURE` | `float` | `0.3` | $\le 0.3$ | Temperature for Question Generator Agent candidate MCQ creation. |
| `AGENT_3_TEMPERATURE` | `float` | `0.1` | $\le 0.3$ | Temperature for Cognitive Validator Agent auditing. |
| `MAX_GENERATION_RETRIES`| `integer` | `3` | $\ge 1$ | Maximum LLM retry attempts per question upon gate rejection. |
| `FAST_GENERATION` | `boolean` | `True` | `True` / `False` | Toggles parallel workers and streamlined LLM round trips. |
| `FAST_MAX_RETRIES` | `integer` | `2` | $\ge 1$ | Retry limit when `FAST_GENERATION` is active. |
| `GENERATION_WORKERS` | `integer` | `5` | $\ge 1$ | Number of concurrent generation worker threads. |
| `MONGODB_URI` | `string` | `mongodb://localhost:27017` | Valid Mongo URI | Database connection string for staging and product paper storage. |
| `MONGODB_DB_NAME` | `string` | `the_iq_olympiad` | Non-empty | Database name. |
| `MONGODB_AI_PAPERS_COLLECTION` | `string` | `ai_papers` | Non-empty | Target collection for assembled papers. |
| `MONGODB_AI_QUESTIONS_COLLECTION`| `string` | `ai_questions` | Non-empty | Target collection for validated canonical questions. |
| `AI_ENGINE_SECRET` | `string` | `""` | Shared Secret | Authentication secret sent in `X-AI-Engine-Secret` header by NestJS backend. |
| `QDRANT_PATH` | `string` | `AI_pipeline/qdrant_storage` | Local directory | Path to local embedded Qdrant database storage. |
| `EXAMIQ_COLLECTION_NAME`| `string` | `examiq_cognitive_knowledge`| Qdrant collection | Primary vector collection containing chunked cognitive textbook corpus. |

---

### 6.2 Pipeline Orchestration Parameters (`ExamIQPipelineOrchestrator`)

#### Method: `generate_single_validated_question`
```python
def generate_single_validated_question(
    section: str,
    topic: str,
    q_number: int,
    difficulty: str = "medium",
    allow_fallback: bool = True,
    cognitive_skill: str = "",
    construction_type: str = "",
    memory: Optional[GenerationMemory] = None,
    paper_id: Optional[str] = None,
) -> CanonicalQuestion
```

- **`section`** (`str`): Target cognitive section. Must be one of `THINK`, `ANALYSE`, `SOLVE`, `DECIDE`, `CREATE`. Old values (`logical reasoning`, `mathematics`, etc.) are auto-mapped.
- **`topic`** (`str`): Specific topic family or syllabus concept string.
- **`q_number`** (`int`): Question index within the exam (1 to 50).
- **`difficulty`** (`str`): Slot difficulty objective (`easy`, `medium`, or `hard`).
- **`allow_fallback`** (`bool`): If `False`, the pipeline raises a `RuntimeError` rather than falling back to deterministic templates.
- **`cognitive_skill`** (`str`): The fine-grained mental ability being tested (e.g., `Visual Series Transform`, `Composed Modelling`, `Sufficiency Judgement`).
- **`construction_type`** (`str`): The structural mathematical archetype used to craft the puzzle (e.g., `Interleaved two-rule sequence`, `Table → derived metric`).
- **`memory`** (`GenerationMemory`): Thread-safe session tracker storing used chunk IDs, concepts, skeletons, and skills to prevent intra-paper repetition.
- **`paper_id`** (`str`): Unique 24-character hexadecimal identifier prefixing generated diagram PNG assets.

---

### 6.3 Canonical Data Schemas (`src/schemas/question.py`)

#### `CanonicalQuestion` Schema Fields

```json
{
  "question_id": "paper123_THINK_Q01",
  "section": "THINK",
  "cognitive_skill": "Visual Series Transform",
  "construction_type": "Visual Puzzle",
  "difficulty": "medium",
  "question": "A square paper is folded in half diagonally, then a circular hole is punched...",
  "options": {
    "A": "Figure 1",
    "B": "Figure 2",
    "C": "Figure 3",
    "D": "Figure 4"
  },
  "correct_answer": "B",
  "verification": "Step 1: Unfolding diagonally reflects the hole across the line y = x...",
  "generation": {
    "mode": "MODEL_KNOWLEDGE",
    "retrieval_used": false,
    "source_chunk_ids": [],
    "attempt": 1,
    "generator_model": "gemini-3.6-flash",
    "validator_model": "gemini-3.6-flash",
    "agent_temperatures": { "agent_2": 0.3 }
  },
  "diagram_required": true,
  "diagram": {
    "type": "pattern",
    "file_path": "output_papers/diagrams/paper123_THINK_Q01.png",
    "description": "Paper folding sequence with diagonal crease and hole punch",
    "alt_text": "Figure showing folded paper with punch",
    "labels": ["Fold 1", "Punch", "Unfolded"],
    "spec": { "kind": "paper_fold", "data": { "crease": "diagonal" } },
    "validated": true
  },
  "validation": {
    "math": "PASS",
    "answer_key_integrity": "PASS",
    "section_alignment": "PASS",
    "cognitive_validation": "PASS",
    "ambiguity": "PASS",
    "uniqueness": "PASS",
    "details": {
      "predicted_difficulty": "medium",
      "gate_breakdown": {
        "G1_Alignment": "PASS",
        "G2_Solvability": "PASS",
        "G3_Options": "PASS",
        "G4_Depth": "PASS",
        "G5_Novelty": "PASS",
        "G6_Presentation": "PASS",
        "G7_Clarity": "PASS"
      }
    }
  },
  "is_fallback": false,
  "fingerprint": "a3f5c71...",
  "q_number": 1,
  "topic": "Spatial Folding & Symmetry",
  "marks": 2,
  "grade": "7-12",
  "subject": "Cognitive Mathematics"
}
```

---

## 7. Mathematical & Deterministic Verifiers

The pipeline embeds three deterministic verification engines that operate completely outside LLM logic:

### 7.1 `SymPyMathSolver` (`src/quality_gates/math_solver.py`)
- **Symbolic Equations**: Detects equations ($LHS = RHS$), isolates free variables, and computes exact solutions via `sympy.solve()`. Confirms whether the correct option matches the computed solution.
- **Arithmetic Evaluations**: Extracts algebraic expressions and evaluates floating-point / rational numbers to machine precision.
- **Sequence Verification**: Parses sequence definitions (e.g., $T(n) = 3n^2 - 1$) and evaluates requested terms ($T(4)$) to ensure exactly one option matches.

### 7.2 `IndependentAnswerVerifier` (`src/quality_gates/independent_verifier.py`)
- **Anti-Trivial Pattern Filter**: Detects 12 known shallow patterns (e.g., single-step constant-gap APs, raw cell lookups in bar charts, direct 2-column comparisons, simple $n!$ permutations).
- **Exact-Match Invariance**: Verifies arithmetic derivations for Venn diagrams, relative speed/river currents, handshake formulas, and modular remainders.

### 7.3 `IndependentDifficultyClassifier` (`src/quality_gates/production_classifiers.py`)
Computes an objective complexity score based on:
1. **Deductive Steps**: Counts transitional deduction markers (`therefore`, `hence`, `implies`, `step 1`).
2. **Constraint Density**: Counts conditional operators (`if`, `provided that`, `at least`, `neither`).
3. **Branching / Case Analysis**: Detects nested logic (`Case 1`, `either... or`, `sub-case`).
4. **Reading Load**: Total word count ($< 55$ vs $\ge 55$).
5. **Calculation Burden**: Detects multi-digit non-round arithmetic.
- **Output**: Classifies the item strictly as `easy`, `medium`, or `hard`.

---

## 8. Failure Modes, Self-Healing, and Recovery Hierarchy

```mermaid
stateDiagram-v2
    [*] --> LLM_Draft: Slot Generation (Attempt 1)
    LLM_Draft --> Gate_Evaluation: Evaluate G1-G7
    
    Gate_Evaluation --> Approved_Pool: Passed All 7 Gates
    Gate_Evaluation --> LLM_Retry: Failed Gates (Attempt <= MAX_RETRIES)
    
    LLM_Retry --> LLM_Draft: Injects Gate Diagnostics into Prompt
    
    Gate_Evaluation --> Deterministic_Search: Failed Gates (Attempt > MAX_RETRIES)
    Deterministic_Search --> Gate_Evaluation: Test Template Candidate
    
    Deterministic_Search --> Fallback_Halt: Allow_Fallback == False (Raise RuntimeError)
    Deterministic_Search --> Deterministic_Tagged: Fallback Found & Approved
    Deterministic_Tagged --> Approved_Pool
    
    Approved_Pool --> Assembly_Validation: 50 Questions Assembled
    Assembly_Validation --> Quota_Repair: Difficulty Mismatch or Low Visuals
    Quota_Repair --> Assembly_Validation: Re-rolled Forced Stems
    Assembly_Validation --> Published_Paper: Certified PASSED
```

### 8.1 Diagnostic Feedback Injection
When an attempt fails G1–G7, the orchestrator constructs a structured feedback message:
```text
Cognitive Gate Failure(s): Gate 4 [Depth]: Requested 'medium' but predicted 'easy' (1 step(s), 0 condition(s), 32 words). Medium must combine information or infer something unstated.
```
This error string is injected directly into Gemini's user prompt on the subsequent iteration, compelling the LLM to add constraints or introduce unstated intermediate deductions.

### 8.2 Deterministic Search Fallback Hierarchy
If Gemini fails after `MAX_GENERATION_RETRIES` (default: 3):
1. **Attempts 4 to 20**: The orchestrator triggers programmatic builders from `section_banks.py`.
2. Each template algorithm builds questions deterministically from parameterized math logic.
3. Every deterministic candidate is still passed through the 7 Quality Gates.
4. Only candidates passing all 7 gates enter the Approved Question Pool.

### 8.3 Draft Preservation on Assembly Failure
If an entire 50-question assembly cannot pass paper-level validation after all repair rounds, the orchestrator **never silently discards work**. It writes `output_papers/paper_{paper_id}_FAILED.json` to disk, including all 50 questions and the complete validation error log, enabling developers to inspect the exact failure mode.

---

## 9. FastAPI Endpoints & Integration Workflow

The FastAPI application (`src/api/app.py`) exposes endpoints for the frontend and NestJS backend:

### 9.1 Paper Generation (`POST /api/papers/generate`)
- **Headers**: `X-AI-Engine-Secret: <AI_ENGINE_SECRET>`
- **Request Body**:
  ```json
  {
    "title": "THE IQ OLYMPIAD — Cognitive Mathematics Assessment",
    "total_questions": 50,
    "grade": 10,
    "subject": "Cognitive Mathematics",
    "deterministic": false
  }
  ```
- **Response**: Returns `paper_id`, `total_questions`, `validation_status`, and `student_exam_url`.

### 9.2 Student Safe Exam (`GET /api/exams/{paper_id}`)
- **Security**: Publicly accessible to students.
- **Behavior**: Returns the exam questions with `correct_answer`, `verification`, and `validation` fields **completely stripped**. Diagram URLs point to `/static/diagrams/{filename}.png`.

### 9.3 Paper Export (`GET /api/papers/{paper_id}/export`)
- **Headers**: `X-AI-Engine-Secret: <AI_ENGINE_SECRET>`
- **Behavior**: Returns full questions, answer keys, step-by-step verification, and diagram metadata for synchronization into NestJS product database collections.

### 9.4 Deterministic Evaluation (`POST /api/exams/submit`)
- **Request Body**:
  ```json
  {
    "student_id": "std_987654",
    "paper_id": "paper_22c905cba3a24a4593d2445d",
    "answers": {
      "1": "B",
      "2": "A",
      "3": "D"
    }
  }
  ```
- **Execution**: Evaluated instantly by `Agent3ResultsEvaluator` against the cached paper schema.
- **Response**: Detailed score, percentage, and section-by-section breakdown (`THINK`, `ANALYSE`, `SOLVE`, `DECIDE`, `CREATE`).

---

## 10. Summary Verification Checklist for Production Release

Before an assembled paper is released for student testing or PDF publication, it must satisfy this automated checklist:

- [x] **Question Count**: Exactly 50 canonical questions.
- [x] **Section Symmetry**: Exactly 10 questions each for THINK, ANALYSE, SOLVE, DECIDE, CREATE.
- [x] **Predicted Difficulty Ramp**: Exactly 13 Easy / 25 Medium / 12 Hard (verified by independent classifier).
- [x] **Part A Visual Quota**: At least 3 distinct visual-pool diagram kinds.
- [x] **Single-Truth Invariant**: Exactly one valid answer key per question; zero duplicate options.
- [x] **Mathematical Integrity**: 100% of algebraic and arithmetic expressions pass SymPy validation.
- [x] **Anti-Trivial Standard**: Zero 1-step lookups or rule-stated sequence stems.
- [x] **Age Fairness**: Zero calculus, trigonometry, matrices, quadratic equations, or cyclic invariants.
- [x] **Novelty & Non-Repetition**: Zero SHA-256 fingerprint collisions; token Jaccard similarity $< 0.62$; Qdrant similarity $< 0.88$.
- [x] **Answer Dispersion**: No single option exceeds 45%; no period-2 or period-4 repeating answer cycles.
- [x] **Physical Asset Existence**: Every diagram file exists on disk with valid dimensions and file size $> 500$ bytes.
