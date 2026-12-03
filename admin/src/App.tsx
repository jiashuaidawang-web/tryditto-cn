import { ConfigProvider, App as AntApp } from "antd";
import zhCN from "antd/locale/zh_CN";
import { BrowserRouter, Navigate, Route, Routes } from "react-router";
import { AuthProvider } from "@/auth/AuthContext";
import { AdminLayout } from "@/layout/AdminLayout";
import { PlaceholderPage } from "@/components/PlaceholderPage";
import { LoginPage } from "@/pages/LoginPage";
import { OverviewPage } from "@/pages/OverviewPage";
import { UsersPage } from "@/pages/UsersPage";
import { ProvidersPage } from "@/pages/models/ProvidersPage";
import { ModelsPage } from "@/pages/models/ModelsPage";
import { RoutesPage } from "@/pages/models/RoutesPage";
import { PromptsPage } from "@/pages/models/PromptsPage";
import { SchemasPage } from "@/pages/models/SchemasPage";
import { BudgetPoliciesPage } from "@/pages/budget/PoliciesPage";
import { BudgetAccountsPage } from "@/pages/budget/AccountsPage";
import { BudgetInvocationsPage } from "@/pages/budget/InvocationsPage";
import { AgentsTasksPage } from "@/pages/agents/TasksPage";
import { ConfigsPage } from "@/pages/configs/ConfigsPage";
import { ConfigReleasesPage } from "@/pages/configs/ReleasesPage";
import { SafetySwitchesPage } from "@/pages/configs/SafetySwitchesPage";
import { SecurityAdminsPage } from "@/pages/security/AdminsPage";
import { SecurityRolesPage } from "@/pages/security/RolesPage";
import { SecurityAuditPage } from "@/pages/security/AuditPage";
import { SecurityGatesPage } from "@/pages/security/GatesPage";
import { adminTheme } from "@/theme";

export default function App() {
  return (
    <ConfigProvider locale={zhCN} theme={adminTheme}>
      <AntApp>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route element={<AdminLayout />}>
                <Route index element={<Navigate to="/overview" replace />} />
                <Route path="/overview" element={<OverviewPage />} />
                <Route path="/users" element={<UsersPage />} />

                <Route
                  path="/user-intel"
                  element={
                    <PlaceholderPage
                      title="用户智能管理"
                      status="NOT_IMPLEMENTED"
                      message="用户智能（六维/证据/提案等）尚未接入 ADMIN-01 控制面 API。不展示伪造业务表。"
                    />
                  }
                />
                <Route
                  path="/relation-intel"
                  element={
                    <PlaceholderPage
                      title="关系智能管理"
                      status="NOT_IMPLEMENTED"
                      message="关系智能引擎无 ADMIN-01 控制面。页面仅作信息架构占位。"
                    />
                  }
                />
                <Route
                  path="/match-decision"
                  element={
                    <PlaceholderPage
                      title="匹配决策管理"
                      status="NOT_IMPLEMENTED"
                      message="生产 V4 匹配未启用；此菜单 DESIGN/NOT_IMPLEMENTED，禁止伪造匹配成功 KPI。"
                    />
                  }
                />
                <Route
                  path="/date-ops"
                  element={
                    <PlaceholderPage
                      title="约会运营管理"
                      status="DESIGN_ONLY"
                      message="约会运营为设计预留菜单。ADMIN-01 无对应业务 API，不渲染假数据。"
                    />
                  }
                />
                <Route
                  path="/learning-intel"
                  element={
                    <PlaceholderPage
                      title="学习智能管理"
                      status="NOT_IMPLEMENTED"
                      message="真实反馈学习未启用。此菜单保持 NOT_IMPLEMENTED。"
                    />
                  }
                />

                <Route path="/models/providers" element={<ProvidersPage />} />
                <Route path="/models" element={<ModelsPage />} />
                <Route path="/models/routes" element={<RoutesPage />} />
                <Route path="/models/prompts" element={<PromptsPage />} />
                <Route path="/models/schemas" element={<SchemasPage />} />

                <Route path="/budget/policies" element={<BudgetPoliciesPage />} />
                <Route path="/budget/accounts" element={<BudgetAccountsPage />} />
                <Route path="/budget/invocations" element={<BudgetInvocationsPage />} />

                <Route path="/agents/tasks" element={<AgentsTasksPage />} />

                <Route path="/configs" element={<ConfigsPage />} />
                <Route path="/configs/releases" element={<ConfigReleasesPage />} />
                <Route path="/configs/safety-switches" element={<SafetySwitchesPage />} />

                <Route path="/security/admins" element={<SecurityAdminsPage />} />
                <Route path="/security/roles" element={<SecurityRolesPage />} />
                <Route path="/security/audit" element={<SecurityAuditPage />} />
                <Route path="/security/gates" element={<SecurityGatesPage />} />

                <Route path="*" element={<Navigate to="/overview" replace />} />
              </Route>
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </AntApp>
    </ConfigProvider>
  );
}
