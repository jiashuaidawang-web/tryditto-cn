import { Alert, Drawer, Table, Typography } from "antd";
import { useEffect, useState } from "react";
import { usersApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { PageHeader } from "@/components/PageHeader";

export function UsersPage() {
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [detail, setDetail] = useState<Row | null>(null);

  useEffect(() => {
    usersApi
      .list()
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  return (
    <div data-testid="users-page">
      <PageHeader title="用户管理" status="READ_ONLY" />
      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 16 }}
        message="最小脱敏列表"
        description="ADMIN-01 仅展示 maskedId / status / role。禁止代用户授权、确认或消费快照。"
      />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Table
        rowKey={(r) => String(pickField(r, "userId", "user_id") ?? Math.random())}
        size="middle"
        dataSource={rows}
        pagination={{ pageSize: 20 }}
        columns={[
          {
            title: "maskedId",
            dataIndex: "maskedId",
            render: (_: unknown, r) => String(pickField(r, "maskedId", "masked_id") ?? "—"),
          },
          {
            title: "status",
            dataIndex: "status",
            render: (_: unknown, r) => String(pickField(r, "status") ?? "—"),
          },
          {
            title: "role",
            dataIndex: "role",
            render: (_: unknown, r) => String(pickField(r, "role") ?? "—"),
          },
          {
            title: "createdAt",
            dataIndex: "createdAt",
            render: (_: unknown, r) => String(pickField(r, "createdAt", "created_at") ?? "—"),
          },
          {
            title: "consent",
            dataIndex: "consentStatus",
            render: (_: unknown, r) => String(pickField(r, "consentStatus", "consent_status") ?? "—"),
          },
        ]}
        onRow={(record) => ({
          onClick: () => {
            const id = pickField<number>(record, "userId", "user_id");
            if (id == null) return;
            usersApi
              .detail(id)
              .then(setDetail)
              .catch((err: unknown) =>
                setError(err instanceof ApiError ? err.message : "详情加载失败"),
              );
          },
          style: { cursor: "pointer" },
        })}
      />
      <Drawer
        title="用户详情（脱敏）"
        open={!!detail}
        onClose={() => setDetail(null)}
        width={420}
      >
        {detail ? (
          <Typography.Paragraph>
            <pre style={{ whiteSpace: "pre-wrap", fontSize: 12 }}>
              {JSON.stringify(detail, null, 2)}
            </pre>
          </Typography.Paragraph>
        ) : null}
      </Drawer>
    </div>
  );
}
