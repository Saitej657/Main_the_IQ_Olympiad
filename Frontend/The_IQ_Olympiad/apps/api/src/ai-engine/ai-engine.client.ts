import { request as httpRequest } from 'node:http';
import { request as httpsRequest } from 'node:https';

import {
  BadGatewayException,
  GatewayTimeoutException,
  Injectable,
  Logger,
  ServiceUnavailableException,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';

import type {
  AiGenerateResponse,
  AiGenerationJobResponse,
  AiHealthResponse,
  AiPaperExport,
  AiPaperSummary,
} from './dto/ai-engine.dto.js';

@Injectable()
export class AiEngineClient {
  private readonly logger = new Logger(AiEngineClient.name);

  constructor(private readonly configService: ConfigService) {}

  get baseUrl(): string {
    return (
      this.configService.get<string>('AI_ENGINE_URL')?.trim() ||
      'http://127.0.0.1:8000'
    ).replace(/\/$/, '');
  }

  private get secret(): string {
    return this.configService.get<string>('AI_ENGINE_SECRET')?.trim() || '';
  }

  /** A 50-question paper often runs 30–60 minutes before the first response byte. */
  private get timeoutMs(): number {
    const raw = this.configService.get<string>('AI_ENGINE_TIMEOUT_MS');
    const parsed = raw ? Number(raw) : 5_400_000;
    return Number.isFinite(parsed) && parsed > 0 ? parsed : 5_400_000;
  }

  async health(): Promise<AiHealthResponse> {
    return this.request<AiHealthResponse>('/health', { method: 'GET' });
  }

  async listPapers(limit = 50): Promise<AiPaperSummary[]> {
    return this.request<AiPaperSummary[]>(`/api/papers?limit=${limit}`, {
      method: 'GET',
    });
  }

  async getPaper(paperId: string): Promise<AiPaperSummary> {
    return this.request<AiPaperSummary>(
      `/api/papers/${encodeURIComponent(paperId)}`,
      { method: 'GET' },
    );
  }

  async startGeneratePaper(body: {
    title?: string;
    total_questions?: number;
    grade?: number;
    subject?: string;
    deterministic?: boolean;
  }): Promise<AiGenerationJobResponse> {
    return this.request<AiGenerationJobResponse>('/api/papers/generate', {
      method: 'POST',
      body,
      requireSecret: true,
    });
  }

  async getGeneratePaperJob(jobId: string): Promise<AiGenerationJobResponse> {
    return this.request<AiGenerationJobResponse>(
      `/api/papers/generate/jobs/${encodeURIComponent(jobId)}`,
      {
        method: 'GET',
        requireSecret: true,
      },
    );
  }

  /** Blocking generate — prefer startGeneratePaper + getGeneratePaperJob. */
  async generatePaper(body: {
    title?: string;
    total_questions?: number;
    grade?: number;
    subject?: string;
    deterministic?: boolean;
  }): Promise<AiGenerateResponse> {
    return this.request<AiGenerateResponse>('/api/papers/generate/sync', {
      method: 'POST',
      body,
      requireSecret: true,
    });
  }

  async exportPaper(paperId: string): Promise<AiPaperExport> {
    return this.request<AiPaperExport>(
      `/api/papers/${encodeURIComponent(paperId)}/export`,
      {
        method: 'GET',
        requireSecret: true,
      },
    );
  }

  private request<T>(
    path: string,
    options: {
      method: 'GET' | 'POST';
      body?: unknown;
      requireSecret?: boolean;
      /** Transient socket drops are common while the AI engine is under load. */
      retries?: number;
    },
  ): Promise<T> {
    const retries = options.retries ?? 4;
    return this.requestOnce<T>(path, options).catch(async (error: unknown) => {
      if (retries <= 0 || !this.isTransientTransportError(error)) {
        throw error;
      }
      const waitMs = 1500 * (5 - retries);
      this.logger.warn(
        `Transient AI engine error on ${path}; retrying in ${waitMs}ms (${retries} left)`,
      );
      await new Promise((r) => setTimeout(r, waitMs));
      return this.request<T>(path, { ...options, retries: retries - 1 });
    });
  }

  private requestOnce<T>(
    path: string,
    options: {
      method: 'GET' | 'POST';
      body?: unknown;
      requireSecret?: boolean;
    },
  ): Promise<T> {
    const target = new URL(`${this.baseUrl}${path}`);
    const body =
      options.body !== undefined ? JSON.stringify(options.body) : undefined;
    const headers: Record<string, string> = {
      Accept: 'application/json',
      Connection: 'close',
    };
    if (body !== undefined) {
      headers['Content-Type'] = 'application/json';
      headers['Content-Length'] = String(Buffer.byteLength(body));
    }
    if (options.requireSecret && this.secret) {
      headers['X-AI-Engine-Secret'] = this.secret;
    }

    const transport = target.protocol === 'https:' ? httpsRequest : httpRequest;
    const url = target.toString();

    return new Promise((resolve, reject) => {
      let settled = false;
      const finish = (value: T) => {
        if (settled) return;
        settled = true;
        resolve(value);
      };
      const fail = (error: Error) => {
        if (settled) return;
        settled = true;
        reject(error);
      };

      const req = transport(
        target,
        {
          method: options.method,
          headers,
          timeout: this.timeoutMs,
        },
        (res) => {
          const chunks: Buffer[] = [];
          res.on('data', (chunk: Buffer | string) => {
            chunks.push(Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk));
          });
          res.on('error', (error) => {
            fail(this.toTransportError(url, error));
          });
          res.on('end', () => {
            const raw = Buffer.concat(chunks).toString('utf8');
            const contentType = String(res.headers['content-type'] ?? '');
            let payload: unknown = raw;
            if (contentType.includes('application/json') && raw) {
              try {
                payload = JSON.parse(raw) as unknown;
              } catch {
                payload = raw;
              }
            }

            const status = res.statusCode ?? 500;
            if (status < 200 || status >= 300) {
              const detail =
                typeof payload === 'object' &&
                payload !== null &&
                'detail' in payload
                  ? String((payload as { detail: unknown }).detail)
                  : `AI engine returned HTTP ${status}`;
              this.logger.error(`AI engine error ${status} ${url}: ${detail}`);
              fail(new BadGatewayException(detail));
              return;
            }

            finish(payload as T);
          });
        },
      );

      req.on('timeout', () => {
        req.destroy();
        fail(
          new GatewayTimeoutException(
            `Question paper generation is still running and exceeded ${Math.round(this.timeoutMs / 60000)} minutes.`,
          ),
        );
      });
      req.on('error', (error) => {
        fail(this.toTransportError(url, error));
      });

      if (body !== undefined) {
        req.write(body);
      }
      req.end();
    });
  }

  private isTransientTransportError(error: unknown): boolean {
    if (!(error instanceof ServiceUnavailableException)) {
      return false;
    }
    const msg = String(
      (error as ServiceUnavailableException).message ?? error,
    ).toLowerCase();
    return (
      msg.includes('econnreset') ||
      msg.includes('econnrefused') ||
      msg.includes('epipe') ||
      msg.includes('etimedout') ||
      msg.includes('socket hang up') ||
      msg.includes('unreachable')
    );
  }

  private toTransportError(url: string, error: NodeJS.ErrnoException): Error {
    if (
      error instanceof BadGatewayException ||
      error instanceof GatewayTimeoutException ||
      error instanceof ServiceUnavailableException
    ) {
      return error;
    }

    const code = error.code ?? '';
    const message = error.message || String(error);
    this.logger.error(`AI engine request failed ${url}: ${code} ${message}`);

    if (code === 'ECONNREFUSED' || code === 'ENOTFOUND') {
      return new ServiceUnavailableException(
        `AI engine unreachable at ${this.baseUrl}. Start FastAPI on port 8000.`,
      );
    }

    return new ServiceUnavailableException(
      `AI engine request failed: ${message}`,
    );
  }
}
