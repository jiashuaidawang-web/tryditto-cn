import { Form, Input, Modal, Typography } from "antd";
import { useEffect, useState, type ReactNode } from "react";

type Props = {
  open: boolean;
  title: string;
  description?: ReactNode;
  confirmLabel?: string;
  reasonRequired?: boolean;
  reasonMinLength?: number;
  reasonHint?: string;
  loading?: boolean;
  onCancel: () => void;
  onConfirm: (changeReason: string) => void | Promise<void>;
};

export function DangerousConfirmModal({
  open,
  title,
  description,
  confirmLabel = "确认执行",
  reasonRequired = true,
  reasonMinLength = 8,
  reasonHint,
  loading,
  onCancel,
  onConfirm,
}: Props) {
  const [form] = Form.useForm<{ changeReason: string }>();
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (open) form.resetFields();
  }, [open, form]);

  return (
    <Modal
      open={open}
      title={title}
      okText={confirmLabel}
      okButtonProps={{ danger: true, loading: loading || submitting }}
      cancelText="取消"
      destroyOnClose
      onCancel={onCancel}
      onOk={async () => {
        const values = await form.validateFields();
        setSubmitting(true);
        try {
          await onConfirm(values.changeReason?.trim() ?? "");
        } finally {
          setSubmitting(false);
        }
      }}
    >
      {description ? (
        typeof description === "string" ? (
          <Typography.Paragraph type="secondary">{description}</Typography.Paragraph>
        ) : (
          <div style={{ marginBottom: 12 }}>{description}</div>
        )
      ) : null}
      <Form form={form} layout="vertical" requiredMark={reasonRequired}>
        <Form.Item
          name="changeReason"
          label="变更原因 (changeReason)"
          extra={reasonHint}
          rules={
            reasonRequired
              ? [
                  { required: true, message: "必须填写变更原因" },
                  {
                    min: reasonMinLength,
                    message: `至少 ${reasonMinLength} 个字符`,
                  },
                ]
              : []
          }
        >
          <Input.TextArea rows={3} placeholder="说明本次危险操作的原因" />
        </Form.Item>
      </Form>
    </Modal>
  );
}
