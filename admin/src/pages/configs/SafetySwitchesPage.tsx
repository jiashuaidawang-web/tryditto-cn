import { Alert, Descriptions, Tag } from "antd";
import { useEffect, useState } from "react";
import { configsApi, safetyApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { PageHeader } from "@/components/PageHeader";

const HARD_GATES = [
  "paidCallsEnabled",
  "integrationMode",
  "publishesMatch",
  "productionRelease",
  "matchLabAdmitted",
  "semanticAccuracy",
];

export function SafetySwitchesPage() {
  const [gates, setGates] = useState<Row | null>(null);
  const [configs, setConfigs] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([safetyApi.gates(), configsApi.list()])
      .then(([g, c]) => {
        setGates(g);
        setConfigs(c);
      })
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  return (
    <div data-testid="safety-switches-page">
      <PageHeader title="安全开关" status="IMPLEMENTED" />
      <Alert
        type="warning"
        showIcon
        style={{ marginBottom: 16 }}
        message="硬门禁只读镜像"
        description="配置中心普通发布不能翻转 LEGACY_ONLY / paid-live / Match Lab admit / Production NO-GO。这些值来自环境与代码门禁。"
      />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Descriptions bordered size="small" column={1} style={{ marginBottom: 24 }}>
        {HARD_GATES.map((key) => (
          <Descriptions.Item key={key} label={key}>
            <Tag color="red">{String(gates?.[key] ?? "—")}</Tag>
            <span style={{ marginLeft: 8, color: "#64748b" }}>HARD_GATE · not editable via publish</span>
          </Descriptions.Item>
        ))}
      </Descriptions>
      <Alert
        type="info"
        showIcon
        message="可发布的动态开关"
        description={`当前注册配置项 ${configs.length} 个：${configs
          .map((r) => String(pickField(r, "configKey", "config_key")))
          .join(", ") || "（空）"}。请在「配置项」页创建草稿并发布。`}
      />
    </div>
  );
}
