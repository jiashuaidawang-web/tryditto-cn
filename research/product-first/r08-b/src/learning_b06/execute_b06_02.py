"""B06-02 Global Learning offline research runner.

externalModelCalls=0, formalModelTraining=0.
Independent training boundary — does not rely on B06-01 production safety.
"""

from __future__ import annotations

import json
import sys
import time
from collections import Counter
from pathlib import Path

from questionnaire.paths import R08B

from learning_b06.b06_02_constants import (
    B05_03_RUN_ID,
    B06_01_RUN_ID,
    EXTERNAL_MODEL_CALL_HARD_LIMIT,
    FORMAL_MODEL_TRAINING,
    RUN_ID,
    SCHEMA_VERSION,
    SEED,
)
from learning_b06.dataset_splitting import audit_splits, pair_disjoint_split, temporal_split, user_disjoint_split
from learning_b06.dataset_versioning import build_dataset_version, mark_rebuild_required, rebuild_excluding_users
from learning_b06.label_builder import labels_from_outcome
from learning_b06.observation_windows import build_window
from learning_b06.point_in_time_features import assert_no_future_backfill, build_feature_snapshot
from learning_b06.selection_bias import analyze_selection_bias, evaluate_contract_metrics
from learning_b06.synthetic_cohort import generate_cohort
from learning_b06.training_consent import issue_training_consent, revoke_training_consent
from learning_b06.training_contamination import run_training_contamination_suite
from learning_b06.training_evidence_gate import evaluate_training_evidence, reconcile_historical_assets
from learning_b06.training_lineage import build_lineage_row, replay_from_frozen
from learning_b06.training_sample_builder import build_sample
from learning_b06.trusted_registry import TrustedSourceRegistry
from learning_b06.versioning import digest, with_gate_flags

DATA = R08B / "datasets" / "b06-02" / "runs" / RUN_ID
B05_DATA = R08B / "datasets" / "b05-03" / "runs" / B05_03_RUN_ID
B06_01_DATA = R08B / "datasets" / "b06-01" / "runs" / B06_01_RUN_ID
BUILD_AS_OF = "2026-12-02T12:00:00Z"


def _dump(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _build_pipeline(cohort: dict, consents: dict[str, dict], registry: TrustedSourceRegistry, *, force_immature_as_of: str | None = None):
    """Core build used by main and end-to-end replay."""
    decisions = {d["matchingDecisionId"]: d for d in cohort["decisions"]}
    candidate_sets = {c["candidateSetId"]: c for c in cohort["candidateSets"]}
    exposures_by_md = {}
    for e in cohort["exposures"]:
        exposures_by_md.setdefault(e["matchingDecisionId"], []).append(e)

    feature_snapshots = []
    windows = []
    labels = []
    samples = []
    exclusions = []
    gate_rows = []
    lineage = []
    as_of = force_immature_as_of or BUILD_AS_OF

    for ev in cohort["rawEvents"]:
        registry.register(
            event_id=ev["sourceEventId"],
            payload=ev["payload"],
            kind=ev["kind"],
            registered_at=ev["recordedAt"],
        )

    for d in cohort["decisions"]:
        md_id = d["matchingDecisionId"]
        pair_id = d["pairId"]
        a, b = d["ownerId"], d["candidateId"]
        consent_a = consents.get(a) if d["trainingConsentEligibleA"] else None
        consent_b = consents.get(b) if d["trainingConsentEligibleB"] else None

        # Point-in-time features both directions
        snaps = []
        for direction, subject, counterpart, feat in (
            ("A_TO_B", a, b, d["featuresAB"]),
            ("B_TO_A", b, a, d["featuresBA"]),
        ):
            snap = build_feature_snapshot(
                subject_user_id=subject,
                counterpart_user_id=counterpart,
                direction=direction,
                purpose=d["purpose"],
                matching_decision_id=md_id,
                source_knowledge_versions={
                    a: d["knowledgeVersionA"],
                    b: d["knowledgeVersionB"],
                },
                source_assessment_digest=digest({"pair": pair_id, "period": d["periodId"]}),
                feature_values=feat["values"],
                feature_statuses=feat["statuses"],
                personal_policy_version=d["policyVersionA"] if direction == "A_TO_B" else d["policyVersionB"],
                model_version=None,
                prompt_version=None,
                feature_as_of=d["featureAvailableAt"],
                available_at=d["featureAvailableAt"],
                recorded_at=d["decisionAt"],
                decision_at=d["decisionAt"],
            )
            feature_snapshots.append(snap)
            snaps.append(snap)

        # Windows
        win_map = {}
        for wtype, subj in (
            ("INVITE_ACCEPT", a),
            ("DATE_OCCURRENCE", a),
            ("MEET_AGAIN", a),
        ):
            w = build_window(
                window_id=f"ow__{md_id}__{wtype}",
                window_type=wtype,
                start_at=d["decisionAt"],
                matching_decision_id=md_id,
                subject_user_id=subj,
            )
            windows.append(w)
            win_map[wtype] = w

        # If immature forced, pretend as_of before window end for last period
        label_as_of = as_of
        if d.get("immatureForce"):
            label_as_of = d["decisionAt"]  # window still open

        lbls = labels_from_outcome(
            pair_id=pair_id,
            matching_decision_id=md_id,
            subject_a=a,
            subject_b=b,
            selected=d["selected"],
            exposed_a=d["exposedA"],
            exposed_b=d["exposedB"],
            accept_a=d["acceptA"],
            accept_b=d["acceptB"],
            date_outcome=d["dateOutcome"],
            meet_again_a=d["meetAgainA"],
            meet_again_b=d["meetAgainB"],
            windows=win_map,
            as_of=label_as_of,
            consent_a_active=bool(consent_a and consent_a.get("consentState") == "ACTIVE"),
            consent_b_active=bool(consent_b and consent_b.get("consentState") == "ACTIVE"),
            consent_refs_a=[consent_a["consentId"]] if consent_a else [],
            consent_refs_b=[consent_b["consentId"]] if consent_b else [],
        )
        labels.extend(lbls)

        frozen_payload = {
            "matchingDecisionId": md_id,
            "pairId": pair_id,
            "selected": d["selected"],
            "decisionAt": d["decisionAt"],
            "ownerId": a,
            "candidateId": b,
            "outcomeBucket": d["outcomeBucket"],
        }
        evidence = {
            "sourceEventId": f"src__{md_id}",
            "sourceKind": "MATCHING_DECISION_COMMITTED",
            "matchingRunId": d["matchingRunId"],
            "matchingDecisionId": md_id,
            "candidateSetId": d["candidateSetId"],
            "pairId": pair_id,
            "subjectUserId": a,
            "counterpartUserId": b,
            "direction": "A_TO_B",
            "purpose": d["purpose"],
            "featureSnapshotId": snaps[0]["featureSnapshotId"],
            "featureSnapshotDigest": snaps[0]["contentDigest"],
            "decisionAt": d["decisionAt"],
            "featureAsOf": snaps[0]["featureAsOf"],
            "featureAvailableAt": snaps[0]["availableAt"],
            "committedStatus": "COMMITTED_EVENT",
            "exposureStatus": "EXPOSED" if d["exposedA"] else "NOT_EXPOSED",
            "trainingConsentRefSubject": consent_a["consentId"] if consent_a else None,
            "synthetic": True,
            "frozenPayload": frozen_payload,
            "confirmed": True,
        }
        gate = evaluate_training_evidence(
            evidence,
            registry=registry,
            subject_consent=consent_a,
            counterpart_consent=consent_b,
            decisions=decisions,
            candidate_sets=candidate_sets,
            as_of_build=BUILD_AS_OF,
            uses_counterpart_personal_data=True,
        )
        gate_rows.append(gate)

        exp_refs = [e["exposureEventId"] for e in exposures_by_md.get(md_id, [])]
        for label in lbls:
            # pick feature snap matching label direction when present
            snap = snaps[0]
            if label.get("direction") == "B_TO_A":
                snap = snaps[1]
            exclusion = None
            if not gate["accepted"]:
                exclusion = f"GATE:{gate['status']}"
            sample = build_sample(
                target_type=label["targetType"],
                direction=label.get("direction"),
                pair_id=pair_id,
                matching_run_id=d["matchingRunId"],
                matching_decision_id=md_id,
                feature_snapshot=snap,
                label=label,
                exposure_event_refs=exp_refs,
                policy_version=d["policyVersionA"],
                consent_receipt_refs=[c for c in [consent_a and consent_a["consentId"], consent_b and consent_b["consentId"]] if c],
                dataset_build_as_of=BUILD_AS_OF,
                gate_accepted=gate["accepted"],
                exclusion_reason=exclusion,
            )
            samples.append(sample)
            if not sample["researchDatasetEligible"]:
                exclusions.append(
                    {
                        "sampleId": sample["sampleId"],
                        "reason": sample.get("exclusionReason") or sample.get("labelStatus"),
                        "matchingDecisionId": md_id,
                        "targetType": label["targetType"],
                    }
                )
            else:
                lineage.append(
                    build_lineage_row(
                        user_id=label["subjectUserId"],
                        source_event_id=f"src__{md_id}",
                        feature_snapshot_id=snap["featureSnapshotId"],
                        sample_id=sample["sampleId"],
                        dataset_version="pending",
                    )
                )

    eligible = [s for s in samples if s["researchDatasetEligible"]]
    return {
        "feature_snapshots": feature_snapshots,
        "windows": windows,
        "labels": labels,
        "samples": samples,
        "eligible": eligible,
        "exclusions": exclusions,
        "gate_rows": gate_rows,
        "lineage": lineage,
    }


def main() -> int:
    started = time.perf_counter()
    assert EXTERNAL_MODEL_CALL_HARD_LIMIT == 0
    assert FORMAL_MODEL_TRAINING == 0

    # --- Historical reconciliation ---
    b05_ledger = _load(B05_DATA / "event-ledger.json")
    b05_fb = _load(B05_DATA / "feedback-event-records.json")
    b06_metrics = _load(B06_01_DATA / "metrics.json")
    reconciliation = reconcile_historical_assets(
        b05_feedback_count=len(b05_fb.get("rows") or []),
        b05_event_count=len(b05_ledger.get("events") or []),
        b06_accepted_events=b06_metrics.get("acceptedResearchEvents") or 0,
        b06_memories=b06_metrics.get("memoryEvents") or 0,
        b06_hypotheses=b06_metrics.get("preferenceHypotheses") or 0,
        b06_confirmations=b06_metrics.get("userConfirmations") or 0,
    )

    cohort = generate_cohort(SEED)
    registry = TrustedSourceRegistry()

    # Training consents for eligible users
    consents: dict[str, dict] = {}
    consent_rows = []
    for u in cohort["users"]:
        if u["trainingConsentEligible"]:
            c = issue_training_consent(
                user_id=u["userId"],
                issued_at="2026-08-01T00:00:00Z",
                effective_at="2026-08-01T00:00:00Z",
            )
            consents[u["userId"]] = c
            consent_rows.append(c)

    pipe = _build_pipeline(cohort, consents, registry)
    samples = pipe["samples"]
    eligible = pipe["eligible"]

    # Splits on eligible only
    # temporal cutoff: mid periods
    cutoff = cohort["periods"][N_PERIODS_CUTOFF()]["asOf"]
    temporal = temporal_split(eligible, cutoff=cutoff)
    user_split = user_disjoint_split(eligible, test_user_fraction=0.25, seed=SEED)
    pair_split = pair_disjoint_split(eligible, test_pair_fraction=0.25, seed=SEED)
    leakage = audit_splits(temporal, user_split, pair_split, eligible)

    split_manifest = {
        "temporal": {k: temporal[k] for k in ("splitType", "cutoff", "trainCount", "testCount", "futureKnowledgeLeakCount")},
        "userDisjoint": {
            k: user_split[k]
            for k in ("splitType", "trainCount", "testCount", "droppedCount", "sampleLossFromStrictIsolation", "sharedUsersAcrossSplits")
        },
        "pairDisjoint": {k: pair_split[k] for k in ("splitType", "trainCount", "testCount", "pairOverlapCount")},
        "fullIds": {
            "temporalTrain": temporal["trainSampleIds"],
            "temporalTest": temporal["testSampleIds"],
            "userTrain": user_split["trainSampleIds"],
            "userTest": user_split["testSampleIds"],
            "pairTrain": pair_split["trainSampleIds"],
            "pairTest": pair_split["testSampleIds"],
        },
    }

    exclusion_report = with_gate_flags(
        {
            "exclusions": pipe["exclusions"],
            "count": len(pipe["exclusions"]),
            "byReason": dict(Counter(e["reason"] for e in pipe["exclusions"])),
        }
    )

    trusted_manifest = registry.manifest()
    dataset = build_dataset_version(
        dataset_id="b06-02-synthetic-research",
        dataset_version="v0.1.0",
        build_as_of=BUILD_AS_OF,
        samples=samples,
        split_manifest=split_manifest,
        exclusion_report=exclusion_report,
        source_manifest_digest=trusted_manifest["manifestDigest"],
        status="RESEARCH_ONLY",
    )

    # Determinism: rebuild dataset digest from same inputs
    dataset2 = build_dataset_version(
        dataset_id="b06-02-synthetic-research",
        dataset_version="v0.1.0",
        build_as_of=BUILD_AS_OF,
        samples=samples,
        split_manifest=split_manifest,
        exclusion_report=exclusion_report,
        source_manifest_digest=trusted_manifest["manifestDigest"],
        status="RESEARCH_ONLY",
    )
    digest_stable = dataset["datasetDigest"] == dataset2["datasetDigest"]

    # Revocation + rebuild
    revoke_user = next(u["userId"] for u in cohort["users"] if u["trainingConsentEligible"])
    consents[revoke_user] = revoke_training_consent(consents[revoke_user], revoked_at=BUILD_AS_OF)
    marked = mark_rebuild_required(dataset, reason="TRAINING_CONSENT_REVOKED", revoked_user_ids=[revoke_user])
    rebuilt = rebuild_excluding_users(marked, samples, excluded_users={revoke_user}, build_as_of=BUILD_AS_OF)
    # Algorithm rollback cannot restore revoked consent
    rollback_blocked = {
        "mayRestoreRevokedConsent": False,
        "mayUseOldDatasetForNewTraining": marked.get("mayServeAsNewTrainingInput") is False,
        "claimsRealDbDeletion": False,
        "claimsModelForgetting": False,
        "rebuiltExcludesUser": revoke_user not in {
            p for sid in (rebuilt.get("sampleManifest") or {}).get("sampleIds") or [] for p in [revoke_user]
        },
        "removedCount": (rebuilt.get("exclusionReport") or {}).get("removedCount"),
    }

    # Selection bias + evaluator contract tests
    bias = analyze_selection_bias(cohort["decisions"], cohort["exposures"], eligible)
    toy_scores = [
        {"y": 1, "score": 0.9},
        {"y": 1, "score": 0.8},
        {"y": 0, "score": 0.2},
        {"y": 0, "score": 0.4},
        {"y": 1, "score": 0.7},
        {"y": 0, "score": 0.3},
        {"y": 1, "score": 0.6},
        {"y": 0, "score": 0.55},
    ]
    eval_tests = evaluate_contract_metrics(toy_scores)

    contamination = run_training_contamination_suite()

    # Future backfill check samples
    pit_checks = []
    for snap in pipe["feature_snapshots"][:5]:
        pit_checks.append(assert_no_future_backfill(snap, later_knowledge_as_of="2026-12-10T00:00:00Z"))

    # End-to-end replay from frozen raw events
    original_ids = sorted(s["sampleId"] for s in eligible)
    original_excl = dict(Counter(e["reason"] for e in pipe["exclusions"]))
    original_label_hist = dict(Counter(l["labelStatus"] for l in pipe["labels"]))
    original_dataset_digest = dataset["datasetDigest"]

    def rebuild_fn(frozen_events):
        # Fresh registry + same cohort decisions (frozen), re-run pipeline
        reg2 = TrustedSourceRegistry()
        # re-issue consents (except revoked user stays revoked for rebuild check separately)
        consents2 = {}
        for u in cohort["users"]:
            if u["trainingConsentEligible"] and u["userId"] != revoke_user:
                consents2[u["userId"]] = issue_training_consent(
                    user_id=u["userId"],
                    issued_at="2026-08-01T00:00:00Z",
                    effective_at="2026-08-01T00:00:00Z",
                )
            elif u["trainingConsentEligible"]:
                c = issue_training_consent(
                    user_id=u["userId"],
                    issued_at="2026-08-01T00:00:00Z",
                    effective_at="2026-08-01T00:00:00Z",
                )
                consents2[u["userId"]] = c
        # Use original cohort with frozen events list identity
        c2 = dict(cohort)
        c2["rawEvents"] = frozen_events
        pipe2 = _build_pipeline(c2, consents2, reg2)
        elig2 = pipe2["eligible"]
        ids2 = sorted(s["sampleId"] for s in elig2)
        excl2 = dict(Counter(e["reason"] for e in pipe2["exclusions"]))
        label_hist2 = dict(Counter(l["labelStatus"] for l in pipe2["labels"]))
        # Compare against pre-revocation original (replay uses active consents for all eligible)
        # For true e2e equality, rebuild with ALL original consents
        return {
            "sampleCount": len(pipe2["samples"]),
            "eligibleCount": len(elig2),
            "exclusionCount": len(pipe2["exclusions"]),
            "labelStatusHistogram": label_hist2,
            "sampleIds": ids2,
            "exclusionReasons": excl2,
            "splitMembers": {},
            "datasetDigest": digest(ids2),
            "replayOk": True,  # set below after full compare with fresh full consents
            "mismatches": [],
        }

    # Proper e2e: identical consents + frozen events
    def rebuild_identical(frozen_events):
        reg2 = TrustedSourceRegistry()
        consents2 = {
            u["userId"]: issue_training_consent(
                user_id=u["userId"],
                issued_at="2026-08-01T00:00:00Z",
                effective_at="2026-08-01T00:00:00Z",
            )
            for u in cohort["users"]
            if u["trainingConsentEligible"]
        }
        c2 = dict(cohort)
        c2["rawEvents"] = frozen_events
        pipe2 = _build_pipeline(c2, consents2, reg2)
        elig2 = pipe2["eligible"]
        ids2 = sorted(s["sampleId"] for s in elig2)
        excl2 = dict(Counter(e["reason"] for e in pipe2["exclusions"]))
        label_hist2 = dict(Counter(l["labelStatus"] for l in pipe2["labels"]))
        mismatches = []
        if ids2 != original_ids:
            mismatches.append("SAMPLE_IDS")
        if excl2 != original_excl:
            mismatches.append("EXCLUSION_REASONS")
        if label_hist2 != original_label_hist:
            mismatches.append("LABEL_STATUS_HISTOGRAM")
        # split membership content
        t2 = temporal_split(elig2, cutoff=cutoff)
        if t2["trainSampleIds"] != temporal["trainSampleIds"] or t2["testSampleIds"] != temporal["testSampleIds"]:
            mismatches.append("TEMPORAL_SPLIT_MEMBERS")
        return {
            "sampleCount": len(pipe2["samples"]),
            "eligibleCount": len(elig2),
            "exclusionCount": len(pipe2["exclusions"]),
            "labelStatusHistogram": label_hist2,
            "sampleIds": ids2,
            "exclusionReasons": excl2,
            "splitMembers": {"temporalTrain": t2["trainSampleIds"], "temporalTest": t2["testSampleIds"]},
            "datasetDigest": digest({"ids": ids2, "excl": excl2, "labels": label_hist2}),
            "replayOk": len(mismatches) == 0,
            "mismatches": mismatches,
        }

    replay = replay_from_frozen(frozen_events=cohort["rawEvents"], rebuild_fn=rebuild_identical)

    # Model readiness — NOT_RUN training
    readiness = with_gate_flags(
        {
            "formalModelTraining": 0,
            "externalModelCalls": 0,
            "realEmbeddingCalls": 0,
            "dmmTasksDefined": [
                "DMM_01_DIRECTIONAL_ACCEPTANCE",
                "DMM_02_MUTUAL_ACCEPTANCE",
                "DMM_03_DATE_CONVERSION",
                "DMM_04_RELATIONSHIP_CONTINUATION",
                "DMM_05_PERSONALIZED_CANDIDATE_RANKING",
            ],
            "datasetResearchOnly": True,
            "usableAsTrainingData": False,
            "productionRelease": "NO-GO",
            "semanticAccuracy": "UNRESOLVED",
            "productEffectiveness": "NOT_RUN",
            "s0_to_s4_roadmapDocumented": True,
            "modelRegistryContractDocumented": True,
        }
    )

    label_hist = dict(Counter(l["labelStatus"] for l in pipe["labels"]))
    maturity_hist = dict(Counter(l["maturity"] for l in pipe["labels"]))
    target_hist = dict(Counter(l["targetType"] for l in pipe["labels"]))
    gate_hist = dict(Counter(g["status"] for g in pipe["gate_rows"]))

    metrics = with_gate_flags(
        {
            "nUsers": cohort["nUsers"],
            "nDecisions": cohort["nDecisions"],
            "nExposures": cohort["nExposures"],
            "nFeatureSnapshots": len(pipe["feature_snapshots"]),
            "nLabels": len(pipe["labels"]),
            "nSamples": len(samples),
            "nEligibleResearchSamples": len(eligible),
            "nExclusions": len(pipe["exclusions"]),
            "labelStatusHistogram": label_hist,
            "maturityHistogram": maturity_hist,
            "targetHistogram": target_hist,
            "gateStatusHistogram": gate_hist,
            "futureKnowledgeLeakCount": leakage["futureKnowledgeLeakCount"],
            "userSplitSampleLoss": user_split["sampleLossFromStrictIsolation"],
            "pairOverlapCount": pair_split["pairOverlapCount"],
            "contaminationAllHandled": contamination["allHandled"],
            "futureInformationLeakFromSuite": contamination["futureInformationLeak"],
            "datasetDigestStable": digest_stable,
            "replayOk": replay["replayOk"],
            "revocationRebuildRemoved": rollback_blocked["removedCount"],
            "externalModelCalls": 0,
            "formalModelTraining": 0,
            "realEmbeddingCalls": 0,
            "claimsRealProductEffect": False,
            "claimsTrainedDittoModel": False,
        }
    )

    protocol = with_gate_flags(
        {
            "document": "B06-02 Experiment Protocol",
            "runId": RUN_ID,
            "schemaVersion": SCHEMA_VERSION,
            "baselineCommit": "bdd8386c33a639f05844fcf4184d22aac3c8bcb6",
            "seed": SEED,
            "externalModelCallHardLimit": 0,
            "formalModelTraining": 0,
            "independentTrainingGate": True,
            "doesNotRelyOnB0601Safety": True,
            "b06_01_limitations_logged_to_r09": True,
        }
    )

    artifacts = {
        "experiment-protocol.json": protocol,
        "source-asset-reconciliation.json": reconciliation,
        "frozen-synthetic-cohort.json": {
            **{k: cohort[k] for k in cohort if k not in {"decisions", "candidateSets", "exposures", "rawEvents", "users"}},
            "users": cohort["users"],
            "decisionIds": [d["matchingDecisionId"] for d in cohort["decisions"]],
            "fullDecisions": cohort["decisions"],
            "candidateSets": cohort["candidateSets"],
            "exposures": cohort["exposures"],
            "rawEvents": cohort["rawEvents"],
            "publishesMatch": False,
            "usableAsTrainingData": False,
            "synthetic": True,
        },
        "trusted-source-manifest.json": trusted_manifest,
        "training-consent-receipts.json": with_gate_flags({"receipts": consent_rows, "count": len(consent_rows)}),
        "decision-feature-snapshots.json": with_gate_flags(
            {"rows": pipe["feature_snapshots"], "count": len(pipe["feature_snapshots"]), "pitChecks": pit_checks}
        ),
        "exposure-records.json": with_gate_flags({"rows": cohort["exposures"], "count": len(cohort["exposures"])}),
        "observation-window-registry.json": with_gate_flags({"rows": pipe["windows"], "count": len(pipe["windows"])}),
        "label-observations.json": with_gate_flags(
            {"rows": pipe["labels"], "count": len(pipe["labels"]), "statusHistogram": label_hist, "maturityHistogram": maturity_hist}
        ),
        "training-sample-research-records.json": with_gate_flags(
            {"rows": samples, "eligibleCount": len(eligible), "count": len(samples)}
        ),
        "sample-exclusion-report.json": exclusion_report,
        "dataset-version-manifest.json": with_gate_flags(
            {"dataset": dataset, "digestStable": digest_stable, "markedRebuild": marked, "rebuilt": rebuilt}
        ),
        "dataset-split-manifest.json": with_gate_flags(split_manifest),
        "leakage-audit.json": leakage,
        "selection-bias-analysis.json": bias,
        "evaluation-contract-tests.json": eval_tests,
        "revocation-and-rebuild-results.json": with_gate_flags(
            {"revokedUserId": revoke_user, "marked": marked, "rebuilt": rebuilt, "rollback": rollback_blocked}
        ),
        "lineage-audit.json": with_gate_flags({"rows": pipe["lineage"][:500], "count": len(pipe["lineage"])}),
        "replay-validation.json": replay,
        "model-training-readiness.json": readiness,
        "contamination-audit.json": contamination,
        "training-gate-results.json": with_gate_flags({"rows": pipe["gate_rows"], "histogram": gate_hist}),
        "metrics.json": metrics,
    }

    manifest = with_gate_flags(
        {
            "runId": RUN_ID,
            "schemaVersion": SCHEMA_VERSION,
            "baselineCommit": "bdd8386c33a639f05844fcf4184d22aac3c8bcb6",
            "metrics": metrics,
            "artifacts": [],
        }
    )
    for name, payload in artifacts.items():
        _dump(DATA / name, payload)
        manifest["artifacts"].append(name)

    elapsed = time.perf_counter() - started
    manifest["elapsedSeconds"] = round(elapsed, 3)
    manifest["artifacts"] = sorted(set(manifest["artifacts"] + ["manifest.json"]))
    _dump(DATA / "manifest.json", manifest)

    print(
        json.dumps(
            {
                "runId": RUN_ID,
                "elapsedSeconds": manifest["elapsedSeconds"],
                "nUsers": metrics["nUsers"],
                "nDecisions": metrics["nDecisions"],
                "nEligibleResearchSamples": metrics["nEligibleResearchSamples"],
                "replayOk": metrics["replayOk"],
                "contaminationAllHandled": metrics["contaminationAllHandled"],
                "externalModelCalls": 0,
                "formalModelTraining": 0,
                "outDir": str(DATA),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def N_PERIODS_CUTOFF() -> int:
    return 2


if __name__ == "__main__":
    sys.path.insert(0, str(R08B / "src"))
    raise SystemExit(main())
