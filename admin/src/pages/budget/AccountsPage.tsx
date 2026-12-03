import { Alert, Button, Form, InputNumber, Space, Table, Tag, message } from "antd";
import { useCallback, useEffect, useState } from "react";
import { budgetApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { useAuth } from "@/auth/AuthContext";
import { DangerousConfirmModal } from "@/components/DangerousConfirmModal";
import { PageHeader } from "@/components/PageHeader";

export function BudgetAccountsPage() {
  const { hasPermission } = useAuth();
  const canRevise = hasPermission("budget.accounts.revise_limit");
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [reviseRow, setReviseRow] = useState<Row | null>(null);
  const [blockRow, setBlockRow] = useState<Row | null>(null);
  const [newLimit, setNewLimit] = useState<number | null>(null);

  const reload = useCallback(() => {
    budgetApi
      .accounts()
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return (
    <div data-testid="budget-accounts-page">
      <PageHeader title="预算账户" status="IMPLEMENTED" />
      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 16 }}
        message="修订限额需要原因（ADMIN_ / DEV_TEST 前缀），且不会清零 consumed/unknown。"
      />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Table
        rowKey={(r) => String(pickField(r, "budgetKey", "budget_key"))}
        size="middle"
        dataSource={rows}
        columns={[
          {
            title: "budgetKey",
            render: (_: unknown, r) => String(pickField(r, "budgetKey", "budget_key")),
          },
          {
            title: "version",
            render: (_: unknown, r) => String(pickField(r, "budgetVersion", "budget_version")),
          },
          {
            title: "limit",
            render: (_: unknown, r) => String(pickField(r, "limitTokens", "limit_tokens")),
          },
          {
            title: "consumed",
            render: (_: unknown, r) => String(pickField(r, "consumedTokens", "consumed_tokens")),
          },
          {
            title: "unknown",
            render: (_: unknown, r) => String(pickField(r, "unknownTokens", "unknown_tokens")),
          },
          {
            title: "blocked",
            render: (_: unknown, r) =>
              pickField(r, "blocked") ? <Tag color="red">blocked</Tag> : <Tag>open</Tag>,
          },
          {
            title: "currency",
            render: (_: unknown, r) => {
              const cur = pickField(r, "currency");
              return cur ? String(cur) : <Tag>UNAVAILABLE</Tag>;
            },
          },
          {
            title: "操作",
            render: (_: unknown, r) => {
              if (!canRevise) return null;
              return (
                <Space>
                  <Button
                    size="small"
                    onClick={() => {
                      setReviseRow(r);
                      setNewLimit(Number(pickField(r, "limitTokens", "limit_tokens") ?? 0));
                    }}
                  >
                    修订限额
                  </Button>
                  <Button size="small" danger onClick={() => setBlockRow(r)}>
                    {pickField(r, "blocked") ? "解除封锁" : "封锁"}
                  </Button>
                </Space>
              );
            },
          },
        ]}
      />

      <DangerousConfirmModal
        open={!!reviseRow}
        title="修订预算限额"
        description={
          <div>
            <div>
              账户 {String(pickField(reviseRow ?? {}, "budgetKey", "budget_key"))} · 当前版本{" "}
              {String(pickField(reviseRow ?? {}, "budgetVersion", "budget_version"))}
            </div>
            <Form.Item label="newLimit" style={{ marginTop: 12, marginBottom: 0 }}>
              <InputNumber
                style={{ width: "100%" }}
                min={1}
                value={newLimit ?? undefined}
                onChange={(v) => setNewLimit(typeof v === "number" ? v : null)}
              />
            </Form.Item>
          </div>
        }
        confirmLabel="确认修订"
        reasonHint="原因必须以 ADMIN_ 或 DEV_TEST 开头"
        onCancel={() => setReviseRow(null)}
        onConfirm={async (reason) => {
          if (!reviseRow || newLimit == null) return;
          try {
            await budgetApi.reviseLimit(String(pickField(reviseRow, "budgetKey", "budget_key")), {
              expectedBudgetVersion: Number(
                pickField(reviseRow, "budgetVersion", "budget_version"),
              ),
              newLimit,
              reason,
            });
            message.success("限额已修订");
            setReviseRow(null);
            reload();
          } catch (err) {
            message.error(err instanceof ApiError ? err.message : "修订失败");
            throw err;
          }
        }}
      />

      <DangerousConfirmModal
        open={!!blockRow}
        title={pickField(blockRow ?? {}, "blocked") ? "解除预算封锁" : "封锁预算账户"}
        description={`账户 ${String(pickField(blockRow ?? {}, "budgetKey", "budget_key"))}`}
        confirmLabel="确认"
        reasonHint="建议使用 ADMIN_ 前缀"
        onCancel={() => setBlockRow(null)}
        onConfirm={async (reason) => {
          if (!blockRow) return;
          const blocked = !pickField(blockRow, "blocked");
          try {
            await budgetApi.setBlocked(String(pickField(blockRow, "budgetKey", "budget_key")), {
              blocked,
              reason,
            });
            message.success(blocked ? "已封锁" : "已解除封锁");
            setBlockRow(null);
            reload();
          } catch (err) {
            message.error(err instanceof ApiError ? err.message : "操作失败");
            throw err;
          }
        }}
      />
    </div>
  );
}
