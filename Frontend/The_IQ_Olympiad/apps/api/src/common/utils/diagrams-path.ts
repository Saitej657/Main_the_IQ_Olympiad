import { existsSync } from 'node:fs';
import { join, resolve } from 'node:path';

/**
 * Resolve the generated-diagrams folder for static serving.
 * Prefer DIAGRAMS_DIR; otherwise walk up from apps/api to repo output_papers/diagrams.
 */
export function getDiagramsRoot(): string {
  const configured = process.env.DIAGRAMS_DIR?.trim();
  if (configured) {
    return resolve(configured);
  }

  const candidates = [
    resolve(process.cwd(), 'output_papers', 'diagrams'),
    resolve(process.cwd(), '..', '..', '..', 'AI_pipeline', 'output_papers', 'diagrams'),
    resolve(process.cwd(), '..', '..', '..', '..', 'AI_pipeline', 'output_papers', 'diagrams'),
    resolve(process.cwd(), '..', '..', '..', '..', 'output_papers', 'diagrams'),
    resolve(process.cwd(), '..', '..', '..', 'output_papers', 'diagrams'),
    join('D:', 'main_IQ_Olympiad', 'AI_pipeline', 'output_papers', 'diagrams'),
  ];

  for (const candidate of candidates) {
    if (existsSync(candidate)) {
      return candidate;
    }
  }

  return candidates[1];
}
