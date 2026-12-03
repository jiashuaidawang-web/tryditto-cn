package cn.aiditto.admin.auth;

import cn.aiditto.domain.common.DomainException;

/** How far an admin principal may read subject data. Independent of functional permissions. */
public enum DataScopeType {
    GLOBAL_READ,
    SUBJECT_SET,
    NONE;

    public static DataScopeType parse(String raw) {
        if (raw == null || raw.isBlank()) {
            throw DomainException.invalid("scopeType", "缺少数据范围");
        }
        try {
            return valueOf(raw.trim());
        } catch (IllegalArgumentException ex) {
            throw DomainException.invalid("scopeType", "数据范围只能是 GLOBAL_READ、SUBJECT_SET 或 NONE");
        }
    }
}
