package cn.aiditto.knowledge;

import cn.aiditto.domain.knowledge.EvidenceRef;
import cn.aiditto.infra.json.Json;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Paired evidence-ref JSON. Ids and digests are never written as independently sorted lists. */
final class EvidenceJson {
    private EvidenceJson() {}

    static String write(List<EvidenceRef> refs) {
        List<Map<String, Object>> rows = new ArrayList<>();
        if (refs != null) {
            for (EvidenceRef ref : refs) rows.add(toMap(ref));
        }
        return Json.write(rows);
    }

    static List<EvidenceRef> read(String json) {
        if (json == null || json.isBlank() || "null".equals(json) || "[]".equals(json.trim())) {
            return List.of();
        }
        List<Map<String, Object>> rows = Json.readList(json);
        List<EvidenceRef> out = new ArrayList<>(rows.size());
        for (Map<String, Object> row : rows) {
            out.add(new EvidenceRef(
                    longVal(row.get("evidenceId")),
                    longVal(row.get("ownerId")),
                    str(row.get("sourceType")),
                    str(row.get("sourceRef")),
                    intVal(row.get("sourceRevision")),
                    str(row.get("questionnaireVersion")),
                    str(row.get("contentDigest")),
                    str(row.get("digestVersion")),
                    str(row.get("purposeScope"))));
        }
        return List.copyOf(out);
    }

    static List<Long> readLongs(String json) {
        if (json == null || json.isBlank() || "null".equals(json) || "[]".equals(json.trim())) {
            return List.of();
        }
        List<?> raw = Json.read(json, List.class);
        List<Long> out = new ArrayList<>(raw.size());
        for (Object item : raw) {
            if (item instanceof Number n) out.add(n.longValue());
            else if (item != null) out.add(Long.parseLong(String.valueOf(item)));
        }
        return List.copyOf(out);
    }

    static Map<String, Object> toMap(EvidenceRef ref) {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("evidenceId", ref.evidenceId());
        row.put("ownerId", ref.ownerId());
        row.put("sourceType", ref.sourceType());
        row.put("sourceRef", ref.sourceRef());
        row.put("sourceRevision", ref.sourceRevision());
        row.put("questionnaireVersion", ref.questionnaireVersion());
        row.put("contentDigest", ref.contentDigest());
        row.put("digestVersion", ref.digestVersion());
        row.put("purposeScope", ref.purposeScope());
        return row;
    }

    private static String str(Object value) {
        return value == null ? null : String.valueOf(value);
    }

    private static long longVal(Object value) {
        if (value instanceof Number n) return n.longValue();
        if (value == null) throw new IllegalArgumentException("missing evidence ref field");
        return Long.parseLong(String.valueOf(value));
    }

    private static int intVal(Object value) {
        if (value instanceof Number n) return n.intValue();
        if (value == null) throw new IllegalArgumentException("missing evidence ref field");
        return Integer.parseInt(String.valueOf(value));
    }
}
