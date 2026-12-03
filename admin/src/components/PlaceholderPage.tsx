import { Alert, Typography } from "antd";
import { PageHeader } from "./PageHeader";
import type { PageStatus } from "./PageStatusTag";

export function PlaceholderPage({
  title,
  status,
  message,
}: {
  title: string;
  status: PageStatus;
  message?: string;
}) {
  return (
    <div>
      <PageHeader title={title} status={status} />
      <Alert
        type={status === "DESIGN_ONLY" ? "warning" : "info"}
        showIcon
        message={status}
        description={
          message ??
          "此菜单仅保留信息架构占位。ADMIN-01 未接入业务控制面 API，不展示伪造的业务数据表。"
        }
      />
      <Typography.Paragraph type="secondary" style={{ marginTop: 16 }}>
        后续阶段实现前，请勿将此页状态误读为已上线能力。
      </Typography.Paragraph>
    </div>
  );
}
