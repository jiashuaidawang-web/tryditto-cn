import { Alert, Button, Form, Input, Modal, Table, Tag, message } from "antd";
import { useCallback, useEffect, useState } from "react";
import { modelsApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { useAuth } from "@/auth/AuthContext";
import { PageHeader } from "@/components/PageHeader";

export function ModelsPage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("model.models.write");
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState(false);
  const [form] = Form.useForm();

  const reload = useCallback(() => {
    modelsApi
      .list()
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return (
    <div data-testid="models-page">
      <PageHeader
        title="模型注册"
        status="IMPLEMENTED"
        extra={
          canWrite ? (
            <Button type="primary" onClick={() => setOpen(true)}>
              注册模型
            </Button>
          ) : null
        }
      />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Table
        rowKey={(r) => String(pickField(r, "modelId", "model_id"))}
        size="middle"
        dataSource={rows}
        columns={[
          {
            title: "modelId",
            render: (_: unknown, r) => String(pickField(r, "modelId", "model_id")),
          },
          {
            title: "providerId",
            render: (_: unknown, r) => String(pickField(r, "providerId", "provider_id")),
          },
          {
            title: "protocol",
            render: (_: unknown, r) => String(pickField(r, "protocolBinding", "protocol_binding")),
          },
          {
            title: "status",
            render: (_: unknown, r) => <Tag>{String(pickField(r, "status"))}</Tag>,
          },
          {
            title: "enabled",
            render: (_: unknown, r) => String(pickField(r, "enabled")),
          },
        ]}
      />
      <Modal
        title="注册模型"
        open={open}
        onCancel={() => setOpen(false)}
        destroyOnClose
        onOk={async () => {
          const values = await form.validateFields();
          try {
            await modelsApi.create({
              ...values,
              structuredOutputSupport: false,
              toolCallingSupport: false,
              streamSupport: false,
              embeddingSupport: false,
            });
            message.success("已创建草稿");
            setOpen(false);
            form.resetFields();
            reload();
          } catch (err) {
            message.error(err instanceof ApiError ? err.message : "创建失败");
          }
        }}
      >
        <Form form={form} layout="vertical" initialValues={{ protocolBinding: "OPENAI_CHAT_COMPLETIONS" }}>
          <Form.Item name="modelId" label="modelId" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="providerId" label="providerId" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="modelVersion" label="modelVersion">
            <Input />
          </Form.Item>
          <Form.Item name="protocolBinding" label="protocolBinding" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
