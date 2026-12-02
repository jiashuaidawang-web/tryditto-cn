package cn.aiditto.domain.knowledge;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.Objects;

/**
 * Ambiguity-free evidence binding: id and digest travel as one unit (never independently sorted).
 */
public record EvidenceRef(
        long evidenceId,
        long ownerId,
        String sourceType,
        String sourceRef,
        int sourceRevision,
        String questionnaireVersion,
        String contentDigest,
        String digestVersion,
        String purposeScope) {

    public EvidenceRef {
        Objects.requireNonNull(sourceType, "sourceType");
        Objects.requireNonNull(sourceRef, "sourceRef");
        Objects.requireNonNull(contentDigest, "contentDigest");
        Objects.requireNonNull(digestVersion, "digestVersion");
        contentDigest = contentDigest.toLowerCase(Locale.ROOT);
    }

    public String canonicalLine() {
        return String.join("|",
                Long.toString(evidenceId),
                Long.toString(ownerId),
                sourceType,
                sourceRef,
                Integer.toString(sourceRevision),
                questionnaireVersion == null ? "" : questionnaireVersion,
                contentDigest,
                digestVersion,
                purposeScope == null ? "" : purposeScope);
    }

    /** Stable multi-ref canonicalization: sort by the paired line, not by ids/digests alone. */
    public static String canonicalList(List<EvidenceRef> refs) {
        if (refs == null || refs.isEmpty()) return "[]";
        List<EvidenceRef> copy = new ArrayList<>(refs);
        copy.sort(Comparator.comparing(EvidenceRef::canonicalLine));
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < copy.size(); i++) {
            if (i > 0) sb.append(',');
            sb.append('"').append(copy.get(i).canonicalLine().replace("\"", "\\\"")).append('"');
        }
        return sb.append(']').toString();
    }
}
