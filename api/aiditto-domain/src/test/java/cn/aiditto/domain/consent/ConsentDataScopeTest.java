package cn.aiditto.domain.consent;

import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class ConsentDataScopeTest {
    @Test
    void unknownAndEmptyFailClosed() {
        assertThatThrownBy(() -> ConsentDataScope.parse("")).isInstanceOf(IllegalArgumentException.class);
        assertThatThrownBy(() -> ConsentDataScope.parse("not_real")).isInstanceOf(IllegalArgumentException.class);
        assertThat(ConsentDataScope.isSubset(List.of(), List.of("own_feedback"))).isFalse();
    }

    @Test
    void subsetAndSameSet() {
        assertThat(ConsentDataScope.isSubset(
                List.of("own_feedback"),
                List.of("own_feedback", "own_exposure"))).isTrue();
        assertThat(ConsentDataScope.sameSet(
                List.of("own_exposure", "own_feedback"),
                List.of("own_feedback", "own_exposure"))).isTrue();
    }
}
