import { Alert, Button, Form, Input, Modal, Space, Table, message } from "antd";
import { useCallback, useEffect, useState } from "react";
import { promptsApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { useAuth } from "@/auth/AuthContext";
import { DangerousConfirmModal } from "@/components/DangerousConfirmModal";
import { PageHeader } from "@/components/PageHeader";

export function PromptsPage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("model.prompts.write");
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [publishRow, setPublishRow] = useState<Row | null>(null);
  const [form] = Form.useForm();

  const reload = useCallback(() => {
    promptsApi
      .list()
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return (
    <div data-testid="prompts-page">
      <PageHeader
        title="Prompt 版本"
        status="IMPLEMENTED"
        extra={
          canWrite ? (
            <Button type="primary" onClick={() => setCreateOpen(true)}>
              新建草稿
            </Button>
          ) : null
        }
      />
      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 16 }}
        message="列表只展示元数据。正文是 overlay：草稿不影响运行时，发布也不能替换 PromptRegistry.SYSTEM、工具白名单或 M1/M2/M3。语义准确度 UNRESOLVED。输出 Schema 仍只读。"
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
          {
            title: "操作",
            render: (_: unknown, r) => {
              const promptKey = String(pickField(r, "promptKey", "prompt_key"));
              const version = String(pickField(r, "version"));
              const status = String(pickField(r, "status"));
              return (
                <Space>
                  <Button
                    size="small"
                    onClick={async () => {
                      try {
                        const detail = await promptsApi.version(promptKey, version);
                        Modal.info({
                          title: `${promptKey}@${version}`,
                          width: 640,
                          content: (
                            <pre style={{ whiteSpace: "pre-wrap" }}>
                              {String(detail.bodyText ?? detail.body_text ?? "")}
                            </pre>
                          ),
                        });
                      } catch (err) {
                        message.error(err instanceof ApiError ? err.message : "读取失败");
                      }
                    }}
                  >
                    正文
                  </Button>
                  {canWrite && (status === "DRAFT" || status === "VALIDATED" || status === "APPROVED") ? (
                    <Button size="small" onClick={() => setPublishRow(r)}>
                      发布
                    </Button>
                  ) : null}
                  {canWrite && status === "DRAFT" ? (
                    <Button
                      size="small"
                      onClick={async () => {
                        try {
                          await promptsApi.validate(promptKey, version);
                          message.success("已校验");
                          reload();
                        } catch (err) {
                          message.error(err instanceof ApiError ? err.message : "校验失败");
                        }
                      }}
                    >
                      校验
                    </Button>
                  ) : null}
                </Space>
              );
            },
          },
        ]}
      />

      <Modal
        title="新建 Prompt 草稿"
        open={createOpen}
        onCancel={() => setCreateOpen(false)}
        destroyOnClose
        onOk={async () => {
          const values = await form.validateFields();
          try {
            await promptsApi.createDraft(values.promptKey, {
              version: values.version,
              bodyText: values.bodyText,
              taskType: values.taskType,
              schemaId: values.schemaId,
            });
            message.success("草稿已创建，不影响运行时");
            setCreateOpen(false);
            form.resetFields();
            reload();
          } catch (err) {
            message.error(err instanceof ApiError ? err.message : "创建失败");
          }
        }}
      >
        <Form
          form={form}
          layout="vertical"
          initialValues={{
            promptKey: "ditto.chat",
            taskType: "ditto.chat",
            schemaId: "ditto-output-1",
            bodyText: "请澄清 {clarificationTarget}",
          }}
        >
          <Form.Item name="promptKey" label="promptKey" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="version" label="version" rules={[{ required: true }]}>
            <Input placeholder="ditto-chat-prompt-2" />
          </Form.Item>
          <Form.Item name="taskType" label="taskType" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="schemaId" label="schemaId" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="bodyText" label="bodyText" rules={[{ required: true }]}>
            <Input.TextArea rows={5} />
          </Form.Item>
          <Alert type="warning" showIcon message="只允许 {clarificationTarget}。${} 和 {{}} 会被拒绝。" />
        </Form>
      </Modal>

      <DangerousConfirmModal
        open={!!publishRow}
        title="发布 Prompt overlay"
        description="发布后的正文仍只是 overlay。local/ci/isolated 为 DEV_CONFIG_PUBLISH；正式审批不是语义验收。"
        confirmLabel="确认发布"
        onCancel={() => setPublishRow(null)}
        onConfirm={async (changeReason) => {
          if (!publishRow) return;
          const promptKey = String(pickField(publishRow, "promptKey", "prompt_key"));
          const draftVersion = String(pickField(publishRow, "version"));
          const published = rows.find(
            (r) =>
              String(pickField(r, "promptKey", "prompt_key")) === promptKey &&
              String(pickField(r, "status")) === "PUBLISHED",
          );
          const expectedCurrent = published ? String(pickField(published, "version")) : "";
          try {
            const res = await promptsApi.publish(promptKey, {
              expectedCurrent,
              draftVersion,
              changeReason,
            });
            message.success(`已发布 ${String(res.releaseKind ?? "")}，语义准确度 UNRESOLVED`);
            setPublishRow(null);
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
