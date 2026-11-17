# The IQ Olympiad — Technical Knowledge Transfer (KT)

**Version:** 1.2  
**Date:** 16 November 2026  
**Audience:** Incoming engineers (full platform handoff)  
**Classification:** Internal / Technical  

Companion deep-dive for AI generation: [`AI_pipeline/AI_QUESTION_GENERATION_PIPELINE.md`](AI_pipeline/AI_QUESTION_GENERATION_PIPELINE.md)  
Formal PDF copy: [`IQ_Olympiad_Technical_Knowledge_Transfer.pdf`](IQ_Olympiad_Technical_Knowledge_Transfer.pdf)  
Regenerate PDF: `python scratch/generate_kt_pdf.py`

---

## 1. Executive Overview

The IQ Olympiad is a digital olympiad platform for **Classes 7–12** with:

1. A **product surface** (students, schools, super-admin) for registration, dashboards, exams, mock tests, and cognitive MCQ delivery.
2. An **AI engine** that generates gated 50-question cognitive papers (THINK / ANALYSE / SOLVE / DECIDE / CREATE), publishes PDFs, and exports into the product question bank.

**Core goals**

- Role-based portals: Super Admin, School Admin, Student
- Olympiad cycles, registrations, exams, attempts, mock practice
- Versioned question bank with cognitive-domain metadata
- Gated AI paper generation (not rote curriculum recall)
- Distribute AI papers into live student exams and score deterministically

---

## 2. Day-1 Onboarding (Start Here)

### Must-read (in order)

1. This KT + `AI_pipeline/AI_QUESTION_GENERATION_PIPELINE.md`
2. `Frontend/The_IQ_Olympiad/readme.md`
3. `apps/api/src/main.ts`, `app.module.ts`
4. `apps/api/src/ai-engine/` (Nest ↔ FastAPI bridge)
5. `AI_pipeline/src/api/app.py`, `agents/pipeline_orchestrator.py`
6. `apps/web/src/lib/api/client.ts` + `apps/web/src/app/dashboard/`

### Day-1 smoke checklist

- [ ] MongoDB running
- [ ] Nest API on `:4000`, Web on `:3000`, FastAPI on `:8000`
- [ ] `AI_ENGINE_SECRET` identical in Nest and AI_pipeline `.env`
- [ ] Seed super-admin + demo questions; login as SUPER_ADMIN and STUDENT
- [ ] `GET /api/health` and `GET /api/ai/health` succeed
- [ ] Super Admin AI panel shows history/status
- [ ] Student `/exam` loads demo/live questions; diagrams from `/static/diagrams/`

### Ownership map

| Surface | Primary code | Owns |
|---------|--------------|------|
| Product UX | `apps/web` | Auth, dashboards, exam UI, MediaPipe monitoring |
| Product domain | `apps/api` | JWT/RBAC, Mongo product collections, AI bridge |
| AI generation | `AI_pipeline` | RAG, gates, diagrams, PDFs, staging collections, scoring |
| Shared data | Mongo `the_iq_olympiad` | Product + AI staging; Qdrant is AI-only |

### Suggested first-week focus

- Wire school-admin panels off mock data onto Nest APIs
- Decide: keep demo/live exam path vs migrate UI to official exam-attempt APIs
- Productize payments or keep entitlements manual
- Replace in-memory OTP with SMS/email + Redis if needed for prod
- Add Docker/compose or IaC (currently placeholders)

---

## 3. System Architecture

Three-tier, dual-backend, one shared MongoDB:

```
Browser → Next.js (:3000) → NestJS /api/* (:4000) → MongoDB
Super Admin AI → Nest AI module → FastAPI (:8000) + X-AI-Engine-Secret
                               → Qdrant / Gemini / ai_papers|ai_questions
                               → Nest import/distribute → product questions
```

| Component | Runtime | Default URL | Responsibility |
|-----------|---------|-------------|----------------|
| Web | Next.js | http://localhost:3000 | UI, tokens, exam experience |
| Product API | NestJS | http://localhost:4000 | Domain APIs, JWT, product data |
| AI Engine | FastAPI/Uvicorn | http://localhost:8000 | Generate, export, scoring |
| MongoDB | mongod | mongodb://127.0.0.1:27017 | DB `the_iq_olympiad` |
| Qdrant | Local disk | `AI_pipeline/qdrant_storage` | Cognitive knowledge RAG |

Static: Nest serves `/uploads/` (profiles) and `/static/diagrams/` (AI PNGs).

---

## 4. Technology Stack

| Layer | Stack |
|-------|--------|
| Monorepo | Turborepo + pnpm 11.24, TypeScript 5.9 |
| Frontend | Next.js 16.3, React 19.2, Tailwind 4, Framer Motion, KaTeX, Three.js/R3F, MediaPipe |
| Product API | NestJS 12, Mongoose 9, JWT/Passport, Argon2, class-validator, Vitest |
| AI Engine | FastAPI, Pydantic v2, pymongo, qdrant-client, Gemini, SymPy, PDF/diagram modules |
| Cache | `REDIS_URL` reserved in root `.env.example` — not used by Nest today |

---

## 5. Repository Structure

```text
D:/main_IQ_Olympiad
├── Frontend/The_IQ_Olympiad/     # Product monorepo
│   ├── apps/web/                 # Next.js
│   ├── apps/api/                 # NestJS
│   ├── packages/                 # placeholder
│   ├── infrastructure/           # placeholder
│   └── docs/                     # architecture notes (status may lag code)
├── AI_pipeline/                  # FastAPI AI engine
│   ├── src/api|agents|quality_gates|diagrams|pdf|db|ingestion...
│   ├── qdrant_storage/
│   └── output_papers/
├── scratch/generate_kt_pdf.py    # KT PDF generator
└── TECHNICAL_KNOWLEDGE_TRANSFER.md
```

**Nest modules:** auth, users, students, schools, school-memberships, olympiads, registrations, questions, exams, exam-attempts, mock-tests, mock-test-attempts, payments, entitlements, entitlement-consumptions, ai-engine, common, database

**AI modules:** api, agents, quality_gates, ingestion/chunking/preprocessing, diagrams, pdf, db

---

## 6. Frontend (Next.js)

API client: `apps/web/src/lib/api/client.ts`  
Base URL: `NEXT_PUBLIC_API_URL` (default `http://localhost:4000`)  
Envelope: Nest `{ success, data }` unwrapped by client.

### Routes

| Area | Routes | Audience |
|------|--------|----------|
| Auth | `/login`, `/signup`, `/login/super-admin`, `/signup/super-admin` | Public / bootstrap |
| Public | `/`, about, contact, faq, gallery, how-it-works, olympiads, subjects, legal | Marketing |
| Student | `/dashboard/student` | STUDENT |
| School admin | `/dashboard/school-admin/*` | SCHOOL_ADMIN |
| Super admin | `/dashboard/super-admin` | SUPER_ADMIN (AI controls) |
| Exam | `/exam`, `/exam/[examId]`, `/exam/cam-monitoring` | Students |

### Notes

- Role-scoped JWT keys in `src/lib/auth/token-storage.ts`
- Services wired: auth, students, schools, questions, ai
- No Redux/Zustand/React Query — React state + URL params
- School-admin / several super-admin non-AI panels still mock-backed

---

## 7. Backend Product API (NestJS)

- Global prefix: `/api`
- Port: `4000`
- CORS: open in development; `CORS_ORIGIN` in production
- ValidationPipe (whitelist + forbidNonWhitelisted)
- Global JwtAuthGuard + RolesGuard; `@Public()`, `@Roles(...)`
- Roles: `SUPER_ADMIN`, `SCHOOL_ADMIN`, `STUDENT`
- Seed scripts: `pnpm --filter @iq-olympiad/api seed:super-admin`, `seed:questions`
- Schema-on-write (no Prisma/SQL migrations)

**Payments / entitlements:** schemas + modules exist; **no HTTP payment controllers**. Entitlements used internally (e.g. mock-attempt gating).

---

## 8. Module-wise Functionality

| Module | Responsibility |
|--------|----------------|
| auth / users | Identity, JWT, RBAC, OTP (in-memory) |
| students | StudentProfile, photo upload, `/students/me` |
| schools | Registry, search by code, members/students |
| school-memberships | User↔School role binding |
| olympiads | Yearly competition cycles |
| registrations | Student enrollment |
| questions | Bank, versions, demo/live papers, cognitive submit |
| exams / exam-attempts | Official exams, versioning, attempt lifecycle |
| mock-tests / attempts | Practice assessments |
| payments | Schema only — Razorpay/Stripe/Manual enums |
| entitlements / consumptions | Internal grant/consume ledger |
| ai-engine | Bridge to FastAPI: generate, poll, import, distribute |

**Domain rules**

- Users hold global roles; school scope via `school_memberships`
- Exams reference question ObjectIds (not embedded stems)
- Exam/mock versions freeze snapshots for in-flight attempts
- AI staging (`ai_papers` / `ai_questions`) never overwrites product `questions` until Nest import/distribute

---

## 9. API Catalogue

### 9.1 NestJS (`/api`)

| Method & path | Auth | Purpose |
|---------------|------|---------|
| `POST /auth/register/student\|school\|super-admin` | Public* | Registration |
| `POST /auth/login`, `/login/student`, `/login/super-admin` | Public | Login |
| `POST /auth/otp/send\|verify` | Public | OTP |
| `GET /auth/me`, `POST /auth/password/change` | JWT | Profile / password |
| `GET/PATCH /students/me\|profile(+photo)` | STUDENT | Student profile |
| Schools / olympiads / registrations | Mixed roles | Domain CRUD/workflows |
| Questions CRUD + `demo`/`live` + `demo/submit` | Mixed | Bank & cognitive exam |
| Exams + `/exams/:id/attempts` | ADMIN/STUDENT | Official exams |
| Mock tests + attempts | ADMIN/STUDENT | Practice |
| `/ai/health\|status\|papers\|history\|generate-paper\|distribute\|import` | Public/ADMIN | AI bridge |
| payments HTTP | N/A | Not exposed |

### 9.2 FastAPI AI Engine

| Method & path | Auth | Purpose |
|---------------|------|---------|
| `GET /`, `/health` | Public | Health |
| `GET /api/papers`, `/api/papers/{id}` | Public | Catalog (no keys) |
| `POST /api/papers/generate` | `X-AI-Engine-Secret` | Async 50Q job |
| `GET /api/papers/generate/jobs/{job_id}` | Secret | Poll job |
| `POST /api/papers/generate/sync` | Secret | Blocking generate (debug) |
| `GET /api/papers/{id}/export` | Secret | Full export for Nest import |
| `GET /api/exams/latest\|{id}` | Public | Student-safe exam |
| `POST /api/exams/submit` | Public | Deterministic scoring |
| `GET /static/diagrams/*` | Public | Diagram PNGs |

---

## 10. Database (MongoDB `the_iq_olympiad`)

### Product collections

| Collection | Notes |
|------------|-------|
| `users` | email, passwordHash, roles[], phone, flags |
| `student_profiles` | 1:1 user, school, class 7–12, guardian, photo |
| `schools` | code, address, types, managedClasses, status |
| `school_memberships` | userId+schoolId unique |
| `olympiads` | academicYear, eligibleClasses, registration window |
| `olympiad_registrations` | studentId+olympiadId unique |
| `questions` | stem, options, cognitiveDomain, difficulty, diagramUrl, generation{} |
| `question_versions` | Immutable snapshots |
| `exams` / `exam_versions` | sections, question refs, schedule |
| `exam_attempts` | answers, sectionScores, lifecycle |
| `mock_tests` / versions / attempts | Practice analogues |
| `payments` | polymorphic referenceType/Id |
| `entitlements` / `entitlement_consumptions` | grant/consume ledger |
| `generated_exam_papers` | AI paper metadata, distributed status |
| `demo_exam_results` | Cognitive demo/live submission reviews |

### AI staging

- `ai_papers` — full ExamPaperSchema by `paper_id`
- `ai_questions` — per-paper canonical questions

### Qdrant

- Primary: `examiq_cognitive_knowledge` (768-d Gemini embeddings)
- Supporting: syllabus, past_papers, constructions (as present in storage)

---

## 11. AI Question Generation Pipeline

**Design:** Agent 1 drafts → G1–G7 veto → Agent 2 assembles/typesets (no math mutation) → Agent 3 scores without LLMs.

### Paper spec

- 50 questions: 10 × THINK / ANALYSE / SOLVE / DECIDE / CREATE
- Difficulty: 13 Easy / 25 Medium / 12 Hard
- Part A (THINK): ≥3 distinct visual kinds
- Answer-key anti-cycle dispersion rules

### Agents

| Agent | Role |
|-------|------|
| Agent 1 | Knowledge retrieval + MCQ draft; visual puzzles locked to deterministic blueprints |
| Gate Engine | Independent veto with diagnostics (G1–G7) |
| Cognitive Validator | Bounded LLM audit; cannot mutate answers or override SymPy fails |
| Agent 2 | Assemble paper; JSON + student PDF + answer-key PDF; Mongo staging |
| Agent 3 | Deterministic scoring |

### Gates

| Gate | Focus |
|------|--------|
| G1 Alignment | Section fidelity; reject rote trivia |
| G2 Solvability | SymPy / invariant proof |
| G3 Options | Single-truth A–D; no cop-outs |
| G4 Depth | Age ceiling; reject 1-step triviality |
| G5 Novelty | Fingerprint, Jaccard &lt; 0.62, Qdrant sim &lt; 0.88 |
| G6 Presentation | Diagram on disk, LaTeX, visual coherence |
| G7 Clarity | Anti-leakage, objective criteria |

Modes: `RAG_GROUNDED`, `HYBRID`, `MODEL_KNOWLEDGE`, `FALLBACK_DETERMINISTIC`.

---

## 12. Cross-Service Workflows

### AI paper lifecycle (Super Admin)

1. UI → Nest `POST /api/ai/generate-paper`
2. Nest → FastAPI with `X-AI-Engine-Secret` → `job_id`
3. Poll `GET /api/ai/generate-paper/jobs/:jobId`
4. Nest stores `generated_exam_papers`
5. `POST /api/ai/import/:paperId` — export + upsert product questions (`externalId` idempotent)
6. `POST /api/ai/distribute` — copy into live student exam set
7. Optional: `POST /api/ai/generate-and-import`

### Student cognitive exam (current UI)

- `GET /api/questions/demo` or `/live`
- Submit: `POST /api/questions/demo/submit`
- Results in `demo_exam_results`
- Diagrams via Nest `/static/diagrams/`

### Official olympiad exam (API-ready)

Controllers for exam attempts exist; **current student UI primarily uses demo/live**, not the full attempt lifecycle yet.

### External integrations

| Integration | Status |
|-------------|--------|
| Google Gemini | Live (generation + embeddings) |
| Payments (Razorpay/Stripe) | Enums/schema only |
| Email / SMS | Not integrated; OTP in-memory |
| Redis | Env placeholder |
| Object storage | Local Multer disk (`uploads/`) |

---

## 13. Local Setup

### Prerequisites

Node.js + pnpm 11+, Python 3.10+, MongoDB 6+/7, Gemini API key

### Product monorepo

```bash
cd Frontend/The_IQ_Olympiad
pnpm install
# Copy .env.example → .env and apps/api/.env.example → apps/api/.env
# Align MONGODB_URI, JWT_SECRET, CORS_ORIGIN, AI_ENGINE_URL, AI_ENGINE_SECRET
# apps/web: NEXT_PUBLIC_API_URL=http://localhost:4000
pnpm --filter @iq-olympiad/api seed:super-admin
pnpm --filter @iq-olympiad/api seed:questions
pnpm dev   # web :3000 + api :4000
```

### AI engine

```bash
cd AI_pipeline
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements-api.txt
# Also install generation deps used locally (Gemini, SymPy, PDF libs as needed)
# Copy .env.example → .env ; set GEMINI_API_KEY, MONGODB_*, AI_ENGINE_SECRET
uvicorn src.api.app:app --reload --host 0.0.0.0 --port 8000
```

Verify: Nest `GET /api/ai/health`

### Key env vars

**Nest (`apps/api/.env.example`)**  
`PORT`, `MONGODB_URI`, `JWT_SECRET`, `JWT_EXPIRES_IN`, `CORS_ORIGIN`, `AI_ENGINE_URL`, `AI_ENGINE_SECRET`, `AI_ENGINE_TIMEOUT_MS`

**AI (`AI_pipeline/.env.example`)**  
`GEMINI_API_KEY`, `QDRANT_PATH`, `MONGODB_URI`, `MONGODB_DB_NAME`, `AI_ENGINE_SECRET`

---

## 14. Deployment Considerations

- Scale web, Nest, AI, Mongo, Qdrant separately
- Production: strict `CORS_ORIGIN`, strong secrets, `NODE_ENV=production`
- Full paper generation can take **30–60+ minutes** — always use async jobs
- Persist `AI_pipeline/output_papers` and diagrams; Nest must resolve same diagrams root
- No checked-in Docker/K8s/Terraform; `packages/`, `infrastructure/`, `scripts/` are placeholders
- Never expose FastAPI `/export` or generate endpoints to browsers

---

## 15. Security & Reliability

- Argon2 password hashes; `passwordHash` excluded from default queries
- Student-facing endpoints strip answers/explanations
- Shared secret gates privileged AI operations
- ValidationPipe forbids unknown DTO properties
- AI prefers gate failures + retries over silent weak acceptance
- Idempotent imports via `externalId`; unique indexes on registrations/memberships/attempts

---

## 16. Maturity & Handoff Callouts

| Area | Maturity | Note |
|------|----------|------|
| Auth (Nest + web) | Strong | OTP in-memory only |
| Student profile / me | Strong | Wired |
| AI generate/distribute | Strong | Best live admin integration |
| Demo/live cognitive exam | Strong | questions + submit + diagrams + MediaPipe |
| Official exam-attempts APIs | API ready | UI still demo/live-centric |
| School-admin dashboard | Partial | Many panels mock-backed |
| Super-admin non-AI tabs | Partial | Often local mockData |
| Payments / email / SMS / Redis | Not productized | Placeholders |
| Shared packages / IaC / Docker | Placeholder | Empty folders |
| `docs/backend-architecture-analysis.md` | Outdated status | Good domain model; status lags controllers |

**Verify controllers under `apps/api/src/**/**.controller.ts` rather than older architecture-status claims.**

---

## 17. Appendix — Enumerations

| Domain | Values |
|--------|--------|
| UserRole | SUPER_ADMIN, SCHOOL_ADMIN, STUDENT |
| CognitiveDomain | THINK, ANALYSE, SOLVE, DECIDE, CREATE |
| QuestionStatus | DRAFT, APPROVED, REJECTED, ARCHIVED |
| Difficulty | EASY / MEDIUM / HARD (Nest); easy/medium/hard (AI) |
| PaymentProvider | RAZORPAY, STRIPE, MANUAL |
| Student classes | 7–12 |
| API envelope | `{ success: true, data: T }` |
| AI auth header | `X-AI-Engine-Secret` |
| Ports | Web 3000, Nest 4000, FastAPI 8000, Mongo 27017 |

---

*— End of Technical Knowledge Transfer Document —*
