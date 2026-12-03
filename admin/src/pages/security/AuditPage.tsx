import { Alert, Table } from "antd";
import { useEffect, useState } from "react";
import { auditApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { PageHeader } from "@/components/PageHeader";

export function SecurityAuditPage() {
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    auditApi
      .list({ limit: 100 })
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  return (
    <div data-testid="security-audit-page">
      <PageHeader title="操作审计" status="IMPLEMENTED" />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Table
        rowKey={(r) =>
          String(pickField(r, "eventId", "event_id", "auditId", "audit_id") ?? Math.random())
        }
        size="middle"
        dataSource={rows}
        data-testid="audit-table"
        columns={[
          {
            title: "time",
            render: (_: unknown, r) =>
              String(pickField(r, "recordedAt", "recorded_at", "createdAt", "created_at") ?? "—"),
          },
          {
            title: "adminId",
            render: (_: unknown, r) => String(pickField(r, "adminId", "admin_id") ?? "—"),
          },
          { title: "action", render: (_: unknown, r) => String(pickField(r, "action") ?? "—") },
          {
            title: "resource",
            render: (_: unknown, r) =>
              `${String(pickField(r, "resourceType", "resource_type") ?? "")}:${String(pickField(r, "resourceId", "resource_id") ?? "")}`,
          },
          {
            title: "result",
            render: (_: unknown, r) => String(pickField(r, "result", "outcome") ?? "—"),
          },
          {
            title: "reason",
            render: (_: unknown, r) =>
              String(pickField(r, "changeReason", "change_reason", "reason") ?? "—"),
          },
        ]}
      />
    </div>
  );
}
