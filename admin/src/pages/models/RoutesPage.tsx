import { Alert, Button, Form, Input, InputNumber, Modal, Select, Table, Tag, message } from "antd";
import { useCallback, useEffect, useState } from "react";
import { modelsApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { useAuth } from "@/auth/AuthContext";
import { PageHeader } from "@/components/PageHeader";

export function RoutesPage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("model.routes.write");
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState(false);
  const [form] = Form.useForm();

  const reload = useCallback(() => {
    modelsApi
      .listRoutes()
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return (
    <div data-testid="routes-page">
      <PageHeader
        title="任务路由"
        status="IMPLEMENTED"
        extra={
          canWrite ? (
            <Button type="primary" onClick={() => setOpen(true)}>
              写入路由
            </Button>
          ) : null
        }
      />
      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 16 }}
        message="ADMIN-01 仅允许 DETERMINISTIC / OFFLINE_STUB 执行模式"
      />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Table
        rowKey={(r) =>
          `${String(pickField(r, "routeId", "route_id"))}@${String(pickField(r, "version"))}`
        }
        size="middle"
        dataSource={rows}
        columns={[
          {
            title: "routeId",
            render: (_: unknown, r) => String(pickField(r, "routeId", "route_id")),
          },
          {
            title: "taskType",
            render: (_: unknown, r) => String(pickField(r, "taskType", "task_type")),
          },
          {
            title: "protocol",
            render: (_: unknown, r) => String(pickField(r, "protocol")),
          },
          {
            title: "version",
            render: (_: unknown, r) => String(pickField(r, "version")),
          },
          {
            title: "status",
            render: (_: unknown, r) => <Tag>{String(pickField(r, "status"))}</Tag>,
          },
        ]}
      />
      <Modal
        title="写入 / 更新路由"
        open={open}
        onCancel={() => setOpen(false)}
        destroyOnClose
        onOk={async () => {
          const values = await form.validateFields();
          try {
            await modelsApi.putRoute(values.routeKey, {
              taskType: values.taskType || values.routeKey,
              protocol: values.protocol,
              providerVersion: values.providerVersion,
              modelVersion: values.modelVersion,
              allowedExecutionModes: values.allowedExecutionModes,
              timeoutMs: values.timeoutMs,
              status: values.status,
              expectedVersion: values.expectedVersion,
            });
            message.success("路由已写入");
            setOpen(false);
            form.resetFields();
            reload();
          } catch (err) {
            message.error(err instanceof ApiError ? err.message : "写入失败");
          }
        }}
      >
        <Form
          form={form}
          layout="vertical"
          initialValues={{
            status: "DRAFT",
            allowedExecutionModes: ["DETERMINISTIC", "OFFLINE_STUB"],
            timeoutMs: 30000,
            protocol: "OPENAI_CHAT_COMPLETIONS",
          }}
        >
          <Form.Item name="routeKey" label="routeKey" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="taskType" label="taskType">
            <Input placeholder="默认等于 routeKey" />
          </Form.Item>
          <Form.Item name="protocol" label="protocol">
            <Input />
          </Form.Item>
          <Form.Item name="providerVersion" label="providerVersion">
            <Input />
          </Form.Item>
          <Form.Item name="modelVersion" label="modelVersion">
            <Input />
          </Form.Item>
          <Form.Item name="allowedExecutionModes" label="allowedExecutionModes">
            <Select mode="multiple" options={["DETERMINISTIC", "OFFLINE_STUB"].map((v) => ({ value: v }))} />
          </Form.Item>
          <Form.Item name="timeoutMs" label="timeoutMs">
            <InputNumber style={{ width: "100%" }} />
          </Form.Item>
          <Form.Item name="status" label="status">
            <Select options={["DRAFT", "PUBLISHED", "DISABLED"].map((v) => ({ value: v }))} />
          </Form.Item>
          <Form.Item name="expectedVersion" label="expectedVersion (CAS)">
            <InputNumber style={{ width: "100%" }} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
