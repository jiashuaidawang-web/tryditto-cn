import { Alert, Col, Row, Statistic, Tag, Typography } from "antd";
import { useEffect, useState } from "react";
import { overviewApi, type Row as OverviewRow } from "@/api/adminApi";
import { ApiError } from "@/api/http";
import { PageHeader } from "@/components/PageHeader";

export function OverviewPage() {
  const [data, setData] = useState<OverviewRow | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    overviewApi
      .get()
      .then((body) => {
        if (!cancelled) setData(body);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(err instanceof ApiError ? err.message : "加载失败");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div data-testid="overview-page">
      <PageHeader title="运营总览" status="IMPLEMENTED" />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Alert
        type="warning"
        showIcon
        style={{ marginBottom: 16 }}
        message="Production Release = NO-GO"
        description={`Semantic Accuracy = ${String(data?.semanticAccuracy ?? "UNRESOLVED")} · productEffectiveness = ${String(data?.productEffectiveness ?? "NOT_RUN")} · matchLabAdmitted = ${String(data?.matchLabAdmitted ?? false)}`}
      />
      <Row gutter={[16, 16]}>
        <Col xs={12} md={6}>
          <Statistic title="用户数" value={Number(data?.users ?? 0)} />
        </Col>
        <Col xs={12} md={6}>
          <Statistic title="Ditto 会话" value={Number(data?.dittoSessions ?? 0)} />
        </Col>
        <Col xs={12} md={6}>
          <Statistic title="Ditto 回合" value={Number(data?.dittoTurns ?? 0)} />
        </Col>
        <Col xs={12} md={6}>
          <Statistic title="失败回合" value={Number(data?.failedTurns ?? 0)} />
        </Col>
        <Col xs={12} md={6}>
          <Statistic title="预算账户" value={Number(data?.budgetAccounts ?? 0)} />
        </Col>
        <Col xs={12} md={6}>
          <Statistic title="合成调用" value={Number(data?.syntheticInvocations ?? 0)} />
        </Col>
        <Col xs={12} md={6}>
          <Statistic
            title="待确认提案"
            value={
              data?.pendingProposals === "NO_DATA"
                ? "NO_DATA"
                : Number(data?.pendingProposals ?? 0)
            }
          />
        </Col>
      </Row>
      <Typography.Paragraph style={{ marginTop: 24 }} type="secondary">
        integrationMode=<Tag>{String(data?.integrationMode ?? "—")}</Tag>
        paidCallsEnabled=<Tag>{String(data?.paidCallsEnabled ?? "—")}</Tag>
        publishesMatch=<Tag>{String(data?.publishesMatch ?? false)}</Tag>
      </Typography.Paragraph>
    </div>
  );
}
