import { Alert, Table, Tag } from "antd";
import { useEffect, useState } from "react";
import { iamApi, type Row } from "@/api/adminApi";
import { ApiError, pickField } from "@/api/http";
import { PageHeader } from "@/components/PageHeader";

export function SecurityRolesPage() {
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    iamApi
      .roles()
      .then(setRows)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "加载失败"));
  }, []);

  return (
    <div data-testid="security-roles-page">
      <PageHeader title="角色权限" status="IMPLEMENTED" />
      {error ? <Alert type="error" message={error} showIcon style={{ marginBottom: 16 }} /> : null}
      <Table
        rowKey={(r) => String(pickField(r, "roleCode", "role_code") ?? Math.random())}
        size="middle"
        dataSource={rows}
        columns={[
          {
            title: "roleCode",
            render: (_: unknown, r) => String(pickField(r, "roleCode", "role_code") ?? r.role ?? "—"),
          },
          {
            title: "name",
            render: (_: unknown, r) =>
              String(pickField(r, "displayName", "display_name", "roleName", "role_name") ?? "—"),
          },
          {
            title: "permissions",
            render: (_: unknown, r) => {
              const perms =
                (pickField<string[]>(r, "permissions", "permissionCodes", "permission_codes") as
                  | string[]
                  | undefined) ?? [];
              if (!Array.isArray(perms) || perms.length === 0) {
                return <pre style={{ fontSize: 11, margin: 0 }}>{JSON.stringify(r, null, 2)}</pre>;
              }
              return perms.map((p) => (
                <Tag key={p} style={{ marginBottom: 4 }}>
                  {p}
                </Tag>
              ));
            },
          },
        ]}
      />
    </div>
  );
}
