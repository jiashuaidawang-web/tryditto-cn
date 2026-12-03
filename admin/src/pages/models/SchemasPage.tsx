import { Alert, Table, Tag } from "antd";
import { useEffect, useState } from "react";
import { promptsApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { PageHeader } from "@/components/PageHeader";

export function SchemasPage() {
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    promptsApi
      .schemas()
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  return (
    <div data-testid="schemas-page">
      <PageHeader title="输出 Schema" status="READ_ONLY" />
      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 16 }}
        message="只读镜像。不能通过 UI 放宽工具白名单。"
      />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Table
        rowKey={(r) =>
          `${String(pickField(r, "schemaId", "schema_id"))}@${String(pickField(r, "version"))}`
        }
        size="middle"
        dataSource={rows}
        columns={[
          {
            title: "schemaId",
            render: (_: unknown, r) => String(pickField(r, "schemaId", "schema_id")),
          },
          { title: "version", render: (_: unknown, r) => String(pickField(r, "version")) },
          { title: "digest", render: (_: unknown, r) => String(pickField(r, "digest")) },
          { title: "summary", render: (_: unknown, r) => String(pickField(r, "summary") ?? "—") },
          {
            title: "taskBinding",
            render: (_: unknown, r) => String(pickField(r, "taskBinding", "task_binding") ?? "—"),
          },
          {
            title: "semanticAccuracy",
            render: (_: unknown, r) => (
              <Tag color="orange">
                {String(pickField(r, "semanticAccuracy", "semantic_accuracy") ?? "UNRESOLVED")}
              </Tag>
            ),
          },
        ]}
      />
    </div>
  );
}
