package cn.aiditto.knowledge;

import cn.aiditto.domain.knowledge.EvidenceRef;

import java.time.Instant;

/** Additional authoritative evidence sources. Unknown types stay rejected by the caller. */
public interface EvidenceSourceVerifier {
    boolean supports(String sourceType);

    void verify(long userId, KnowledgeStore.EvidenceRow evidence, EvidenceRef ref, Instant now);
}
