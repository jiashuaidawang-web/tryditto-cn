"""Multi-task label observations. No unified SUCCESS/FAILURE overlay."""

from __future__ import annotations

from learning_b06.b06_02_constants import LABEL_DEFINITION_VERSION, TARGET_TYPES
from learning_b06.observation_windows import maturity_for_window
from learning_b06.versioning import digest, with_gate_flags


def build_label(
    *,
    label_id: str,
    target_type: str,
    direction: str | None,
    subject_user_id: str,
    pair_id: str,
    matching_decision_id: str,
    source_event_refs: list[str],
    observed_value,
    label_status: str,
    reason_code: str | None,
    reason_scope: str | None,
    observation_window_id: str | None,
    window_start: str | None,
    window_end: str | None,
    label_available_at: str,
    maturity: str,
    consent_refs: list[str],
) -> dict:
    if target_type not in TARGET_TYPES:
        raise ValueError(f"TARGET_UNSUPPORTED:{target_type}")
    body = {
        "labelId": label_id,
        "targetType": target_type,
        "direction": direction,
        "subjectUserId": subject_user_id,
        "pairId": pair_id,
        "matchingDecisionId": matching_decision_id,
        "sourceEventRefs": list(source_event_refs),
        "observedValue": observed_value,
        "labelStatus": label_status,
        "reasonCode": reason_code,
        "reasonScope": reason_scope,
        "observationWindowId": observation_window_id,
        "windowStart": window_start,
        "windowEnd": window_end,
        "labelAvailableAt": label_available_at,
        "maturity": maturity,
        "labelDefinitionVersion": LABEL_DEFINITION_VERSION,
        "consentRefs": list(consent_refs),
    }
    row = with_gate_flags(body)
    row["sourceDigest"] = digest({k: row[k] for k in row if k != "sourceDigest"})
    return row


def labels_from_outcome(
    *,
    pair_id: str,
    matching_decision_id: str,
    subject_a: str,
    subject_b: str,
    selected: bool,
    exposed_a: bool,
    exposed_b: bool,
    accept_a: str | None,  # ACCEPT / REJECT / NO_REPLY / TIMEOUT / None
    accept_b: str | None,
    date_outcome: str | None,  # COMPLETED / CANCELLED_TIME / CANCELLED_RELATIONSHIP / NOT_OCCURRED / None
    meet_again_a: str | None,  # WILLING / UNWILLING / None
    meet_again_b: str | None,
    windows: dict,
    as_of: str,
    consent_a_active: bool,
    consent_b_active: bool,
    consent_refs_a: list[str],
    consent_refs_b: list[str],
) -> list[dict]:
    """Generate per-target labels with correct scopes. Time conflict ≠ relationship negative."""
    out = []

    def add(target, direction, subject, status, value, reason, scope, window_key, mature_override=None, refs=None, consent_ok=True, consent_refs=None):
        win = windows.get(window_key)
        mat = maturity_for_window(
            window=win,
            as_of=as_of,
            outcome_observed=status in {"POSITIVE", "NEGATIVE"} or value is not None,
            consent_active=consent_ok,
        )
        label_status = status
        maturity = mat["maturity"]
        if mat["maturity"] == "IMMATURE" and status not in {"NOT_EXPOSED", "NOT_APPLICABLE"}:
            label_status = "IMMATURE"
        if mat["maturity"] == "CENSORED":
            label_status = "CENSORED"
        if mature_override:
            maturity = mature_override
        out.append(
            build_label(
                label_id=f"lbl__{matching_decision_id}__{target}__{direction or 'PAIR'}__{subject}",
                target_type=target,
                direction=direction,
                subject_user_id=subject,
                pair_id=pair_id,
                matching_decision_id=matching_decision_id,
                source_event_refs=refs or [matching_decision_id],
                observed_value=value,
                label_status=label_status,
                reason_code=reason,
                reason_scope=scope,
                observation_window_id=win["observationWindowId"] if win else None,
                window_start=win["windowStart"] if win else None,
                window_end=win["windowEnd"] if win else None,
                label_available_at=as_of,
                maturity=maturity,
                consent_refs=consent_refs or [],
            )
        )

    # DMM-01 directional acceptance
    for subject, direction, exposed, accept, consent_ok, crefs in (
        (subject_a, "A_TO_B", exposed_a, accept_a, consent_a_active, consent_refs_a),
        (subject_b, "B_TO_A", exposed_b, accept_b, consent_b_active, consent_refs_b),
    ):
        if not selected or not exposed:
            add("DMM_01_DIRECTIONAL_ACCEPTANCE", direction, subject, "NOT_EXPOSED", None, "NOT_EXPOSED", "EXPOSURE", "INVITE_ACCEPT", consent_ok=consent_ok, consent_refs=crefs)
            continue
        if accept == "ACCEPT":
            add("DMM_01_DIRECTIONAL_ACCEPTANCE", direction, subject, "POSITIVE", True, "USER_ACCEPT", "EVENT", "INVITE_ACCEPT", consent_ok=consent_ok, consent_refs=crefs)
        elif accept == "REJECT":
            add("DMM_01_DIRECTIONAL_ACCEPTANCE", direction, subject, "NEGATIVE", False, "USER_REJECT", "EVENT", "INVITE_ACCEPT", consent_ok=consent_ok, consent_refs=crefs)
        elif accept in {"NO_REPLY", "TIMEOUT"}:
            # not explicit reject
            add("DMM_01_DIRECTIONAL_ACCEPTANCE", direction, subject, "UNKNOWN", None, accept, "EVENT", "INVITE_ACCEPT", consent_ok=consent_ok, consent_refs=crefs)
        else:
            add("DMM_01_DIRECTIONAL_ACCEPTANCE", direction, subject, "UNKNOWN", None, "NO_OBSERVATION", "EVENT", "INVITE_ACCEPT", consent_ok=consent_ok, consent_refs=crefs)

    # DMM-02 mutual acceptance — joint; early determinate if clear one-sided reject after both exposed
    if exposed_a and exposed_b and accept_a == "ACCEPT" and accept_b == "ACCEPT":
        add("DMM_02_MUTUAL_ACCEPTANCE", None, subject_a, "POSITIVE", True, "MUTUAL_ACCEPT", "PAIR", "INVITE_ACCEPT", consent_ok=consent_a_active and consent_b_active, consent_refs=consent_refs_a + consent_refs_b)
    elif exposed_a and exposed_b and (accept_a == "REJECT" or accept_b == "REJECT"):
        add("DMM_02_MUTUAL_ACCEPTANCE", None, subject_a, "NEGATIVE", False, "NOT_MUTUAL", "PAIR", "INVITE_ACCEPT", consent_ok=consent_a_active and consent_b_active, consent_refs=consent_refs_a + consent_refs_b)
    elif not exposed_a or not exposed_b:
        add("DMM_02_MUTUAL_ACCEPTANCE", None, subject_a, "NOT_EXPOSED", None, "NOT_EXPOSED", "PAIR", "INVITE_ACCEPT", consent_ok=consent_a_active and consent_b_active, consent_refs=consent_refs_a + consent_refs_b)
    else:
        add("DMM_02_MUTUAL_ACCEPTANCE", None, subject_a, "UNKNOWN", None, "PENDING_OR_PARTIAL", "PAIR", "INVITE_ACCEPT", consent_ok=consent_a_active and consent_b_active, consent_refs=consent_refs_a + consent_refs_b)

    # DMM-03 date conversion
    if date_outcome == "COMPLETED":
        add("DMM_03_DATE_CONVERSION", None, subject_a, "POSITIVE", True, "DATE_COMPLETED", "EVENT", "DATE_OCCURRENCE", consent_ok=consent_a_active and consent_b_active, consent_refs=consent_refs_a + consent_refs_b)
    elif date_outcome == "CANCELLED_TIME":
        # feasibility — NOT relationship utility negative
        add("DMM_03_DATE_CONVERSION", None, subject_a, "NEGATIVE", False, "TIME_FEASIBILITY", "FEASIBILITY", "DATE_OCCURRENCE", consent_ok=consent_a_active and consent_b_active, consent_refs=consent_refs_a + consent_refs_b)
    elif date_outcome == "CANCELLED_RELATIONSHIP":
        add("DMM_03_DATE_CONVERSION", None, subject_a, "NEGATIVE", False, "RELATIONSHIP", "EVENT", "DATE_OCCURRENCE", consent_ok=consent_a_active and consent_b_active, consent_refs=consent_refs_a + consent_refs_b)
    elif date_outcome == "NOT_OCCURRED":
        add("DMM_03_DATE_CONVERSION", None, subject_a, "NEGATIVE", False, "NOT_OCCURRED", "EVENT", "DATE_OCCURRENCE", consent_ok=consent_a_active and consent_b_active, consent_refs=consent_refs_a + consent_refs_b)
    elif accept_a == "REJECT" or accept_b == "REJECT":
        add("DMM_03_DATE_CONVERSION", None, subject_a, "NOT_APPLICABLE", None, "NO_MUTUAL_ACCEPT", "PAIR", "DATE_OCCURRENCE", consent_ok=consent_a_active and consent_b_active, consent_refs=consent_refs_a + consent_refs_b)
    else:
        add("DMM_03_DATE_CONVERSION", None, subject_a, "UNKNOWN", None, "NO_DATE_OUTCOME", "EVENT", "DATE_OCCURRENCE", consent_ok=consent_a_active and consent_b_active, consent_refs=consent_refs_a + consent_refs_b)

    # DMM-04 relationship continuation — per direction; reject on accept does NOT auto-negative all later targets beyond N/A where applicable
    for subject, direction, meet, consent_ok, crefs in (
        (subject_a, "A_TO_B", meet_again_a, consent_a_active, consent_refs_a),
        (subject_b, "B_TO_A", meet_again_b, consent_b_active, consent_refs_b),
    ):
        if date_outcome != "COMPLETED":
            add("DMM_04_RELATIONSHIP_CONTINUATION", direction, subject, "NOT_APPLICABLE", None, "NO_DATE_COMPLETED", "EVENT", "MEET_AGAIN", consent_ok=consent_ok, consent_refs=crefs)
        elif meet == "WILLING":
            add("DMM_04_RELATIONSHIP_CONTINUATION", direction, subject, "POSITIVE", True, "MEET_AGAIN_WILLING", "EVENT", "MEET_AGAIN", consent_ok=consent_ok, consent_refs=crefs)
        elif meet == "UNWILLING":
            add("DMM_04_RELATIONSHIP_CONTINUATION", direction, subject, "NEGATIVE", False, "MEET_AGAIN_UNWILLING", "EVENT", "MEET_AGAIN", consent_ok=consent_ok, consent_refs=crefs)
        else:
            add("DMM_04_RELATIONSHIP_CONTINUATION", direction, subject, "UNKNOWN", None, "NO_MEET_AGAIN_FEEDBACK", "EVENT", "MEET_AGAIN", consent_ok=consent_ok, consent_refs=crefs)

    # DMM-05 ranking — exposure/selection labels are structural; unselected ≠ negative
    for subject, direction, exposed, consent_ok, crefs in (
        (subject_a, "A_TO_B", exposed_a, consent_a_active, consent_refs_a),
        (subject_b, "B_TO_A", exposed_b, consent_b_active, consent_refs_b),
    ):
        if not selected:
            add("DMM_05_PERSONALIZED_CANDIDATE_RANKING", direction, subject, "NOT_EXPOSED", None, "NOT_SELECTED", "SELECTION", "INVITE_ACCEPT", consent_ok=consent_ok, consent_refs=crefs)
        elif not exposed:
            add("DMM_05_PERSONALIZED_CANDIDATE_RANKING", direction, subject, "NOT_EXPOSED", None, "SELECTED_NOT_EXPOSED", "EXPOSURE", "INVITE_ACCEPT", consent_ok=consent_ok, consent_refs=crefs)
        else:
            # ranking relevance proxy from accept — not a global failure label
            if accept_a if subject == subject_a else accept_b:
                acc = accept_a if subject == subject_a else accept_b
                if acc == "ACCEPT":
                    add("DMM_05_PERSONALIZED_CANDIDATE_RANKING", direction, subject, "POSITIVE", True, "EXPOSED_ACCEPT", "EVENT", "INVITE_ACCEPT", consent_ok=consent_ok, consent_refs=crefs)
                elif acc == "REJECT":
                    add("DMM_05_PERSONALIZED_CANDIDATE_RANKING", direction, subject, "NEGATIVE", False, "EXPOSED_REJECT", "EVENT", "INVITE_ACCEPT", consent_ok=consent_ok, consent_refs=crefs)
                else:
                    add("DMM_05_PERSONALIZED_CANDIDATE_RANKING", direction, subject, "UNKNOWN", None, acc or "UNKNOWN", "EVENT", "INVITE_ACCEPT", consent_ok=consent_ok, consent_refs=crefs)

    return out
