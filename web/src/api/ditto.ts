import { useAuth } from '../landing/auth';
import { ApiError } from './http';

export interface DittoProposalCard {
  proposalId: string;
  proposalState: string;
  canonicalPredicate: string;
  proposalDigest: string;
  baseRevision: number;
  confirmationState: string;
}

export interface DittoMessage {
  messageId: string;
  role: string;
  text: string;
  sequence: number;
  executionMode?: string | null;
  quarantined?: boolean;
}

export interface DittoSession {
  sessionId: string;
  state: string;
  purpose: string;
  turnCount: number;
  maxTurns: number;
  sessionVersion: number;
  currentTarget?: string | null;
  notModelUnderstanding?: boolean;
  reply?: string;
  executionMode?: string;
  clarificationTarget?: string | null;
  messages?: DittoMessage[];
  proposals?: DittoProposalCard[];
  toolCalls?: Array<{ name?: string; outcome?: string; reason?: string }>;
  auditCode?: string | null;
  failureCode?: string | null;
  publishesMatch?: boolean;
  lateRejected?: boolean;
}

function parseDitto<T>(text: string): T {
  if (!text) return undefined as T;
  const quoted = text
    .replace(/"(proposalId|messageId|turnId)"\s*:\s*(-?\d+)/g, '"$1":"$2"')
    .replace(/(?<=[:[,]\s*)(-?\d{16,})(?=\s*[,}\]])/g, '"$1"');
  return JSON.parse(quoted) as T;
}

async function dittoHttp<T>(
  method: string,
  path: string,
  body?: object,
  idempotencyKey?: string,
): Promise<T> {
  const token = useAuth.getState().token;
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (idempotencyKey) headers['Idempotency-Key'] = idempotencyKey;
  const res = await fetch(path, {
    method,
    headers: body === undefined ? headers : { ...headers, 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  }).catch((e: unknown) => {
    throw new ApiError(0, 'NETWORK', e instanceof Error ? e.message : 'network error');
  });
  if (!res.ok) {
    const problem = (await res.json().catch(() => ({}))) as { code?: string; detail?: string; title?: string };
    throw new ApiError(res.status, problem.code ?? `HTTP_${res.status}`, problem.detail ?? problem.title ?? res.statusText);
  }
  return parseDitto<T>(await res.text());
}

export function listDittoSessions() {
  return dittoHttp<{ items: DittoSession[]; nextCursor: string | null }>(
    'GET',
    '/api/v5/me/ditto/sessions?purpose=ONBOARDING_EXTEND',
  );
}

export function getDittoSession(sessionId: string) {
  return dittoHttp<DittoSession>('GET', `/api/v5/me/ditto/sessions/${sessionId}`);
}

export function openDittoSession(idempotencyKey: string) {
  return dittoHttp<DittoSession>(
    'POST',
    '/api/v5/me/ditto/sessions',
    { purpose: 'ONBOARDING_EXTEND' },
    idempotencyKey,
  );
}

export function sendDittoMessage(sessionId: string, text: string, clientMessageId: string) {
  return dittoHttp<DittoSession>(
    'POST',
    `/api/v5/me/ditto/sessions/${sessionId}/messages`,
    { text, clientMessageId },
    clientMessageId,
  );
}

export function stopDittoSession(sessionId: string, idempotencyKey: string) {
  return dittoHttp<DittoSession>(
    'POST',
    `/api/v5/me/ditto/sessions/${sessionId}/stop`,
    undefined,
    idempotencyKey,
  );
}
