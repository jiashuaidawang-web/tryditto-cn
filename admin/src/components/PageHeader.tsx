import { Space, Typography } from "antd";
import type { ReactNode } from "react";
import { PageStatusTag, type PageStatus } from "./PageStatusTag";

export function PageHeader({
  title,
  status,
  extra,
}: {
  title: string;
  status: PageStatus;
  extra?: ReactNode;
}) {
  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        marginBottom: 16,
        gap: 12,
        flexWrap: "wrap",
      }}
    >
      <Space align="center" size={12}>
        <Typography.Title level={4} style={{ margin: 0 }}>
          {title}
        </Typography.Title>
        <PageStatusTag status={status} />
      </Space>
      {extra}
    </div>
  );
}
