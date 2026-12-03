import { Alert, Button, Card, Form, Input, Typography, theme } from "antd";
import { useState } from "react";
import { Navigate, useNavigate, useSearchParams } from "react-router";
import { ApiError } from "@/api/http";
import { useAuth } from "@/auth/AuthContext";

export function LoginPage() {
  const { me, loading, login } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const { token } = theme.useToken();

  if (!loading && me) {
    const returnTo = params.get("returnTo") || "/overview";
    return <Navigate to={returnTo} replace />;
  }

  return (
    <div
      style={{
        minHeight: "100vh",
        display: "grid",
        placeItems: "center",
        background: "linear-gradient(160deg, #0f172a 0%, #1e293b 45%, #334155 100%)",
        padding: 24,
      }}
    >
      <Card
        style={{ width: 400, maxWidth: "100%", borderRadius: 6, border: "1px solid #94a3b8" }}
        styles={{ body: { padding: 28 } }}
      >
        <Typography.Title level={3} style={{ marginTop: 0, marginBottom: 4 }}>
          Ditto Admin
        </Typography.Title>
        <Typography.Paragraph type="secondary" style={{ marginBottom: 20 }}>
          独立管理员会话。演示验证码不是生产管理员认证。
        </Typography.Paragraph>

        {error ? (
          <Alert
            type="error"
            showIcon
            style={{ marginBottom: 16 }}
            message={error}
            data-testid="login-error"
          />
        ) : null}

        <Form
          layout="vertical"
          requiredMark={false}
          onFinish={async (values: { username: string; password: string }) => {
            setError(null);
            setSubmitting(true);
            try {
              await login(values.username, values.password);
              const returnTo = params.get("returnTo") || "/overview";
              navigate(returnTo, { replace: true });
            } catch (err) {
              if (err instanceof ApiError) {
                setError(err.problem.detail || err.problem.title || "登录失败");
              } else {
                setError("登录失败");
              }
            } finally {
              setSubmitting(false);
            }
          }}
        >
          <Form.Item
            name="username"
            label="用户名"
            rules={[{ required: true, message: "请输入用户名" }]}
          >
            <Input autoComplete="username" data-testid="login-username" />
          </Form.Item>
          <Form.Item
            name="password"
            label="密码"
            rules={[{ required: true, message: "请输入密码" }]}
          >
            <Input.Password autoComplete="current-password" data-testid="login-password" />
          </Form.Item>
          <Button
            type="primary"
            htmlType="submit"
            block
            loading={submitting}
            data-testid="login-submit"
            style={{ background: token.colorPrimary }}
          >
            登录
          </Button>
        </Form>
      </Card>
    </div>
  );
}
