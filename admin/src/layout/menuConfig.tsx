import {
  ClusterOutlined,
  ControlOutlined,
  DashboardOutlined,
  ExperimentOutlined,
  FundOutlined,
  HeartOutlined,
  RobotOutlined,
  SafetyCertificateOutlined,
  SettingOutlined,
  ThunderboltOutlined,
  UserOutlined,
} from "@ant-design/icons";
import type { ReactNode } from "react";
import type { PageStatus } from "@/components/PageStatusTag";

export type NavItem = {
  key: string;
  label: string;
  path?: string;
  icon?: ReactNode;
  children?: NavItem[];
  status?: PageStatus;
};

/** Exactly 12 L1 labels — locked by ADMIN-UI-DESIGN. */
export const L1_MENUS: NavItem[] = [
  {
    key: "overview",
    label: "运营总览",
    path: "/overview",
    icon: <DashboardOutlined />,
    status: "IMPLEMENTED",
  },
  {
    key: "users",
    label: "用户管理",
    path: "/users",
    icon: <UserOutlined />,
    status: "READ_ONLY",
  },
  {
    key: "user-intel",
    label: "用户智能管理",
    path: "/user-intel",
    icon: <ExperimentOutlined />,
    status: "NOT_IMPLEMENTED",
  },
  {
    key: "relation-intel",
    label: "关系智能管理",
    path: "/relation-intel",
    icon: <HeartOutlined />,
    status: "NOT_IMPLEMENTED",
  },
  {
    key: "match-decision",
    label: "匹配决策管理",
    path: "/match-decision",
    icon: <ClusterOutlined />,
    status: "NOT_IMPLEMENTED",
  },
  {
    key: "date-ops",
    label: "约会运营管理",
    path: "/date-ops",
    icon: <ThunderboltOutlined />,
    status: "DESIGN_ONLY",
  },
  {
    key: "learning-intel",
    label: "学习智能管理",
    path: "/learning-intel",
    icon: <FundOutlined />,
    status: "NOT_IMPLEMENTED",
  },
  {
    key: "models",
    label: "AI 模型中心",
    icon: <RobotOutlined />,
    children: [
      { key: "models-providers", label: "供应商", path: "/models/providers", status: "IMPLEMENTED" },
      { key: "models-registry", label: "模型注册", path: "/models", status: "IMPLEMENTED" },
      { key: "models-routes", label: "任务路由", path: "/models/routes", status: "IMPLEMENTED" },
      { key: "models-prompts", label: "Prompt 版本", path: "/models/prompts", status: "IMPLEMENTED" },
      { key: "models-schemas", label: "输出 Schema", path: "/models/schemas", status: "READ_ONLY" },
    ],
  },
  {
    key: "budget",
    label: "模型预算中心",
    icon: <ControlOutlined />,
    children: [
      { key: "budget-policies", label: "预算策略", path: "/budget/policies", status: "IMPLEMENTED" },
      { key: "budget-accounts", label: "预算账户", path: "/budget/accounts", status: "IMPLEMENTED" },
      { key: "budget-invocations", label: "调用记录", path: "/budget/invocations", status: "READ_ONLY" },
    ],
  },
  {
    key: "agents",
    label: "Agent 与任务中心",
    icon: <ClusterOutlined />,
    children: [
      { key: "agents-tasks", label: "Message Ditto 任务", path: "/agents/tasks", status: "READ_ONLY" },
    ],
  },
  {
    key: "configs",
    label: "系统配置中心",
    icon: <SettingOutlined />,
    children: [
      { key: "configs-list", label: "配置项", path: "/configs", status: "IMPLEMENTED" },
      { key: "configs-releases", label: "发布与回滚", path: "/configs/releases", status: "IMPLEMENTED" },
      {
        key: "configs-safety",
        label: "安全开关",
        path: "/configs/safety-switches",
        status: "IMPLEMENTED",
      },
    ],
  },
  {
    key: "security",
    label: "安全与审计中心",
    icon: <SafetyCertificateOutlined />,
    children: [
      { key: "sec-admins", label: "管理员", path: "/security/admins", status: "IMPLEMENTED" },
      { key: "sec-roles", label: "角色权限", path: "/security/roles", status: "IMPLEMENTED" },
      { key: "sec-audit", label: "操作审计", path: "/security/audit", status: "IMPLEMENTED" },
      { key: "sec-gates", label: "安全门禁", path: "/security/gates", status: "READ_ONLY" },
    ],
  },
];

export function findBreadcrumb(pathname: string): string[] {
  for (const item of L1_MENUS) {
    if (item.path && pathname.startsWith(item.path)) {
      return [item.label];
    }
    if (item.children) {
      for (const child of item.children) {
        if (child.path && pathname.startsWith(child.path)) {
          return [item.label, child.label];
        }
      }
    }
  }
  if (pathname === "/" || pathname === "/overview") return ["运营总览"];
  return [];
}
