import { Tag } from "antd";

export type PageStatus = "IMPLEMENTED" | "READ_ONLY" | "DESIGN_ONLY" | "NOT_IMPLEMENTED";

const COLORS: Record<PageStatus, string> = {
  IMPLEMENTED: "blue",
  READ_ONLY: "cyan",
  DESIGN_ONLY: "gold",
  NOT_IMPLEMENTED: "default",
};

export function PageStatusTag({ status }: { status: PageStatus }) {
  return (
    <Tag color={COLORS[status]} data-testid="page-status">
      {status}
    </Tag>
  );
}
