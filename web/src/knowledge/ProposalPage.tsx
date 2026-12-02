import { useCallback, useEffect, useRef, useState } from 'react';
import { useParams } from 'react-router';
import {
  ApiError,
  confirmKnowledgeProposal,
  getKnowledgeProposal,
  rejectKnowledgeProposal,
  type KnowledgeProposal,
} from '../api';
import { pick, t, useLang } from '../i18n/lang';
import { AppScreen, PrimaryButton, TopBar, useGo, useToast } from '../app/ui';

const C = {
  title: t('Review proposal', '确认知识提案'),
  back: t('Back', '返回'),
  confirm: t('Confirm', '确认'),
  reject: t('Reject', '否定'),
  source: t('Source', '来源'),
  digest: t('Proposal digest', '提案摘要'),
  revision: t('Base revision', '基准修订'),
  fail: t('Could not update proposal', '提案更新失败'),
  stale: t('Knowledge changed — reloaded latest state', '知识已变化，已重新加载'),
  digestMismatch: t('Proposal content mismatch', '提案摘要不匹配'),
  saved: t('Saved', '已保存'),
  loading: t('Loading…', '加载中…'),
  notPending: t('This proposal is no longer pending', '该提案已不是待确认状态'),
  note: t(
    'Confirmation uses the server proposal body. The client cannot invent USER_CONFIRMED.',
    '确认绑定服务端提案正文。前端不能自行写成已确认。',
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
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<'confirm' | 'reject' | null>(null);
  const keys = useRef<{ confirm?: string; reject?: string }>({});

  const reload = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    try {
      setProposal(await getKnowledgeProposal(id));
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
    if (!proposal || !id) return;
    if (!keys.current[action]) keys.current[action] = opKey(action, id);
    setBusy(action);
    try {
      const fn = action === 'confirm' ? confirmKnowledgeProposal : rejectKnowledgeProposal;
      // baseRevision is the current knowledge revision head (CAS), returned by GET proposal.
      await fn(proposal.proposalId, proposal.baseRevision, proposal.proposalDigest, keys.current[action]!);
      showToast(pick(C.saved, lang));
      keys.current[action] = undefined;
      go('/knowledge');
    } catch (e) {
      if (e instanceof ApiError) {
        if (e.code === 'STALE_KNOWLEDGE') {
          showToast(pick(C.stale, lang));
          keys.current = {};
          await reload();
        } else if (e.code === 'PROPOSAL_DIGEST_MISMATCH') {
          showToast(pick(C.digestMismatch, lang));
          keys.current = {};
          await reload();
        } else {
          showToast(e.message || pick(C.fail, lang));
        }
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
      <div className="px-4 pb-24 pt-2">
        {loading && <p className="text-white/70">{pick(C.loading, lang)}</p>}
        {!loading && proposal && (
          <>
            <p className="mb-3 text-[13px] text-white/70">{pick(C.note, lang)}</p>
            <div className="app-card mb-4">
              <div className="text-[16px] font-medium text-white">{proposal.canonicalPredicate}</div>
              <div className="mt-1 text-[13px] text-white/70">
                {proposal.dimension} · {proposal.proposalState}
              </div>
              <pre className="mt-3 overflow-x-auto whitespace-pre-wrap break-all text-[12px] text-white/85">
                {JSON.stringify(proposal.candidate, null, 2)}
              </pre>
              <div className="mt-3 text-[12px] text-white/60">
                {pick(C.source, lang)}: {proposal.questionId ?? '—'}
              </div>
              <div className="mt-1 text-[12px] text-white/60">
                {pick(C.revision, lang)}: {proposal.baseRevision}
              </div>
              <div className="mt-1 break-all text-[11px] text-white/50">
                {pick(C.digest, lang)}: {proposal.proposalDigest}
              </div>
            </div>
            {proposal.proposalState === 'PENDING' ? (
              <div className="flex flex-col gap-3">
                <PrimaryButton disabled={busy !== null} onClick={() => void act('confirm')}>
                  {pick(C.confirm, lang)}
                </PrimaryButton>
                <button
                  type="button"
                  className="rounded-xl border border-white/30 px-4 py-3 text-white"
                  disabled={busy !== null}
                  onClick={() => void act('reject')}
                >
                  {pick(C.reject, lang)}
                </button>
              </div>
            ) : (
              <p className="text-white/70">{pick(C.notPending, lang)}</p>
            )}
          </>
        )}
        {toast}
      </div>
    </AppScreen>
  );
}
