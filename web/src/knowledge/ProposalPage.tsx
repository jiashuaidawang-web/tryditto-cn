import { useCallback, useEffect, useRef, useState } from 'react';
import { useParams } from 'react-router';
import {
  ApiError,
  confirmKnowledgeProposal,
  getKnowledgeProposal,
  listKnowledgeProposals,
  rejectKnowledgeProposal,
  type KnowledgeProposal,
} from '../api';
import { pick, t, useLang } from '../i18n/lang';
import { AppScreen, PrimaryButton, TopBar, useGo, useToast } from '../app/ui';
import { predicateTitle, questionTitle, summarizeValue } from './knowledgeCopy';

const C = {
  title: t('Review proposal', '确认知识提案'),
  back: t('Back', '返回'),
  confirm: t('Confirm', '确认'),
  reject: t('Reject', '否定'),
  source: t('Source', '来源'),
  digest: t('Proposal digest', '提案摘要'),
  createdAt: t('Proposal base revision', '提案创建时修订'),
  head: t('Current revision sent to server', '提交的当前修订'),
  fail: t('Could not update proposal', '提案更新失败'),
  stale: t('Knowledge changed — reloaded latest state', '知识已变化，已重新加载'),
  digestMismatch: t('Proposal content mismatch', '提案摘要不匹配'),
  network: t('Network failed. Nothing was saved.', '网络失败，没有写入成功'),
  saved: t('Saved', '已保存'),
  loading: t('Loading…', '加载中…'),
  notPending: t('This proposal is no longer pending', '该提案已不是待确认状态'),
  server: t('Server response', '服务器返回'),
  summary: t('What this says', '这项内容'),
  diagnostic: t('Diagnostic details', '诊断信息'),
  note: t(
    'Confirmation uses the server proposal body. Matching consent is not this confirmation.',
    '确认绑定服务端提案正文。匹配授权不等于这次确认。',
  ),
};

function opKey(action: 'confirm' | 'reject', proposalId: string) {
  const id =
    typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID()
      : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
  return `knowledge-${action}-${proposalId}-${id}`;
}

/** `/knowledge/proposals/:id` */
export function ProposalPage() {
  const { id } = useParams();
  const lang = useLang();
  const go = useGo();
  const [toast, showToast] = useToast();
  const [proposal, setProposal] = useState<KnowledgeProposal | null>(null);
  const [headRevision, setHeadRevision] = useState<number | null>(null);
  const [decision, setDecision] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<'confirm' | 'reject' | null>(null);
  const keys = useRef<{ confirm?: string; reject?: string }>({});

  const reload = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    setDecision(null);
    try {
      const [one, list] = await Promise.all([getKnowledgeProposal(id), listKnowledgeProposals()]);
      setProposal(one);
      setHeadRevision(list.knowledgeRevision);
    } catch (e) {
      showToast(e instanceof ApiError ? e.message : pick(C.fail, lang));
      setProposal(null);
    } finally {
      setLoading(false);
    }
  }, [id, lang, showToast]);

  useEffect(() => {
    void reload();
  }, [reload]);

  async function act(action: 'confirm' | 'reject') {
    if (!proposal || !id || headRevision == null) return;
    if (!keys.current[action]) keys.current[action] = opKey(action, id);
    setBusy(action);
    try {
      const fn = action === 'confirm' ? confirmKnowledgeProposal : rejectKnowledgeProposal;
      const body = await fn(id, headRevision, proposal.proposalDigest, keys.current[action]!);
      setDecision(body);
      keys.current[action] = undefined;
      showToast(pick(C.saved, lang));
    } catch (e) {
      if (e instanceof ApiError && (e.code === 'NETWORK' || e.status === 0)) {
        showToast(pick(C.network, lang));
      } else if (e instanceof ApiError && e.code === 'STALE_KNOWLEDGE') {
        showToast(pick(C.stale, lang));
        keys.current = {};
        await reload();
      } else if (e instanceof ApiError && e.code === 'PROPOSAL_DIGEST_MISMATCH') {
        showToast(pick(C.digestMismatch, lang));
        keys.current = {};
        await reload();
      } else if (e instanceof ApiError) {
        showToast(e.message || pick(C.fail, lang));
      } else {
        showToast(pick(C.fail, lang));
      }
    } finally {
      setBusy(null);
    }
  }

  return (
    <AppScreen>
      <TopBar title={pick(C.title, lang)} onBack={() => go('/knowledge')} backLabel={pick(C.back, lang)} />
      <div className="ob-scroll absolute inset-x-0 bottom-0 top-[80px] px-4 pb-10">
        {loading && <p className="text-white/70">{pick(C.loading, lang)}</p>}
        {!loading && proposal && (
          <>
            <p className="mb-3 text-[13px] text-white/70">{pick(C.note, lang)}</p>
            <div className="app-card mb-4">
              <div data-testid="proposal-title" className="text-[16px] font-medium text-white">
                {predicateTitle(proposal.canonicalPredicate, lang)}
              </div>
              <div className="mt-1 text-[13px] text-white/70">{proposal.proposalState}</div>
              <p className="mt-3 text-[12px] text-white/60">{pick(C.summary, lang)}</p>
              <p className="mt-1 text-[15px] text-white">
                {summarizeValue(
                  proposal.candidate?.value,
                  typeof proposal.candidate?.valueStatus === 'string' ? proposal.candidate.valueStatus : undefined,
                  lang,
                )}
              </p>
              <div className="mt-3 text-[12px] text-white/60">
                {pick(C.source, lang)}: {questionTitle(proposal.questionId, lang)}
              </div>
              <div className="mt-1 text-[12px] text-white/60">
                {pick(C.createdAt, lang)}: {proposal.baseRevision}
              </div>
              <div className="mt-1 text-[12px] text-white/60">
                {pick(C.head, lang)}: {headRevision ?? '—'}
              </div>
              <details className="mt-3">
                <summary className="cursor-pointer text-[12px] text-white/50">{pick(C.diagnostic, lang)}</summary>
                <pre className="mt-2 overflow-x-auto whitespace-pre-wrap break-all text-[11px] text-white/60">
                  {JSON.stringify(proposal.candidate, null, 2)}
                </pre>
                <div className="mt-1 break-all text-[11px] text-white/50">
                  {pick(C.digest, lang)}: {proposal.proposalDigest}
                </div>
              </details>
            </div>
            {decision && (
              <pre
                data-testid="server-body"
                className="mb-4 overflow-x-auto whitespace-pre-wrap break-all rounded-[12px] bg-black/25 p-3 text-[12px] text-white"
              >
                {pick(C.server, lang)}
                {'\n'}
                {JSON.stringify(decision, null, 2)}
              </pre>
            )}
            {!decision && proposal.proposalState === 'PENDING' ? (
              <div className="flex flex-col gap-3">
                <PrimaryButton disabled={busy !== null || headRevision == null} onClick={() => void act('confirm')}>
                  {pick(C.confirm, lang)}
                </PrimaryButton>
                <button
                  type="button"
                  className="rounded-xl border border-white/30 px-4 py-3 text-white disabled:opacity-40"
                  disabled={busy !== null || headRevision == null}
                  onClick={() => void act('reject')}
                >
                  {pick(C.reject, lang)}
                </button>
              </div>
            ) : (
              !decision && <p className="text-white/70">{pick(C.notPending, lang)}</p>
            )}
          </>
        )}
        {toast}
      </div>
    </AppScreen>
  );
}
