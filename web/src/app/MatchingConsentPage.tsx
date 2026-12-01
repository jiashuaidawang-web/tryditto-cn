import { useCallback, useEffect, useState } from 'react';
import {
  getMatchingConsent,
  grantMatchingConsent,
  revokeMatchingConsent,
  type MatchingConsentView,
} from '../api';
import { Lock, ShieldOff } from '../components/icons';
import { pick, t, useLang } from '../i18n/lang';
import { AppScreen, PrimaryButton, TopBar, useGo, useToast } from './ui';

const C = {
  title: t('Matching permission', '匹配授权'),
  back: t('Back', '返回'),
  lead: t(
    'This is separate from account signup and the service terms. Ditto only considers you for matches while permission is granted.',
    '这和注册、服务条款不是一回事。只有你授权后，见一面才会把你放进匹配池。',
  ),
  status: t('Current status', '当前状态'),
  unknown: t('Not granted yet', '尚未授权'),
  granted: t('Granted', '已授权'),
  revoked: t('Revoked', '已撤回'),
  grant: t('Grant matching permission', '授权参与匹配'),
  revoke: t('Revoke matching permission', '撤回匹配授权'),
  note: t(
    'Revoking immediately stops new matching. It does not rewrite past dates or feedback.',
    '撤回后立即停止新的匹配，不会改写已经发生的约会或反馈。',
  ),
  version: t('Consent version {v}', '授权版本 {v}'),
  saved: t('Saved', '已保存'),
  fail: t('Could not update permission', '授权更新失败'),
};

function labelFor(status: string, lang: 'en' | 'zh') {
  if (status === 'GRANTED') return pick(C.granted, lang);
  if (status === 'REVOKED') return pick(C.revoked, lang);
  return pick(C.unknown, lang);
}

/** `/matching-consent` — S01 matching permission, not account terms. */
export function MatchingConsentPage() {
  const lang = useLang();
  const go = useGo();
  const [toast, showToast] = useToast();
  const [view, setView] = useState<MatchingConsentView | null>(null);
  const [busy, setBusy] = useState(false);

  const reload = useCallback(async () => {
    setView(await getMatchingConsent());
  }, []);

  useEffect(() => {
    void reload().catch(() => showToast(pick(C.fail, lang)));
  }, [reload, lang, showToast]);

  const run = async (action: () => Promise<MatchingConsentView>) => {
    if (busy) return;
    setBusy(true);
    try {
      setView(await action());
      showToast(pick(C.saved, lang));
    } catch {
      showToast(pick(C.fail, lang));
    } finally {
      setBusy(false);
    }
  };

  const status = view?.consentStatus ?? 'UNKNOWN';

  return (
    <AppScreen>
      <TopBar title={pick(C.title, lang)} onBack={() => go('/you')} backLabel={pick(C.back, lang)} />
      <div className="ob-scroll absolute inset-x-0 bottom-0 top-[80px] px-4 pb-10">
        <p className="text-[15px] leading-[22px] text-white/85">{pick(C.lead, lang)}</p>
        <div className="app-card mt-5 px-5 py-5">
          <div className="flex items-center gap-3">
            <span className="grid size-10 place-items-center rounded-full bg-white/15 text-white">
              {status === 'GRANTED' ? <Lock size={18} strokeWidth={1.7} /> : <ShieldOff size={18} strokeWidth={1.7} />}
            </span>
            <div>
              <div className="text-[13px] text-white/70">{pick(C.status, lang)}</div>
              <div className="text-[18px] font-semibold">{labelFor(status, lang)}</div>
              {view && (
                <div className="mt-1 text-[13px] text-white/65">
                  {pick(C.version, lang).replace('{v}', String(view.consentVersion))}
                </div>
              )}
            </div>
          </div>
          <p className="mt-4 text-[13px] leading-[18px] text-white/70">{pick(C.note, lang)}</p>
        </div>
        {status !== 'GRANTED' ? (
          <PrimaryButton tone="pink" className="mt-5" disabled={busy} onClick={() => void run(grantMatchingConsent)}>
            {pick(C.grant, lang)}
          </PrimaryButton>
        ) : (
          <PrimaryButton className="mt-5" disabled={busy} onClick={() => void run(revokeMatchingConsent)}>
            {pick(C.revoke, lang)}
          </PrimaryButton>
        )}
      </div>
      {toast}
    </AppScreen>
  );
}
