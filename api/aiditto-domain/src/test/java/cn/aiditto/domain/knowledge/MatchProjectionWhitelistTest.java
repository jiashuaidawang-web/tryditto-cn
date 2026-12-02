package cn.aiditto.domain.knowledge;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class MatchProjectionWhitelistTest {

    @Test
    void allowsStructuredMatchPredicates() {
        assertThat(MatchProjectionWhitelist.allows("persona.gender")).isTrue();
        assertThat(MatchProjectionWhitelist.allows("TASTE.SELF_HOBBIES")).isTrue();
        assertThat(MatchProjectionWhitelist.allows("intent.relationship_looking")).isTrue();
        assertThat(MatchProjectionWhitelist.allows("matching.style")).isTrue();
        assertThat(MatchProjectionWhitelist.VERSION).isEqualTo("match-projection-1");
    }

    @Test
    void deniesContactSensitiveAndUnknownPredicates() {
        assertThat(MatchProjectionWhitelist.allows("persona.display_name")).isFalse();
        assertThat(MatchProjectionWhitelist.allows("ops.school_email")).isFalse();
        assertThat(MatchProjectionWhitelist.allows("boundary.dealbreakers_text")).isFalse();
        assertThat(MatchProjectionWhitelist.allows("voice.first_message")).isFalse();
        assertThat(MatchProjectionWhitelist.allows("not.a.predicate")).isFalse();
        assertThat(MatchProjectionWhitelist.allows(null)).isFalse();
        assertThat(MatchProjectionWhitelist.allows("  ")).isFalse();
        assertThat(MatchProjectionWhitelist.denies("persona.ethnicity")).isTrue();
        assertThat(MatchProjectionWhitelist.denies("persona.gender")).isFalse();
    }
}
