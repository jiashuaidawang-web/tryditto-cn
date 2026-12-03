import { Alert, Button, Form, Input, InputNumber, Modal, Space, Table, message } from "antd";
import { useCallback, useEffect, useState } from "react";
import { configsApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { useAuth } from "@/auth/AuthContext";
import { DangerousConfirmModal } from "@/components/DangerousConfirmModal";
import { PageHeader } from "@/components/PageHeader";

export function ConfigsPage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("config.write");
  const canPublish = hasPermission("config.releases.write");
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [draftRow, setDraftRow] = useState<Row | null>(null);
  const [publishTarget, setPublishTarget] = useState<{
    configKey: string;
    draftVersion: number;
    expectedVersion: number;
  } | null>(null);
  const [lastDraft, setLastDraft] = useState<{ configKey: string; version: number; draftId: string } | null>(
    null,
  );
  const [form] = Form.useForm();

  const reload = useCallback(() => {
    configsApi
      .list()
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return (
    <div data-testid="configs-page">
      <PageHeader title="配置项" status="IMPLEMENTED" />
      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 16 }}
        message="草稿 → 校验 → 发布（CAS + Idempotency-Key）。硬门禁字段会被后端拒绝。"
      />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      {lastDraft ? (
        <Alert
          type="success"
          showIcon
          style={{ marginBottom: 16 }}
          data-testid="config-draft-created"
          message={`草稿已创建: ${lastDraft.draftId}`}
          action={
            canPublish ? (
              <Button
                size="small"
                type="primary"
                data-testid="config-publish-btn"
                onClick={() => {
                  const item = rows.find(
                    (r) => String(pickField(r, "configKey", "config_key")) === lastDraft.configKey,
                  );
                  setPublishTarget({
                    configKey: lastDraft.configKey,
                    draftVersion: lastDraft.version,
                    expectedVersion: Number(pickField(item ?? {}, "currentVersion", "current_version") ?? 0),
                  });
                }}
              >
                发布该草稿
              </Button>
            ) : null
          }
        />
      ) : null}
      <Table
        rowKey={(r) => String(pickField(r, "configKey", "config_key"))}
        size="middle"
        dataSource={rows}
        columns={[
          {
            title: "configKey",
            render: (_: unknown, r) => String(pickField(r, "configKey", "config_key")),
          },
          {
            title: "valueType",
            render: (_: unknown, r) => String(pickField(r, "valueType", "value_type")),
          },
          {
            title: "currentVersion",
            render: (_: unknown, r) =>
              String(pickField(r, "currentVersion", "current_version") ?? "—"),
          },
          {
            title: "description",
            render: (_: unknown, r) => String(pickField(r, "description") ?? "—"),
          },
          {
            title: "操作",
            render: (_: unknown, r) => (
              <Space>
                <Button
                  size="small"
                  onClick={async () => {
                    const key = String(pickField(r, "configKey", "config_key"));
                    try {
                      const eff = await configsApi.effective(key);
                      Modal.info({
                        title: `Effective: ${key}`,
                        width: 560,
                        content: (
                          <pre style={{ fontSize: 12, whiteSpace: "pre-wrap" }}>
                            {JSON.stringify(eff, null, 2)}
                          </pre>
                        ),
                      });
                    } catch (err) {
                      message.error(err instanceof ApiError ? err.message : "读取失败");
                    }
                  }}
                >
                  生效值
                </Button>
                {canWrite ? (
                  <Button size="small" onClick={() => setDraftRow(r)}>
                    新建草稿
                  </Button>
                ) : null}
              </Space>
            ),
          },
        ]}
      />

      <Modal
        title={`新建草稿 · ${String(pickField(draftRow ?? {}, "configKey", "config_key") ?? "")}`}
        open={!!draftRow}
        onCancel={() => setDraftRow(null)}
        destroyOnClose
        onOk={async () => {
          if (!draftRow) return;
          const values = await form.validateFields();
          const configKey = String(pickField(draftRow, "configKey", "config_key"));
          const payload: Row = { value: values.value };
          try {
            const res = await configsApi.createDraft(configKey, {
              payload,
              changeReason: values.changeReason,
            });
            const version = Number(res.version);
            const draftId = String(res.draftId ?? `${configKey}@${version}`);
            setLastDraft({ configKey, version, draftId });
            message.success(`草稿 ${draftId}`);
            try {
              await configsApi.validateDraft(configKey, draftId);
              message.success("草稿已校验");
            } catch {
              /* validate optional if already DRAFT */
            }
            setDraftRow(null);
            form.resetFields();
            reload();
          } catch (err) {
            message.error(err instanceof ApiError ? err.message : "创建草稿失败");
          }
        }}
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="value"
            label="payload.value"
            rules={[{ required: true, message: "需要 value" }]}
            extra="整数 / 布尔 / 字符串均可；硬门禁键会被拒绝"
          >
            <InputNumber style={{ width: "100%" }} />
          </Form.Item>
          <Form.Item name="changeReason" label="changeReason" rules={[{ required: true, min: 8 }]}>
            <Input.TextArea rows={2} data-testid="config-draft-reason" />
          </Form.Item>
        </Form>
      </Modal>

      <DangerousConfirmModal
        open={!!publishTarget}
        title="发布配置"
        description={
          publishTarget
            ? `发布 ${publishTarget.configKey} 草稿 v${publishTarget.draftVersion}（期望当前版本 ${publishTarget.expectedVersion}）`
            : undefined
        }
        confirmLabel="确认发布"
        onCancel={() => setPublishTarget(null)}
        onConfirm={async (changeReason) => {
          if (!publishTarget) return;
          try {
            const res = await configsApi.publish(publishTarget.configKey, {
              expectedVersion: publishTarget.expectedVersion,
              draftVersion: publishTarget.draftVersion,
              changeReason,
            });
            message.success(`已发布 releaseId=${String(res.releaseId ?? "")}`);
            setPublishTarget(null);
            setLastDraft(null);
            reload();
          } catch (err) {
            message.error(err instanceof ApiError ? err.message : "发布失败");
            throw err;
          }
        }}
      />
    </div>
  );
}
