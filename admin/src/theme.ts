import type { ThemeConfig } from "antd";

/** Restrained slate/blue ops console — no purple-gradient AI look. */
export const adminTheme: ThemeConfig = {
  token: {
    colorPrimary: "#1d4ed8",
    colorInfo: "#2563eb",
    colorSuccess: "#15803d",
    colorWarning: "#b45309",
    colorError: "#b91c1c",
    colorBgBase: "#f1f5f9",
    colorBgContainer: "#ffffff",
    colorBorder: "#cbd5e1",
    colorText: "#0f172a",
    colorTextSecondary: "#475569",
    borderRadius: 4,
    fontFamily:
      '"IBM Plex Sans", "Noto Sans SC", "Segoe UI", system-ui, -apple-system, sans-serif',
    fontSize: 13,
    controlHeight: 32,
  },
  components: {
    Layout: {
      headerBg: "#0f172a",
      siderBg: "#111827",
      bodyBg: "#f1f5f9",
      triggerBg: "#1e293b",
    },
    Menu: {
      darkItemBg: "#111827",
      darkSubMenuItemBg: "#0b1220",
      darkItemSelectedBg: "#1e3a8a",
      darkItemHoverBg: "#1e293b",
      itemHeight: 40,
    },
    Table: {
      headerBg: "#e2e8f0",
      borderColor: "#cbd5e1",
    },
    Tag: {
      borderRadiusSM: 2,
    },
  },
};
