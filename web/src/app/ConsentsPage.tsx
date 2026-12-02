import { useCallback, useEffect, useRef, useState } from 'react';
import {
  ApiError,
  getConsentPolicy,
  listPurposeConsents,
  putPurposeConsent,
  type ConsentPolicyView,
  type PurposeConsentView,
  type PurposeName,
} from '../api';
import { Lock, ShieldOff } from '../components/icons';
import { pick, t, useLang } from '../i18n/lang';
import { AppScreen, PrimaryButton, TopBar, useGo, useToast } from './ui';

const C = {
  title: t('Consent center', '授权中心'),
  back: t('Back', '返回'),
  lead: t(
    'Matching, personal learning, and global training are separate decisions. Revoking one does not revoke the others.',
    '匹配、个人学习与全局训练是彼此独立的决定。撤回其中一项不会自动撤回其他项。',
  ),
  match: t('Matching permission', '匹配授权'),
  matchSub: t('Managed on the existing matching-consent page. Not dual-written here.', '在既有匹配授权页管理，这里不会双写。'),
  learning: t('Personal learning', '个人学习授权'),
  learningSub: t('Allow Ditto to learn from your own data for you only.', '允许见一面用你自己的数据为你本人学习。'),
  training: t('Global model training', '全局训练授权'),
  trainingSub: t('Allow your own scoped data for future training datasets. Formal training stays off.', '允许你的指定范围数据进入未来训练集。正式训练仍关闭。'),
  processing: t('Model processing', '模型处理权限'),
  processingSub: t('Allow model pipelines to process your profile text. Not export, matching, or training.', '允许模型流水线处理你的资料文本。不等于导出、匹配或训练。'),
  unknown: t('Not granted yet', '尚未授权'),
  granted: t('Granted', '已授权'),
  revoked: t('Revoked', '已撤回'),
  openMatch: t('Open matching permission', '打开匹配授权'),
  grant: t('Grant', '授权'),
  revoke: t('Revoke', '撤回'),
  policy: t('Policy statement (DEV/TEST)', '政策声明（开发/测试）'),
  scopes: t('Allowed data scopes', '允许的数据范围'),
  note: t(
    'Not a formal legal compliance certification. Network failure is not treated as success.',
    '这不是正式法律合规认证。网络失败不会被当成授权成功。',
  ),
  confirmRevoke: t('Revoke this purpose now?', '确定撤回该用途授权？'),
  saved: t('Saved', '已保存'),
  fail: t('Could not update consent', '授权更新失败'),
  conflict: t('Idempotency or policy conflict', '幂等或政策冲突'),
  reload: t('Reloaded server state', '已重新读取服务器状态'),
  policyLoadFail: t('Policy load failed — revoke still available', '政策加载失败 — 仍可撤回已有授权'),
  loading: t('Loading…', '加载中…'),
  retry: t('Retry', '重试'),
};

function labelFor(status: string, lang: 'en' | 'zh') {
  if (status === 'GRANTED') return pick(C.granted, lang);
  if (status === 'REVOKED') return pick(C.revoked, lang);
  return pick(C.unknown, lang);
}

function titleFor(purpose: string, lang: 'en' | 'zh') {
  if (purpose === 'MATCH') return pick(C.match, lang);
  if (purpose === 'PERSONAL_LEARNING') return pick(C.learning, lang);
  if (purpose === 'GLOBAL_MODEL_TRAINING') return pick(C.training, lang);
  if (purpose === 'MODEL_PROCESSING') return pick(C.processing, lang);
  return purpose;
}

function subFor(purpose: string, lang: 'en' | 'zh') {
  if (purpose === 'MATCH') return pick(C.matchSub, lang);
  if (purpose === 'PERSONAL_LEARNING') return pick(C.learningSub, lang);
  if (purpose === 'GLOBAL_MODEL_TRAINING') return pick(C.trainingSub, lang);
  if (purpose === 'MODEL_PROCESSING') return pick(C.processingSub, lang);
  return '';
}

type Writable = Exclude<PurposeName, 'MATCH'>;

function newOpKey(purpose: Writable, status: 'GRANTED' | 'REVOKED') {
  const id =
    typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID()
      : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
  return `consents-${purpose}-${status}-${id}`;
}

/** `/consents` — purpose-specific consent center (R10-M1-FINAL). */
export function ConsentsPage() {
  const lang = useLang();
  const go = useGo();
  const [toast, showToast] = useToast();
  const [items, setItems] = useState<PurposeConsentView[]>([]);
  const [policies, setPolicies] = useState<Partial<Record<Writable, ConsentPolicyView>>>({});
  const [policyErrors, setPolicyErrors] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(false);
  const opKeys = useRef<Partial<Record<string, string>>>({});

  const reload = useCallback(async () => {
    setLoading(true);
    setLoadError(false);
    try {
      const page = await listPurposeConsents();
      setItems(page.items);
      const next: Partial<Record<Writable, ConsentPolicyView>> = {};
      let anyPolicyFail = false;
      for (const purpose of ['PERSONAL_LEARNING', 'GLOBAL_MODEL_TRAINING', 'MODEL_PROCESSING'] as Writable[]) {
        try {
          next[purpose] = await getConsentPolicy(purpose);
        } catch {
          anyPolicyFail = true;
        }
      }
      setPolicies(next);
      setPolicyErrors(anyPolicyFail);
      if (anyPolicyFail) showToast(pick(C.policyLoadFail, lang));
    } catch {
      setLoadError(true);
      showToast(pick(C.fail, lang));
      throw new Error('reload failed');
    } finally {
      setLoading(false);
    }
  }, [lang, showToast]);

  useEffect(() => {
    void reload().catch(() => undefined);
  }, [reload]);

  const runWritable = async (purpose: Writable, status: 'GRANTED' | 'REVOKED') => {
    if (busy) return;
    if (status === 'REVOKED' && !window.confirm(pick(C.confirmRevoke, lang))) return;

    const policy = policies[purpose];
    if (status === 'GRANTED' && !policy) {
      showToast(pick(C.fail, lang));
      return;
    }

    const attemptKey = `${purpose}:${status}`;
    if (!opKeys.current[attemptKey]) {
      opKeys.current[attemptKey] = newOpKey(purpose, status);
    }
    const key = opKeys.current[attemptKey]!;

    setBusy(purpose);
    try {
      if (status === 'GRANTED') {
        await putPurposeConsent(purpose, status, policy!.policyVersion, policy!.statementDigest, key);
      } else {
        // Revoke does not require latest policy text — omit client policy fields.
        await putPurposeConsent(purpose, status, undefined, undefined, key);
      }
      delete opKeys.current[attemptKey];
      await reload();
      showToast(pick(C.saved, lang));
    } catch (e) {
      // Keep same op key for network retry of this attempt; clear only on success.
      try {
        await reload();
      } catch {
        /* keep prior UI */
      }
      if (e instanceof ApiError && (e.code === 'IDEMPOTENCY_CONFLICT' || e.code === 'CONSENT_POLICY_MISMATCH')) {
        showToast(pick(C.conflict, lang));
      } else {
        showToast(pick(C.fail, lang));
      }
    } finally {
      setBusy(null);
    }
  };

  return (
    <AppScreen>
      <TopBar title={pick(C.title, lang)} onBack={() => go('/you')} backLabel={pick(C.back, lang)} />
      <div className="ob-scroll absolute inset-x-0 bottom-0 top-[80px] px-4 pb-10">
        <p className="text-[15px] leading-[22px] text-white/85">{pick(C.lead, lang)}</p>
        <p className="mt-2 text-[13px] leading-[18px] text-white/65">{pick(C.note, lang)}</p>
        {loading && <p className="mt-4 text-[13px] text-white/70">{pick(C.loading, lang)}</p>}
        {loadError && (
          <PrimaryButton className="mt-4" onClick={() => void reload().catch(() => undefined)}>
            {pick(C.retry, lang)}
          </PrimaryButton>
        )}
        {policyErrors && (
          <p className="mt-3 text-[13px] text-amber-200/90">{pick(C.policyLoadFail, lang)}</p>
        )}
        <div className="mt-5 flex flex-col gap-4">
          {items.map((item) => {
            const status = item.status ?? 'UNKNOWN';
            const purpose = item.purpose;
            const policy = purpose === 'MATCH' ? null : policies[purpose as Writable];
            return (
              <div key={purpose} className="app-card px-5 py-5">
                <div className="flex items-start gap-3">
                  <span className="grid size-10 place-items-center rounded-full bg-white/15 text-white">
                    {status === 'GRANTED' ? <Lock size={18} strokeWidth={1.7} /> : <ShieldOff size={18} strokeWidth={1.7} />}
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="text-[18px] font-semibold">{titleFor(purpose, lang)}</div>
                    <div className="mt-1 text-[13px] text-white/70">{labelFor(status, lang)}</div>
                    <p className="mt-2 text-[13px] leading-[18px] text-white/70">{subFor(purpose, lang)}</p>
                    {policy && (
                      <div className="mt-3 rounded-[10px] bg-black/20 px-3 py-3 text-[12px] leading-[17px] text-white/75">
                        <div className="font-medium text-white/90">{pick(C.policy, lang)}</div>
                        <p className="mt-1 whitespace-pre-wrap">{policy.statementText}</p>
                        <div className="mt-2 opacity-80">
                          {pick(C.scopes, lang)}: {(policy.allowedDataScopes ?? []).join(', ') || '—'}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
                {purpose === 'MATCH' ? (
                  <PrimaryButton tone="pink" className="mt-4" onClick={() => go('/matching-consent')}>
                    {pick(C.openMatch, lang)}
                  </PrimaryButton>
                ) : status !== 'GRANTED' ? (
                  <PrimaryButton
                    tone="pink"
                    className="mt-4"
                    disabled={busy === purpose || !policy}
                    onClick={() => void runWritable(purpose as Writable, 'GRANTED')}
                  >
                    {pick(C.grant, lang)}
                  </PrimaryButton>
                ) : (
                  <PrimaryButton
                    className="mt-4"
                    disabled={busy === purpose}
                    onClick={() => void runWritable(purpose as Writable, 'REVOKED')}
                  >
                    {pick(C.revoke, lang)}
                  </PrimaryButton>
                )}
              </div>
            );
          })}
        </div>
      </div>
      {toast}
    </AppScreen>
  );
}
