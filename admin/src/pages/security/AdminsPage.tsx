import { Alert, Button, Form, Input, Modal, Select, Table, Tag, message } from "antd";
import { useCallback, useEffect, useState } from "react";
import { iamApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { useAuth } from "@/auth/AuthContext";
import { DangerousConfirmModal } from "@/components/DangerousConfirmModal";
import { PageHeader } from "@/components/PageHeader";

const ROLES = ["SUPER_ADMIN", "AI_CONFIG_ADMIN", "BUDGET_ADMIN", "READ_ONLY", "SECURITY_AUDITOR"];

export function SecurityAdminsPage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("iam.admins.write");
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [disableRow, setDisableRow] = useState<Row | null>(null);
  const [form] = Form.useForm();

  const reload = useCallback(() => {
    iamApi
      .admins()
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return (
    <div data-testid="security-admins-page">
      <PageHeader
        title="管理员"
        status="IMPLEMENTED"
        extra={
          canWrite ? (
            <Button type="primary" onClick={() => setCreateOpen(true)}>
              新建管理员
            </Button>
          ) : null
        }
      />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Table
        rowKey={(r) => String(pickField(r, "adminId", "admin_id"))}
        size="middle"
        dataSource={rows}
        columns={[
          {
            title: "adminId",
            render: (_: unknown, r) => String(pickField(r, "adminId", "admin_id")),
          },
          { title: "username", render: (_: unknown, r) => String(pickField(r, "username")) },
          {
            title: "displayName",
            render: (_: unknown, r) => String(pickField(r, "displayName", "display_name")),
          },
          {
            title: "status",
            render: (_: unknown, r) => {
              const status = String(pickField(r, "status"));
              return <Tag color={status === "ACTIVE" ? "green" : "default"}>{status}</Tag>;
            },
          },
          {
            title: "roles",
            render: (_: unknown, r) => {
              const roles = (pickField<string[]>(r, "roles") ?? []) as string[];
              return roles.map((role) => <Tag key={role}>{role}</Tag>);
            },
          },
          {
            title: "操作",
            render: (_: unknown, r) => {
              if (!canWrite) return null;
              if (String(pickField(r, "status")) !== "ACTIVE") return null;
              return (
                <Button size="small" danger onClick={() => setDisableRow(r)}>
                  停用
                </Button>
              );
            },
          },
        ]}
      />

      <Modal
        title="新建管理员"
        open={createOpen}
        onCancel={() => setCreateOpen(false)}
        destroyOnClose
        onOk={async () => {
          const values = await form.validateFields();
          try {
            await iamApi.createAdmin(values);
            message.success("已创建");
            setCreateOpen(false);
            form.resetFields();
            reload();
          } catch (err) {
            message.error(err instanceof ApiError ? err.message : "创建失败");
          }
        }}
      >
        <Form form={form} layout="vertical" initialValues={{ roles: ["READ_ONLY"] }}>
          <Form.Item name="username" label="username" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="displayName" label="displayName">
            <Input />
          </Form.Item>
          <Form.Item name="password" label="password" rules={[{ required: true, min: 8 }]}>
            <Input.Password />
          </Form.Item>
          <Form.Item name="roles" label="roles" rules={[{ required: true }]}>
            <Select mode="multiple" options={ROLES.map((r) => ({ value: r }))} />
          </Form.Item>
        </Form>
      </Modal>

      <DangerousConfirmModal
        open={!!disableRow}
        title="停用管理员"
        description={`停用 ${String(pickField(disableRow ?? {}, "username"))}`}
        confirmLabel="确认停用"
        reasonRequired={false}
        onCancel={() => setDisableRow(null)}
        onConfirm={async () => {
          if (!disableRow) return;
          try {
            await iamApi.patchAdmin(Number(pickField(disableRow, "adminId", "admin_id")), {
              status: "DISABLED",
            });
            message.success("已停用");
            setDisableRow(null);
            reload();
          } catch (err) {
            message.error(err instanceof ApiError ? err.message : "停用失败");
            throw err;
          }
        }}
      />
    </div>
  );
}
