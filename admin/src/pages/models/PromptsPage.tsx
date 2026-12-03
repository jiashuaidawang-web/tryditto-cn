import { Alert, Table } from "antd";
import { useEffect, useState } from "react";
import { promptsApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { PageHeader } from "@/components/PageHeader";

export function PromptsPage() {
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    promptsApi
      .list()
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  return (
    <div data-testid="prompts-page">
      <PageHeader title="Prompt 版本" status="IMPLEMENTED" />
      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 16 }}
        message="仅展示版本元数据与 digest；默认不返回完整 prompt body。"
      />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Table
        rowKey={(r) =>
          `${String(pickField(r, "promptKey", "prompt_key"))}@${String(pickField(r, "version"))}`
        }
        size="middle"
        dataSource={rows}
        columns={[
          {
            title: "promptKey",
            render: (_: unknown, r) => String(pickField(r, "promptKey", "prompt_key")),
          },
          { title: "version", render: (_: unknown, r) => String(pickField(r, "version")) },
          {
            title: "taskType",
            render: (_: unknown, r) => String(pickField(r, "taskType", "task_type")),
          },
          {
            title: "schemaId",
            render: (_: unknown, r) => String(pickField(r, "schemaId", "schema_id")),
          },
          {
            title: "bodyDigest",
            render: (_: unknown, r) => String(pickField(r, "bodyDigest", "body_digest")),
          },
          { title: "status", render: (_: unknown, r) => String(pickField(r, "status")) },
        ]}
      />
    </div>
  );
}
