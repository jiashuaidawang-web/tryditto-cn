import { Alert, Descriptions, Tag } from "antd";
import { useEffect, useState } from "react";
import { safetyApi, type Row } from "@/api/adminApi";
import { ApiError } from "@/api/http";
import { PageHeader } from "@/components/PageHeader";

export function SecurityGatesPage() {
  const [data, setData] = useState<Row | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    safetyApi
      .gates()
      .then(setData)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  return (
    <div data-testid="security-gates-page">
      <PageHeader title="安全门禁" status="READ_ONLY" />
      <Alert
        type="warning"
        showIcon
        style={{ marginBottom: 16 }}
        message="门禁只读。不可在此页点击开启付费调用或生产匹配。"
      />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Descriptions bordered size="small" column={1}>
        {data &&
          Object.entries(data).map(([k, v]) => (
            <Descriptions.Item key={k} label={k}>
              {k === "productionRelease" || k === "semanticAccuracy" ? (
                <Tag color="red">{String(v)}</Tag>
              ) : (
                String(v)
              )}
            </Descriptions.Item>
          ))}
      </Descriptions>
    </div>
  );
}
