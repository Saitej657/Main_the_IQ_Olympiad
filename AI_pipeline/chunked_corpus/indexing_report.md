# Phase 2C: Qdrant Vector Indexing Audit Report

- **Indexed At**: `2026-09-23T09:46:41.796501+00:00`
- **Qdrant Collection**: `examiq_cognitive_knowledge`
- **Embedding Model**: `gemini-embedding-2`
- **Vector Dimensionality**: `768` (Explicitly configured)
- **Distance Metric**: `COSINE`
- **Total Indexed Points**: `4653`

## Cognitive Section Distribution in Qdrant

| Cognitive Section | Points Count | Purpose |
| :--- | :---: | :--- |
| **THINK** | 2466 | Visual/spatial reasoning & pattern puzzles |
| **SOLVE** | 1858 | Direct computation & mathematical problem solving |
| **ANALYSE** | 326 | Multi-step geometric deduction & word problems |
| **DECIDE** | 3 | Logical comparison, tabular data & language passages |
| **CREATE** | 0 | Geometric constructions & pattern generation |

## Sample Search Retrieval Validation

| Test Query | Top Hit Section | Top Hit Topic | Score |
| :--- | :---: | :---: | :---: |
| `triangle geometry right angle hypotenuse` | `ANALYSE` | `Geometry & Mensuration` | `0.6968` |
| `figure series completion missing pattern` | `THINK` | `General Knowledge & Assessment` | `0.7939` |
| `lcm and hcf numbers problem` | `SOLVE` | `LCM and HCF` | `0.7319` |
