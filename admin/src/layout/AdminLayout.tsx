import {
  Alert,
  Breadcrumb,
  Button,
  Layout,
  Menu,
  Space,
  Tag,
  Typography,
  theme,
} from "antd";
import { LogoutOutlined } from "@ant-design/icons";
import { useMemo, useState } from "react";
import { Link, Navigate, Outlet, useLocation, useNavigate } from "react-router";
import { useAuth } from "@/auth/AuthContext";
import { findBreadcrumb, L1_MENUS } from "./menuConfig";

const { Header, Sider, Content } = Layout;

export function AdminLayout() {
  const { me, loading, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const { token } = theme.useToken();

  const selectedKeys = useMemo(() => {
    const path = location.pathname;
    for (const item of L1_MENUS) {
      if (item.path && path.startsWith(item.path)) return [item.key];
      if (item.children) {
        for (const child of item.children) {
          if (child.path && path.startsWith(child.path)) return [child.key];
        }
      }
    }
    return ["overview"];
  }, [location.pathname]);

  const openKeys = useMemo(() => {
    const path = location.pathname;
    for (const item of L1_MENUS) {
      if (item.children?.some((c) => c.path && path.startsWith(c.path))) {
        return [item.key];
      }
    }
    return [];
  }, [location.pathname]);

  const crumbs = findBreadcrumb(location.pathname);

  if (loading) {
    return (
      <div style={{ padding: 48, textAlign: "center", color: token.colorTextSecondary }}>
        加载会话…
      </div>
    );
  }

  if (!me) {
    const returnTo = encodeURIComponent(location.pathname + location.search);
    return <Navigate to={`/login?returnTo=${returnTo}`} replace />;
  }

  const env = me.env || "unknown";
  const integrationMode = me.integrationMode || "UNKNOWN";

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        width={232}
        style={{ borderRight: "1px solid #1e293b" }}
      >
        <div
          style={{
            height: 56,
            display: "flex",
            alignItems: "center",
            padding: collapsed ? "0 16px" : "0 20px",
            color: "#e2e8f0",
            fontWeight: 600,
            letterSpacing: 0.3,
            borderBottom: "1px solid #1e293b",
          }}
        >
          {collapsed ? "DA" : "Ditto Admin"}
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={selectedKeys}
          defaultOpenKeys={openKeys}
          items={L1_MENUS.map((item) =>
            item.children
              ? {
                  key: item.key,
                  icon: item.icon,
                  label: item.label,
                  children: item.children.map((child) => ({
                    key: child.key,
                    label: <Link to={child.path!}>{child.label}</Link>,
                  })),
                }
              : {
                  key: item.key,
                  icon: item.icon,
                  label: <Link to={item.path!}>{item.label}</Link>,
                },
          )}
        />
      </Sider>
      <Layout>
        <Header
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            padding: "0 20px",
            height: "auto",
            minHeight: 56,
            lineHeight: "normal",
            gap: 12,
            flexWrap: "wrap",
          }}
        >
          <Space size={8} wrap>
            <Typography.Text style={{ color: "#94a3b8", fontWeight: 600 }}>TryDitto</Typography.Text>
            <Tag color="geekblue" data-testid="env-banner">
              env: {env}
            </Tag>
            <Tag color={integrationMode === "LEGACY_ONLY" ? "green" : "orange"}>
              {integrationMode}
            </Tag>
            {!me.paidCallsEnabled ? <Tag color="default">Paid calls closed</Tag> : null}
            <Tag color="red" data-testid="nogo-badge">
              Production NO-GO
            </Tag>
          </Space>
          <Space>
            <Typography.Text style={{ color: "#e2e8f0" }} data-testid="admin-username">
              {me.displayName || me.username}
              <Typography.Text style={{ color: "#94a3b8", marginLeft: 8, fontSize: 12 }}>
                {(me.roles || []).join(", ")}
              </Typography.Text>
            </Typography.Text>
            <Button
              type="text"
              icon={<LogoutOutlined />}
              style={{ color: "#e2e8f0" }}
              data-testid="logout-btn"
              onClick={async () => {
                await logout();
                navigate("/login", { replace: true });
              }}
            >
              退出
            </Button>
          </Space>
        </Header>

        {(me.semanticAccuracy === "UNRESOLVED" || me.productionRelease === "NO-GO") && (
          <Alert
            type="warning"
            banner
            showIcon
            message={`Production Release = ${me.productionRelease || "NO-GO"} · Semantic Accuracy = ${me.semanticAccuracy || "UNRESOLVED"} · publishesMatch=${String(me.publishesMatch ?? false)}`}
          />
        )}

        <Content style={{ margin: 16 }}>
          <Breadcrumb
            style={{ marginBottom: 12 }}
            items={[{ title: "控制面" }, ...crumbs.map((c) => ({ title: c }))]}
          />
          <div
            style={{
              background: token.colorBgContainer,
              border: `1px solid ${token.colorBorder}`,
              borderRadius: token.borderRadius,
              padding: 20,
              minHeight: 420,
            }}
          >
            <Outlet />
          </div>
        </Content>
      </Layout>
    </Layout>
  );
}
