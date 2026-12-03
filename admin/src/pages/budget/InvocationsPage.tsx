import { Alert, Select, Space, Table, Tag } from "antd";
import { useEffect, useState } from "react";
import { budgetApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { PageHeader } from "@/components/PageHeader";

export function BudgetInvocationsPage() {
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [synthetic, setSynthetic] = useState<boolean | undefined>(undefined);

  useEffect(() => {
    budgetApi
      .invocations(synthetic)
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, [synthetic]);

  return (
    <div data-testid="budget-invocations-page">
      <PageHeader
        title="模型调用记录"
        status="READ_ONLY"
        extra={
          <Space>
            <Select
              allowClear
              placeholder="synthetic filter"
              style={{ width: 180 }}
              onChange={(v) => setSynthetic(v)}
              options={[
                { value: true, label: "SYNTHETIC only" },
                { value: false, label: "non-synthetic" },
              ]}
            />
          </Space>
        }
      />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Table
        rowKey={(r) => String(pickField(r, "invocationId", "invocation_id") ?? Math.random())}
        size="middle"
        dataSource={rows}
        columns={[
          {
            title: "invocationId",
            render: (_: unknown, r) => String(pickField(r, "invocationId", "invocation_id")),
          },
          {
            title: "task",
            render: (_: unknown, r) => String(pickField(r, "logicalTaskKey", "logical_task_key")),
          },
          {
            title: "provider",
            render: (_: unknown, r) => String(pickField(r, "providerId", "provider_id") ?? "—"),
          },
          {
            title: "route",
            render: (_: unknown, r) => String(pickField(r, "routeKey", "route_key") ?? "—"),
          },
          {
            title: "synthetic",
            render: (_: unknown, r) =>
              pickField(r, "synthetic") ? <Tag color="purple">SYNTHETIC</Tag> : <Tag>—</Tag>,
          },
          {
            title: "recordedAt",
            render: (_: unknown, r) => String(pickField(r, "recordedAt", "recorded_at")),
          },
        ]}
      />
    </div>
  );
}
