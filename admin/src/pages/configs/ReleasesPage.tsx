import { Alert, Button, Table, message } from "antd";
import { useCallback, useEffect, useState } from "react";
import { configsApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { useAuth } from "@/auth/AuthContext";
import { DangerousConfirmModal } from "@/components/DangerousConfirmModal";
import { PageHeader } from "@/components/PageHeader";

export function ConfigReleasesPage() {
  const { hasPermission } = useAuth();
  const canRollback = hasPermission("config.releases.write");
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [rollbackRow, setRollbackRow] = useState<Row | null>(null);

  const reload = useCallback(() => {
    configsApi
      .releases()
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return (
    <div data-testid="config-releases-page">
      <PageHeader title="发布与回滚" status="IMPLEMENTED" />
      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 16 }}
        message="回滚会创建新的发布记录指向历史版本载荷，不会原地改写旧 release。"
      />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Table
        rowKey={(r) => String(pickField(r, "releaseId", "release_id"))}
        size="middle"
        dataSource={rows}
        columns={[
          {
            title: "releaseId",
            render: (_: unknown, r) => String(pickField(r, "releaseId", "release_id")),
          },
          {
            title: "configKey",
            render: (_: unknown, r) => String(pickField(r, "configKey", "config_key")),
          },
          { title: "version", render: (_: unknown, r) => String(pickField(r, "version")) },
          {
            title: "previous",
            render: (_: unknown, r) =>
              String(pickField(r, "previousVersion", "previous_version") ?? "—"),
          },
          {
            title: "publishedAt",
            render: (_: unknown, r) => String(pickField(r, "publishedAt", "published_at")),
          },
          {
            title: "changeReason",
            render: (_: unknown, r) => String(pickField(r, "changeReason", "change_reason") ?? "—"),
          },
          {
            title: "操作",
            render: (_: unknown, r) =>
              canRollback ? (
                <Button size="small" danger onClick={() => setRollbackRow(r)}>
                  回滚到此版本
                </Button>
              ) : null,
          },
        ]}
      />
      <DangerousConfirmModal
        open={!!rollbackRow}
        title="回滚配置"
        description={`将基于 release ${String(pickField(rollbackRow ?? {}, "releaseId", "release_id"))} 创建新发布`}
        confirmLabel="确认回滚"
        onCancel={() => setRollbackRow(null)}
        onConfirm={async (changeReason) => {
          if (!rollbackRow) return;
          try {
            await configsApi.rollback(
              String(pickField(rollbackRow, "releaseId", "release_id")),
              changeReason,
            );
            message.success("回滚已提交");
            setRollbackRow(null);
            reload();
          } catch (err) {
            message.error(err instanceof ApiError ? err.message : "回滚失败");
            throw err;
          }
        }}
      />
    </div>
  );
}
