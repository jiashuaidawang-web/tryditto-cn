import { useCallback, useEffect, useState } from 'react';
import {
  ApiError,
  getDittoSession,
  listDittoSessions,
  openDittoSession,
  sendDittoMessage,
  stopDittoSession,
  type DittoSession,
} from '../api';
import { pick, t, useLang } from '../i18n/lang';
import { AppScreen, PrimaryButton, TopBar, useGo, useToast } from './ui';

const C = {
  title: t('Message Ditto', '和见一面聊聊'),
  back: t('Back', '返回'),
  lead: t(
    'Ditto asks about your questionnaire. This is not a model understanding you, and nothing is saved as confirmed knowledge until you confirm it.',
    '见一面会就问卷里还没说清的地方问一句。这不是模型理解。你确认之前，不会写成已确认的资料。',
  ),
  start: t('Start', '开始对话'),
  restart: t('Start another conversation', '重新开始一段对话'),
  send: t('Send', '发送'),
  stop: t('Stop', '停止'),
  waiting: t('Waiting for the server…', '正在等服务器…'),
  stopped: t('This conversation is stopped.', '这段对话已停止。'),
  budget: t('The conversation stopped because the model budget is used up. Confirmed knowledge is unchanged.', '模型预算已用尽，对话停止。已经确认的资料没有变化。'),
  proposal: t('Ditto wants to check this understanding with you.', 'Ditto 想进一步确认你的想法。'),
  review: t('Review', '去确认'),
  notModel: t('Not a model understanding', '不是模型理解'),
  stub: t('Offline test reply, not a real model', '离线测试回复，不是真实模型'),
  quarantined: t('This message was set aside and will not update what Ditto knows.', '这条消息已单独收起，不会用来更新对你的理解。'),
  fail: t('Could not reach the server. Reloading the conversation.', '发送结果不确定，正在重新读取对话。'),
  empty: t('No conversation yet.', '还没有对话。'),
};

function newKey() {
  return crypto.randomUUID();
}

/** `/ditto` reads the server session. The browser does not confirm knowledge. */
export function DittoPage() {
  const lang = useLang();
  const go = useGo();
  const [toast, showToast] = useToast();
  const [session, setSession] = useState<DittoSession | null>(null);
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [openKey] = useState(newKey);
  const [stopKey] = useState(newKey);

  const apply = useCallback((next: DittoSession | null) => {
    setSession(next);
  }, []);

  const reload = useCallback(async (sessionId?: string) => {
    if (sessionId) {
      apply(await getDittoSession(sessionId));
      return;
    }
    const list = await listDittoSessions();
    setSession((current) => list.items[0] ?? current);
  }, [apply]);

  useEffect(() => {
    void reload().catch(() => showToast(pick(C.fail, lang)));
  }, [lang, reload, showToast]);

  async function start() {
    setBusy(true);
    try {
      const opened = await openDittoSession(session?.state === 'STOPPED' || session?.state === 'COMPLETED' ? newKey() : openKey);
      apply(await getDittoSession(opened.sessionId));
    } catch (e) {
      showToast(e instanceof ApiError ? e.message : pick(C.fail, lang));
      await reload().catch(() => undefined);
    } finally {
      setBusy(false);
    }
  }

  async function send() {
    if (!session || !text.trim()) return;
    const clientMessageId = newKey();
    const draft = text.trim();
    setText('');
    setBusy(true);
    try {
      const result = await sendDittoMessage(session.sessionId, draft, clientMessageId);
      apply(await getDittoSession(result.sessionId));
    } catch (e) {
      showToast(e instanceof ApiError ? e.message : pick(C.fail, lang));
      await reload(session.sessionId).catch(() => undefined);
    } finally {
      setBusy(false);
    }
  }

  async function stop() {
    if (!session) return;
    setBusy(true);
    try {
      await stopDittoSession(session.sessionId, stopKey);
      apply(await getDittoSession(session.sessionId));
    } catch (e) {
      showToast(e instanceof ApiError ? e.message : pick(C.fail, lang));
      await reload(session.sessionId).catch(() => undefined);
    } finally {
      setBusy(false);
    }
  }

  const closed = session?.state === 'STOPPED' || session?.state === 'COMPLETED' || session?.state === 'BUDGET_EXHAUSTED';
  const mode = session?.executionMode ?? session?.messages?.find((m) => m.role === 'ASSISTANT')?.executionMode;

  return (
    <AppScreen>
      <TopBar title={pick(C.title, lang)} onBack={() => go('/you')} backLabel={pick(C.back, lang)} />
      {toast}
      <div className="ob-scroll absolute inset-x-0 bottom-0 top-[80px] flex flex-col px-4 pb-6">
        <p className="mb-3 text-[14px] leading-5 text-white/80">{pick(C.lead, lang)}</p>
        <p className="mb-3 text-[12px] text-white/70" data-testid="ditto-mode">
          {mode === 'OFFLINE_STUB' ? pick(C.stub, lang) : pick(C.notModel, lang)}
        </p>
        {!session && (
          <PrimaryButton testId="ditto-start" disabled={busy} onClick={() => void start()}>
            {pick(C.start, lang)}
          </PrimaryButton>
        )}
        {session && (
          <div className="mb-3 flex flex-col gap-2" data-testid="ditto-transcript">
            {(session.messages ?? []).map((message) => (
              <p key={message.messageId} className="text-[14px] leading-5 text-white" data-testid="ditto-message">
                {message.role === 'USER' ? '' : ''}
                {message.text}
              </p>
            ))}
            {(session.proposals ?? []).filter((item) => item.proposalState === 'PENDING').map((item) => (
              <button
                key={item.proposalId}
                type="button"
                className="app-card text-left"
                data-testid="ditto-proposal"
                onClick={() => go(`/knowledge/proposals/${item.proposalId}`)}
              >
                <span className="block text-[14px] text-white">{pick(C.proposal, lang)}</span>
                <span className="mt-1 block text-[12px] text-white/70">{pick(C.review, lang)}</span>
              </button>
            ))}
          </div>
        )}
        {session?.state === 'STOPPED' && <p data-testid="ditto-stopped">{pick(C.stopped, lang)}</p>}
        {session?.state === 'BUDGET_EXHAUSTED' && <p data-testid="ditto-budget">{pick(C.budget, lang)}</p>}
        {session?.auditCode === 'PROMPT_QUARANTINED' && <p>{pick(C.quarantined, lang)}</p>}
        {busy && <p data-testid="ditto-waiting">{pick(C.waiting, lang)}</p>}
        {session && !closed && (
          <div className="mt-auto flex flex-col gap-2">
            <textarea
              className="min-h-[72px] rounded-lg bg-white/10 p-3 text-[14px] text-white"
              data-testid="ditto-input"
              value={text}
              onChange={(event) => setText(event.target.value)}
            />
            <PrimaryButton testId="ditto-send" disabled={busy || !text.trim()} onClick={() => void send()}>
              {pick(C.send, lang)}
            </PrimaryButton>
            <button type="button" className="text-[14px] text-white/80" data-testid="ditto-stop" disabled={busy} onClick={() => void stop()}>
              {pick(C.stop, lang)}
            </button>
          </div>
        )}
        {closed && (
          <PrimaryButton testId="ditto-restart" disabled={busy} onClick={() => void start()}>
            {pick(C.restart, lang)}
          </PrimaryButton>
        )}
        {!session && <p className="mt-4 text-[13px] text-white/60">{pick(C.empty, lang)}</p>}
      </div>
    </AppScreen>
  );
}
