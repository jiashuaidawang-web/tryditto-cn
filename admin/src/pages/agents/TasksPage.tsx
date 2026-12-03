import { Alert, Drawer, Table, Typography } from "antd";
import { useEffect, useState } from "react";
import { tasksApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { PageHeader } from "@/components/PageHeader";

export function AgentsTasksPage() {
  const [rows, setRows] = useState<Row[]>([]);
  const [turns, setTurns] = useState<Row[]>([]);
  const [detail, setDetail] = useState<Row | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    tasksApi
      .sessions()
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  return (
    <div data-testid="agents-tasks-page">
      <PageHeader title="Message Ditto 任务查询" status="READ_ONLY" />
      <Alert
        type="warning"
        showIcon
        style={{ marginBottom: 16 }}
        message="只读任务面"
        description="不展示消息正文。禁止 restore / retry / mark-success / 重置预算。"
      />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Table
        rowKey={(r) => String(pickField(r, "sessionId", "session_id"))}
        size="middle"
        dataSource={rows}
        columns={[
          {
            title: "sessionId",
            render: (_: unknown, r) => String(pickField(r, "sessionId", "session_id")),
          },
          {
            title: "userId",
            render: (_: unknown, r) => String(pickField(r, "userId", "user_id", "owner_user_id")),
          },
          { title: "purpose", render: (_: unknown, r) => String(pickField(r, "purpose")) },
          { title: "state", render: (_: unknown, r) => String(pickField(r, "state")) },
          {
            title: "turns",
            render: (_: unknown, r) =>
              `${String(pickField(r, "turnCount", "turn_count"))}/${String(pickField(r, "maxTurns", "max_turns"))}`,
          },
          {
            title: "budgetKey",
            render: (_: unknown, r) => String(pickField(r, "budgetKey", "budget_key") ?? "—"),
          },
          {
            title: "createdAt",
            render: (_: unknown, r) => String(pickField(r, "createdAt", "created_at")),
          },
        ]}
        onRow={(record) => ({
          onClick: async () => {
            const sid = String(pickField(record, "sessionId", "session_id"));
            try {
              const [session, turnRows] = await Promise.all([
                tasksApi.session(sid),
                tasksApi.turns(sid),
              ]);
              setDetail(session);
              setTurns(turnRows);
            } catch (err) {
              setError(err instanceof ApiError ? err.message : "详情加载失败");
            }
          },
          style: { cursor: "pointer" },
        })}
      />
      <Drawer
        title="会话详情（无消息正文）"
        open={!!detail}
        width={640}
        onClose={() => {
          setDetail(null);
          setTurns([]);
        }}
      >
        {detail ? (
          <>
            <Typography.Paragraph>
              messageBodiesOmitted = {String(detail.messageBodiesOmitted ?? true)}
            </Typography.Paragraph>
            <pre style={{ fontSize: 12, whiteSpace: "pre-wrap" }}>
              {JSON.stringify(
                {
                  sessionId: pickField(detail, "sessionId", "session_id"),
                  state: pickField(detail, "state"),
                  purpose: pickField(detail, "purpose"),
                  commands: detail.commands,
                },
                null,
                2,
              )}
            </pre>
            <Typography.Title level={5}>Turns</Typography.Title>
            <Table
              size="small"
              rowKey={(r) => String(pickField(r, "turnId", "turn_id"))}
              dataSource={turns}
              pagination={false}
              columns={[
                {
                  title: "turnId",
                  render: (_: unknown, r) => String(pickField(r, "turnId", "turn_id")),
                },
                { title: "state", render: (_: unknown, r) => String(pickField(r, "state")) },
                {
                  title: "mode",
                  render: (_: unknown, r) =>
                    String(pickField(r, "executionMode", "execution_mode")),
                },
                {
                  title: "failure",
                  render: (_: unknown, r) =>
                    String(pickField(r, "failureCode", "failure_code") ?? "—"),
                },
              ]}
            />
          </>
        ) : null}
      </Drawer>
    </div>
  );
}
