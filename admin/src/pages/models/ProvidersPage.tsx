import { Alert, Button, Form, Input, InputNumber, Modal, Space, Switch, Table, message } from "antd";
import { useCallback, useEffect, useState } from "react";
import { providersApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { useAuth } from "@/auth/AuthContext";
import { PageHeader } from "@/components/PageHeader";

export function ProvidersPage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("model.providers.write");
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [editRow, setEditRow] = useState<Row | null>(null);
  const [form] = Form.useForm();
  const [editForm] = Form.useForm();

  const reload = useCallback(() => {
    providersApi
      .list()
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return (
    <div data-testid="providers-page">
      <PageHeader
        title="模型供应商"
        status="IMPLEMENTED"
        extra={
          canWrite ? (
            <Button type="primary" data-testid="provider-create-btn" onClick={() => setCreateOpen(true)}>
              新建供应商
            </Button>
          ) : null
        }
      />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Table
        rowKey={(r) => String(pickField(r, "providerId", "provider_id"))}
        size="middle"
        dataSource={rows}
        data-testid="providers-table"
        columns={[
          {
            title: "providerId",
            render: (_: unknown, r) => String(pickField(r, "providerId", "provider_id")),
          },
          {
            title: "name",
            render: (_: unknown, r) => String(pickField(r, "providerName", "provider_name")),
          },
          {
            title: "baseUrl",
            render: (_: unknown, r) => String(pickField(r, "baseUrl", "base_url")),
          },
          {
            title: "credentialRef",
            render: (_: unknown, r) => String(pickField(r, "credentialRef", "credential_ref")),
          },
          {
            title: "status",
            render: (_: unknown, r) => String(pickField(r, "status")),
          },
          {
            title: "enabled",
            render: (_: unknown, r) => String(pickField(r, "enabled")),
          },
          {
            title: "操作",
            render: (_: unknown, r) => {
              const id = String(pickField(r, "providerId", "provider_id"));
              if (!canWrite) return null;
              return (
                <Space>
                  <Button
                    size="small"
                    onClick={() => {
                      setEditRow(r);
                      editForm.setFieldsValue({
                        providerName: pickField(r, "providerName", "provider_name"),
                        baseUrl: pickField(r, "baseUrl", "base_url"),
                        credentialRef: pickField(r, "credentialRef", "credential_ref"),
                        timeoutMs: pickField(r, "timeoutMs", "timeout_ms"),
                        enabled: Boolean(pickField(r, "enabled")),
                        status: pickField(r, "status"),
                      });
                    }}
                  >
                    编辑
                  </Button>
                  <Button
                    size="small"
                    onClick={async () => {
                      try {
                        const res = await providersApi.connectTest(id);
                        message.success(
                          String(res.message ?? "offline/config-validation; not a live network test"),
                        );
                      } catch (err) {
                        message.error(err instanceof ApiError ? err.message : "测试失败");
                      }
                    }}
                  >
                    连接测试
                  </Button>
                </Space>
              );
            },
          },
        ]}
      />

      <Modal
        title="新建供应商"
        open={createOpen}
        onCancel={() => setCreateOpen(false)}
        destroyOnClose
        onOk={async () => {
          const values = await form.validateFields();
          try {
            await providersApi.create(values);
            message.success("已创建");
            setCreateOpen(false);
            form.resetFields();
            reload();
          } catch (err) {
            message.error(err instanceof ApiError ? err.message : "创建失败");
          }
        }}
      >
        <Form form={form} layout="vertical" initialValues={{ timeoutMs: 30000 }}>
          <Form.Item name="providerId" label="providerId" rules={[{ required: true }]}>
            <Input data-testid="provider-id-input" />
          </Form.Item>
          <Form.Item name="providerName" label="providerName" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="baseUrl" label="baseUrl" rules={[{ required: true }]}>
            <Input placeholder="https://..." />
          </Form.Item>
          <Form.Item name="credentialRef" label="credentialRef" rules={[{ required: true }]}>
            <Input placeholder="DITTO_..." />
          </Form.Item>
          <Form.Item name="timeoutMs" label="timeoutMs">
            <InputNumber style={{ width: "100%" }} min={1000} />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title={`编辑供应商 ${String(pickField(editRow ?? {}, "providerId", "provider_id") ?? "")}`}
        open={!!editRow}
        onCancel={() => setEditRow(null)}
        destroyOnClose
        onOk={async () => {
          if (!editRow) return;
          const id = String(pickField(editRow, "providerId", "provider_id"));
          const values = await editForm.validateFields();
          try {
            await providersApi.patch(id, values);
            message.success("已更新");
            setEditRow(null);
            reload();
          } catch (err) {
            message.error(err instanceof ApiError ? err.message : "更新失败");
          }
        }}
      >
        <Form form={editForm} layout="vertical">
          <Form.Item name="providerName" label="providerName">
            <Input />
          </Form.Item>
          <Form.Item name="baseUrl" label="baseUrl">
            <Input />
          </Form.Item>
          <Form.Item name="credentialRef" label="credentialRef">
            <Input />
          </Form.Item>
          <Form.Item name="timeoutMs" label="timeoutMs">
            <InputNumber style={{ width: "100%" }} min={1000} />
          </Form.Item>
          <Form.Item name="status" label="status">
            <Input />
          </Form.Item>
          <Form.Item name="enabled" label="enabled" valuePropName="checked">
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
