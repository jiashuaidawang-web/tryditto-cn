import { Alert, Button, Form, Input, InputNumber, Modal, Select, Table, Tag, message } from "antd";
import { useCallback, useEffect, useState } from "react";
import { budgetApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { useAuth } from "@/auth/AuthContext";
import { DangerousConfirmModal } from "@/components/DangerousConfirmModal";
import { PageHeader } from "@/components/PageHeader";

export function BudgetPoliciesPage() {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("budget.policies.write");
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [publishRow, setPublishRow] = useState<Row | null>(null);
  const [form] = Form.useForm();

  const reload = useCallback(() => {
    budgetApi
      .policies()
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return (
    <div data-testid="budget-policies-page">
      <PageHeader
        title="预算策略"
        status="IMPLEMENTED"
        extra={
          canWrite ? (
            <Button type="primary" onClick={() => setCreateOpen(true)}>
              新建草稿
            </Button>
          ) : null
        }
      />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Table
        rowKey={(r) =>
          `${String(pickField(r, "policyId", "policy_id"))}@${String(pickField(r, "version"))}`
        }
        size="middle"
        dataSource={rows}
        columns={[
          {
            title: "policyId",
            render: (_: unknown, r) => String(pickField(r, "policyId", "policy_id")),
          },
          { title: "version", render: (_: unknown, r) => String(pickField(r, "version")) },
          {
            title: "status",
            render: (_: unknown, r) => <Tag>{String(pickField(r, "status"))}</Tag>,
          },
          { title: "digest", render: (_: unknown, r) => String(pickField(r, "digest") ?? "—") },
          {
            title: "操作",
            render: (_: unknown, r) => {
              if (!canWrite) return null;
              const status = String(pickField(r, "status"));
              if (status !== "DRAFT") return null;
              return (
                <Button size="small" onClick={() => setPublishRow(r)}>
                  发布
                </Button>
              );
            },
          },
        ]}
      />

      <Modal
        title="新建预算策略草稿"
        open={createOpen}
        onCancel={() => setCreateOpen(false)}
        destroyOnClose
        onOk={async () => {
          const values = await form.validateFields();
          try {
            await budgetApi.createPolicy({
              policyId: values.policyId,
              changeReason: values.changeReason,
              payload: {
                limitTokens: values.limitTokens,
                unit: "TOKENS",
                scopeType: values.scopeType,
                currency: "SYNTHETIC",
                metadata: { taskType: values.taskType },
              },
            });
            message.success("草稿已创建");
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
            policyId: "ditto.chat",
            limitTokens: 100000,
            scopeType: "USER_PURPOSE",
            taskType: "ditto.chat",
          }}
        >
          <Form.Item name="policyId" label="policyId" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="limitTokens" label="limitTokens" rules={[{ required: true }]}>
            <InputNumber style={{ width: "100%" }} min={1} precision={0} />
          </Form.Item>
          <Form.Item name="scopeType" label="scopeType" rules={[{ required: true }]}>
            <Select
              options={[
                { value: "USER_PURPOSE", label: "USER_PURPOSE" },
                { value: "GLOBAL_TASK", label: "GLOBAL_TASK" },
              ]}
            />
          </Form.Item>
          <Form.Item name="taskType" label="metadata.taskType" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Alert
            type="info"
            showIcon
            style={{ marginBottom: 12 }}
            message="unit 固定为 TOKENS，currency 为 SYNTHETIC。这不是真实金额。"
          />
          <Form.Item name="changeReason" label="changeReason" rules={[{ required: true, min: 8 }]}>
            <Input.TextArea rows={2} />
          </Form.Item>
        </Form>
      </Modal>

      <DangerousConfirmModal
        open={!!publishRow}
        title="发布预算策略"
        description={`将发布策略 ${String(pickField(publishRow ?? {}, "policyId", "policy_id"))} 版本 ${String(pickField(publishRow ?? {}, "version"))}`}
        confirmLabel="确认发布"
        reasonHint="发布需要 changeReason"
        onCancel={() => setPublishRow(null)}
        onConfirm={async (changeReason) => {
          if (!publishRow) return;
          const policyId = String(pickField(publishRow, "policyId", "policy_id"));
          const draftVersion = Number(pickField(publishRow, "version"));
          const published = rows.find(
            (r) =>
              String(pickField(r, "policyId", "policy_id")) === policyId &&
              String(pickField(r, "status")) === "PUBLISHED",
          );
          const expectedVersion = published ? Number(pickField(published, "version")) : 0;
          try {
            await budgetApi.publishPolicy(policyId, {
              expectedVersion,
              draftVersion,
              changeReason,
            });
            message.success("策略已发布");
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
