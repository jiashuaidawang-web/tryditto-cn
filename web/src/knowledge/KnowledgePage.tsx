import { useCallback, useEffect, useState, type ReactNode } from 'react';
import {
  ApiError,
  ingestOnboardingKnowledge,
  listKnowledgeClaims,
  listKnowledgeProposals,
  type KnowledgeClaim,
  type KnowledgeProposal,
} from '../api';
import { pick, t, useLang } from '../i18n/lang';
import { AppScreen, PrimaryButton, TopBar, useGo, useToast } from '../app/ui';
import { lifecycleLabel, predicateTitle, summarizeValue } from './knowledgeCopy';

const C = {
  title: t('Knowledge center', '知识中心'),
  back: t('Back', '返回'),
  lead: t(
    'What Ditto understands about you. Matching permission is separate from knowledge confirmation.',
    '见一面对你的理解。匹配授权与知识确认是两件不同的事。',
  ),
  confirmed: t('Confirmed', '已确认'),
  pending: t('Pending confirmation', '待确认'),
  rejected: t('Rejected', '已拒绝'),
  unknown: t('Unknown / clarify', '未知或待澄清'),
  conflicted: t('Conflicted', '有冲突'),
  superseded: t('No longer current', '已失效'),
  diagnostic: t('Diagnostic details', '诊断信息'),
  refresh: t('Refresh from answers', '从问卷刷新'),
  open: t('Review', '查看'),
  empty: t('No items yet. Answer onboarding questions first.', '暂无条目。请先完成或更新入驻问卷。'),
  fail: t('Could not load knowledge', '知识加载失败'),
  matchNote: t(
    'Confirmed knowledge still needs MATCH consent before match-purpose snapshots.',
    '已确认知识仍需匹配授权，才会进入匹配用途快照。',
  ),
  revision: t('Knowledge revision', '知识修订'),
};

function stateLabel(state: string, lang: 'en' | 'zh') {
  if (state === 'USER_CONFIRMED') return pick(C.confirmed, lang);
  if (state === 'USER_REJECTED') return pick(C.rejected, lang);
  if (state === 'UNCONFIRMED' || state === 'PENDING') return pick(C.pending, lang);
  return state;
}

/** `/knowledge` — trusted user knowledge center (R10-M2). */
export function KnowledgePage() {
  const lang = useLang();
  const go = useGo();
  const [toast, showToast] = useToast();
  const [claims, setClaims] = useState<KnowledgeClaim[]>([]);
  const [proposals, setProposals] = useState<KnowledgeProposal[]>([]);
  const [revision, setRevision] = useState(0);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const reload = useCallback(async () => {
    setLoading(true);
    try {
      const [c, p] = await Promise.all([listKnowledgeClaims(), listKnowledgeProposals()]);
      setClaims(c.items);
      setProposals(p.items);
      setRevision(c.knowledgeRevision ?? p.knowledgeRevision ?? 0);
    } catch {
      showToast(pick(C.fail, lang));
    } finally {
      setLoading(false);
    }
  }, [lang, showToast]);

  useEffect(() => {
    void reload();
  }, [reload]);

  async function refreshFromAnswers() {
    setBusy(true);
    try {
      await ingestOnboardingKnowledge();
      await reload();
      showToast(pick(C.refresh, lang));
    } catch (e) {
      showToast(e instanceof ApiError ? e.message : pick(C.fail, lang));
    } finally {
      setBusy(false);
    }
  }

  const pending = proposals.filter((p) => p.proposalState === 'PENDING');
  const rejected = proposals.filter((p) => p.proposalState === 'REJECTED');
  const confirmed = claims.filter(
    (c) =>
      c.confirmationState === 'USER_CONFIRMED' &&
      c.epistemicState !== 'CONFLICTED' &&
      (!c.lifecycleState || c.lifecycleState === 'ACTIVE'),
  );
  const retired = claims.filter(
    (c) => c.lifecycleState === 'SUPERSEDED' || c.lifecycleState === 'REVOKED' || c.lifecycleState === 'EXPIRED',
  );
  const conflicted = claims.filter((c) => c.epistemicState === 'CONFLICTED' || c.confirmationState === 'CONFLICTED');

  return (
    <AppScreen>
      <TopBar title={pick(C.title, lang)} onBack={() => go('/you')} backLabel={pick(C.back, lang)} />
      <div className="ob-scroll absolute inset-x-0 bottom-0 top-[80px] px-4 pb-10">
        <p className="mb-2 text-[14px] leading-5 text-white/80">{pick(C.lead, lang)}</p>
        <p className="mb-4 text-[12px] text-white/60">
          {pick(C.revision, lang)}: {revision}
        </p>
        <p className="mb-4 text-[12px] text-white/60">{pick(C.matchNote, lang)}</p>
        <PrimaryButton disabled={busy || loading} onClick={() => void refreshFromAnswers()}>
          {pick(C.refresh, lang)}
        </PrimaryButton>

        <Section title={pick(C.pending, lang)}>
          {pending.length === 0 && <Empty lang={lang} />}
          {pending.map((p) => (
            <button
              key={p.proposalId}
              type="button"
              className="app-card mb-2 w-full text-left"
              onClick={() => go(`/knowledge/proposals/${p.proposalId}`)}
            >
              <div data-testid="proposal-title" className="text-[15px] font-medium text-white">
                {predicateTitle(p.canonicalPredicate, lang)}
              </div>
              <div className="mt-1 text-[13px] text-white/85">
                {summarizeValue(p.candidate?.value, stringField(p.candidate, 'valueStatus'), lang)}
              </div>
              <div className="text-[12px] text-white/70">{stateLabel(p.proposalState, lang)}</div>
              <div className="mt-1 text-[12px] text-amber-200/90">{pick(C.open, lang)}</div>
            </button>
          ))}
        </Section>

        <Section title={pick(C.confirmed, lang)}>
          {confirmed.length === 0 && <Empty lang={lang} />}
          {confirmed.map((c) => (
            <div key={c.claimId} className="app-card mb-2">
              <div data-testid="claim-title" className="text-[15px] font-medium text-white">
                {predicateTitle(c.canonicalPredicate, lang)}
              </div>
              <div className="mt-1 text-[13px] text-white/85">
                {summarizeValue(c.objectText, c.valueStatus, lang)}
              </div>
              <div className="text-[12px] text-white/60">{lifecycleLabel(c.lifecycleState, lang)}</div>
            </div>
          ))}
        </Section>

        <Section title={pick(C.superseded, lang)}>
          {retired.length === 0 && <Empty lang={lang} />}
          {retired.map((c) => (
            <div key={c.claimId} className="app-card mb-2 opacity-80">
              <div className="text-[15px] text-white">{predicateTitle(c.canonicalPredicate, lang)}</div>
              <div className="mt-1 text-[13px] text-white/70">
                {summarizeValue(c.objectText, c.valueStatus, lang)}
              </div>
              <div className="text-[12px] text-white/60">{lifecycleLabel(c.lifecycleState, lang)}</div>
            </div>
          ))}
        </Section>

        <Section title={pick(C.rejected, lang)}>
          {rejected.length === 0 && <Empty lang={lang} />}
          {rejected.map((p) => (
            <div key={p.proposalId} className="app-card mb-2 opacity-80">
              <div className="text-[15px] text-white">{predicateTitle(p.canonicalPredicate, lang)}</div>
              <div className="text-[12px] text-white/60">{stateLabel(p.proposalState, lang)}</div>
            </div>
          ))}
        </Section>

        <Section title={pick(C.conflicted, lang)}>
          {conflicted.length === 0 && <Empty lang={lang} />}
          {conflicted.map((c) => (
            <div key={c.claimId} className="app-card mb-2">
              <div className="text-[15px] font-medium text-white">{predicateTitle(c.canonicalPredicate, lang)}</div>
              <div className="text-[12px] text-white/70">{summarizeValue(c.objectText, c.valueStatus, lang)}</div>
            </div>
          ))}
        </Section>

        <Section title={pick(C.unknown, lang)}>
          <p className="text-[13px] text-white/70">
            {pick(
              t(
                'Free-text answers stay as evidence until clarified. Missing answers stay unknown — not “no preference”.',
                '自由文本先保留为证据。缺失答案保持未知，不会被当成「无偏好」。',
              ),
              lang,
            )}
          </p>
        </Section>
        {toast}
      </div>
    </AppScreen>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mt-6">
      <h2 className="mb-2 text-[16px] font-semibold text-white">{title}</h2>
      {children}
    </section>
  );
}

function Empty({ lang }: { lang: 'en' | 'zh' }) {
  return <p className="text-[13px] text-white/50">{pick(C.empty, lang)}</p>;
}

function stringField(record: Record<string, unknown> | undefined, key: string): string | undefined {
  const value = record?.[key];
  return typeof value === 'string' ? value : undefined;
}
