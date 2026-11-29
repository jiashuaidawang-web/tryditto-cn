"""B01.1 checks. Historical V2 expectations stay on assess_pair."""

from __future__ import annotations

import copy
import json
import shutil
import tempfile
from datetime import date
from pathlib import Path

from questionnaire.eligibility import assess_for_purpose, assess_pair
from questionnaire.profile import ValidatedProfile, config_fingerprint, screen_identities
from questionnaire.validate import classify_epistemic, error_codes, info_codes, validate_record


def _users(document: dict) -> dict[str, dict]:
    return {user["id"]: user for user in document["users"]}


def _labels(supplement: dict) -> dict[str, dict]:
    return {item["label"]: item["record"] for item in supplement["users"]}


def resolve_record(ref: dict, v2_users: dict[str, dict], labels: dict[str, dict]) -> dict:
    if ref["source"] == "v2":
        user = v2_users[ref["id"]]
    else:
        user = labels[ref["label"]]
    return {"id": user["id"], "answers": copy.deepcopy(user["answers"]), "context": copy.deepcopy(user["context"])}


def materialize(case: dict, v2_users: dict[str, dict], labels: dict[str, dict]):
    if "root" in case:
        return case["root"]
    record = resolve_record(case["base"], v2_users, labels)
    if case.get("replaceAnswers"):
        record["answers"] = copy.deepcopy(case.get("answersValue"))
    elif "answerPatch" in case:
        record["answers"].update(copy.deepcopy(case["answerPatch"]))
    if case.get("replaceContext"):
        record["context"] = copy.deepcopy(case.get("contextValue"))
    elif "contextPatch" in case:
        record["context"].update(copy.deepcopy(case["contextPatch"]))
    return record


def _issue_pair(left: dict, right: dict, catalog, options, as_of, fingerprint: str):
    return (
        ValidatedProfile.issue(left, catalog, options, as_of, fingerprint),
        ValidatedProfile.issue(right, catalog, options, as_of, fingerprint),
    )


def _purpose(left, right, purpose, *, as_of, matrix, catalog, options, matrix_document, constraints, current_left, current_right):
    return assess_for_purpose(
        left,
        right,
        purpose,
        as_of=as_of,
        matrix=matrix,
        age_mode="soft",
        height_mode="soft",
        catalog=catalog,
        options=options,
        matrix_document=matrix_document,
        constraints=constraints,
        current_left=current_left,
        current_right=current_right,
    )


def run_tamper_checks(repo: Path) -> dict:
    from questionnaire.freeze import MANIFEST_REL, FreezeError, verify_frozen

    manifest = verify_frozen(repo)
    failures: list[str] = []
    cases = {
        "user-answer": ("research/product-first/r08-b/datasets/fixtures-v2.json", _tamper_user),
        "reference-answer": ("research/product-first/r08-b/datasets/reference-answers-v2.json", _tamper_reference),
        "field-catalog": ("research/product-first/r08-b/configs/field-catalog.json", _tamper_json_version),
        "intent-matrix": ("research/product-first/r08-b/configs/intent-compatibility-matrix.json", _tamper_matrix),
    }
    detected = []
    for name, (relative, mutator) in cases.items():
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _copy_manifest_tree(repo, root, manifest)
            verify_frozen(root)
            target = root / relative
            payload = json.loads(target.read_text(encoding="utf-8"))
            mutator(payload)
            target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            try:
                verify_frozen(root)
            except FreezeError as exc:
                detected.append({"id": name, "detected": True, "error": str(exc)})
            else:
                failures.append(f"{name} was not detected")
                detected.append({"id": name, "detected": False, "error": None})
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        _copy_manifest_tree(repo, root, manifest)
        (root / MANIFEST_REL).unlink()
        try:
            verify_frozen(root)
        except FreezeError as exc:
            detected.append({"id": "delete-manifest", "detected": True, "error": str(exc)})
        else:
            failures.append("delete-manifest was not detected")
            detected.append({"id": "delete-manifest", "detected": False, "error": None})
    return {"failures": failures, "cases": detected, "passed": not failures}


def _copy_manifest_tree(repo: Path, root: Path, manifest: dict) -> None:
    from questionnaire.freeze import MANIFEST_REL

    for item in manifest["artifacts"]:
        target = root / item["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo / item["path"], target)
    destination = root / MANIFEST_REL
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(repo / MANIFEST_REL, destination)


def _tamper_user(payload: dict) -> None:
    payload["users"][0]["answers"]["name"] = "tampered frozen user"


def _tamper_reference(payload: dict) -> None:
    payload["eligibilityCases"][0]["expectDecision"] = "TAMPERED"


def _tamper_json_version(payload: dict) -> None:
    payload["version"] = "tampered-catalog"


def _tamper_matrix(payload: dict) -> None:
    payload["adjacentPairs"] = []


def run_b011_checks(v2_document: dict, supplement: dict, catalog: dict, options: dict, matrix: dict, constraints: dict, as_of: date, matrix_document: dict | None = None) -> dict:
    failures: list[str] = []
    v2_users = _users(v2_document)
    labels = _labels(supplement)
    if matrix_document is None:
        matrix_document = {
            "id": matrix["id"],
            "status": matrix["status"],
            "uncertainGoal": matrix["uncertain"],
            "romanticGoals": sorted(matrix["romantic"]),
            "friendshipGoals": sorted(matrix["friendship"]),
            "adjacentPairs": sorted(sorted(pair) for pair in matrix["adjacent"]),
        }
    fingerprint = config_fingerprint(catalog, options, matrix_document, constraints, "soft", "soft", as_of)

    def fail(message: str) -> None:
        failures.append(message)

    for case in supplement["malformedCases"]:
        if "direct" in case:
            spec = catalog["fields"][case["direct"]["field"]]
            actual = classify_epistemic(case["direct"]["field"], spec, case["direct"]["value"], True)
            if actual != case["expectEpistemic"]:
                fail(f"{case['id']} classify {actual}")
            if actual == "ANSWERED":
                fail(f"{case['id']} classified illegal input as ANSWERED")
            continue
        result = validate_record(materialize(case, v2_users, labels), catalog, options, as_of)
        errors = error_codes(result["findings"])
        infos = info_codes(result["findings"])
        if case.get("expectErrors") is not None and errors != sorted(case["expectErrors"]):
            fail(f"{case['id']} errors {errors}")
        if case.get("expectError") and case["expectError"] not in errors:
            fail(f"{case['id']} missing {case['expectError']} in {errors}")
        if not result["inputValid"] and case.get("expectError") is None and case.get("expectErrors") is None:
            fail(f"{case['id']} invalid without a structured error")
        for banned in case.get("forbidInfo", []):
            if banned in infos:
                fail(f"{case['id']} info contains {banned}")
        if "field" in case:
            actual = result["epistemic"].get(case["field"])
            if actual != case["expectEpistemic"]:
                fail(f"{case['id']} epistemic {actual}")
            if actual == "ANSWERED":
                fail(f"{case['id']} illegal field stayed ANSWERED")
        if "expectContext" in case and result["contextEpistemic"]["smoking"] != case["expectContext"]:
            fail(f"{case['id']} smoking state {result['contextEpistemic']['smoking']}")
        if (case.get("expectError") or case.get("expectEpistemic") == "INVALID") and result["inputValid"]:
            fail(f"{case['id']} invalid input was accepted")

    for case in supplement["semanticCases"]:
        if "left" in case:
            left = resolve_record(case["left"], v2_users, labels)
            right = resolve_record(case["right"], v2_users, labels)
            left_profile, right_profile = _issue_pair(left, right, catalog, options, as_of, fingerprint)
            if case["expectIsolated"] not in info_codes(left_profile.findings):
                fail(f"{case['id']} isolated info missing")
            result = _purpose(left_profile, right_profile, case["purpose"], as_of=as_of, matrix=matrix, catalog=catalog, options=options, matrix_document=matrix_document, constraints=constraints, current_left=left, current_right=right)
            if result["purposeFit"] != case["purposeFit"] or result["publishable"] or result["qualityPassed"]:
                fail(f"{case['id']} purpose {result['purposeFit']} publishable={result['publishable']}")
            for banned in case["forbidGateReasons"]:
                if banned in result["reasons"]:
                    fail(f"{case['id']} gate contains {banned}")
            continue
        result = validate_record(materialize(case, v2_users, labels), catalog, options, as_of)
        if "field" in case and result["epistemic"].get(case["field"]) != case["expectEpistemic"]:
            fail(f"{case['id']} epistemic {result['epistemic'].get(case['field'])}")
        if case.get("expectEpistemic") == "ANSWERED":
            fail(f"{case['id']} expected a non-answer state")
        for banned in case.get("forbidEpistemic", []):
            if result["epistemic"].get(case["field"]) == banned:
                fail(f"{case['id']} epistemic {banned}")
        errors = error_codes(result["findings"])
        infos = info_codes(result["findings"])
        if "expectErrors" in case and errors != sorted(case["expectErrors"]):
            fail(f"{case['id']} errors {errors}")
        if case.get("expectError") and case["expectError"] not in errors:
            fail(f"{case['id']} missing {case['expectError']} in {errors}")
        if "expectInfo" in case and infos != sorted(case["expectInfo"]):
            fail(f"{case['id']} info {infos}")
        if case.get("expectEpistemic") == "INVALID" and result["inputValid"]:
            fail(f"{case['id']} invalid semantic input was accepted")

    for case in supplement["purposeCases"]:
        left = resolve_record(case["left"], v2_users, labels)
        right = resolve_record(case["right"], v2_users, labels)
        left_profile, right_profile = _issue_pair(left, right, catalog, options, as_of, fingerprint)
        result = _purpose(left_profile, right_profile, case["purpose"], as_of=as_of, matrix=matrix, catalog=catalog, options=options, matrix_document=matrix_document, constraints=constraints, current_left=left, current_right=right)
        swapped = _purpose(right_profile, left_profile, case["purpose"], as_of=as_of, matrix=matrix, catalog=catalog, options=options, matrix_document=matrix_document, constraints=constraints, current_left=right, current_right=left)
        if result["purposeFit"] != case["purposeFit"]:
            fail(f"{case['id']} fit {result['purposeFit']}")
        if sorted(result["purposeReasons"]) != sorted(case["purposeReasons"]):
            fail(f"{case['id']} purpose reasons {result['purposeReasons']}")
        if result["publishable"] or result["formalInvitation"] or result["qualityPassed"]:
            fail(f"{case['id']} publication flag was set")
        if result["mayEnterFurtherEvaluation"] != case["mayEnterFurtherEvaluation"]:
            fail(f"{case['id']} further evaluation {result['mayEnterFurtherEvaluation']}")
        if "applicableGoals" in case and result["applicableGoals"] != case["applicableGoals"]:
            fail(f"{case['id']} goals {result.get('applicableGoals')}")
        if "adapterDecision" in case:
            adapter = assess_pair(left, right, as_of, matrix, "soft", "soft", catalog=catalog, options=options)
            if adapter["decision"] != case["adapterDecision"]:
                fail(f"{case['id']} adapter {adapter['decision']}")
        if swapped["reasons"] != result["reasons"] or swapped["purposeFit"] != result["purposeFit"]:
            fail(f"{case['id']} swap mismatch")
        forward_edges = {(item["ownerId"], item["candidateId"], item["state"]) for item in result["directionFindings"]}
        backward_edges = {(item["ownerId"], item["candidateId"], item["state"]) for item in swapped["directionFindings"]}
        if forward_edges != backward_edges:
            fail(f"{case['id']} direction edges changed")

    for case in supplement["directionCases"]:
        left = resolve_record(case["left"], v2_users, labels)
        right = resolve_record(case["right"], v2_users, labels)
        left_profile, right_profile = _issue_pair(left, right, catalog, options, as_of, fingerprint)
        result = _purpose(left_profile, right_profile, "ROMANTIC_MATCH", as_of=as_of, matrix=matrix, catalog=catalog, options=options, matrix_document=matrix_document, constraints=constraints, current_left=left, current_right=right)
        adapter = assess_pair(left, right, as_of, matrix, "soft", "soft", catalog=catalog, options=options)
        swapped = assess_pair(right, left, as_of, matrix, "soft", "soft", catalog=catalog, options=options)
        states = sorted(item["state"] for item in result["directionFindings"])
        if result["decision"] != case["expectDecision"] or result["reasons"] != case["expectReasons"] or states != sorted(case["expectStates"]):
            fail(f"{case['id']} purpose gate {result['decision']} {result['reasons']} {states}")
        if adapter["decision"] != result["decision"] or adapter["reasons"] != result["reasons"] or swapped["reasons"] != adapter["reasons"]:
            fail(f"{case['id']} adapter lost a directional reason")
        if result["purposeFit"] != "BLOCKED_BY_GATE" or result["publishable"]:
            fail(f"{case['id']} prohibition was publishable")

    for case in supplement["trustCases"]:
        _check_trust(case, v2_users, labels, catalog, options, matrix, matrix_document, constraints, as_of, fingerprint, fail)

    return {
        "failures": failures,
        "malformedCases": len(supplement["malformedCases"]),
        "semanticCases": len(supplement["semanticCases"]),
        "purposeCases": len(supplement["purposeCases"]),
        "directionCases": len(supplement["directionCases"]),
        "trustCases": len(supplement["trustCases"]),
        "passed": not failures,
    }


def _check_trust(case, v2_users, labels, catalog, options, matrix, matrix_document, constraints, as_of, fingerprint, fail) -> None:
    kind = case["kind"]
    if kind == "forged":
        result = _purpose(case["payload"], case["payload"], "ROMANTIC_MATCH", as_of=as_of, matrix=matrix, catalog=catalog, options=options, matrix_document=matrix_document, constraints=constraints, current_left=case["payload"], current_right=case["payload"])
        if result["decision"] != "FAIL_CLOSED" or case["expectReason"] not in result["reasons"]:
            fail(f"{case['id']} {result['decision']} {result['reasons']}")
        return
    if kind == "raw":
        left = resolve_record({"source": "v2", "id": case["user"]}, v2_users, labels)
        right = resolve_record({"source": "v2", "id": case["other"]}, v2_users, labels)
        result = _purpose(left, right, "ROMANTIC_MATCH", as_of=as_of, matrix=matrix, catalog=catalog, options=options, matrix_document=matrix_document, constraints=constraints, current_left=left, current_right=right)
        if result["decision"] != "FAIL_CLOSED" or case["expectReason"] not in result["reasons"]:
            fail(f"{case['id']} {result['reasons']}")
        return
    if kind in {"stale-catalog", "stale-config", "mutate-context"}:
        left = resolve_record({"source": "v2", "id": case["user"]}, v2_users, labels)
        right = resolve_record({"source": "v2", "id": case["other"]}, v2_users, labels)
        left_profile, right_profile = _issue_pair(left, right, catalog, options, as_of, fingerprint)
        current_left = copy.deepcopy(left)
        if "contextPatch" in case:
            current_left["context"].update(case["contextPatch"])
        decision_catalog = catalog
        decision_constraints = constraints
        if kind == "stale-catalog":
            decision_catalog = copy.deepcopy(catalog)
            decision_catalog["version"] = case["catalogVersion"]
        if kind == "stale-config":
            decision_constraints = copy.deepcopy(constraints)
            decision_constraints["statement"] = "tampered configuration content"
        result = assess_for_purpose(
            left_profile,
            right_profile,
            "ROMANTIC_MATCH",
            as_of=as_of,
            matrix=matrix,
            age_mode="soft",
            height_mode="soft",
            catalog=decision_catalog,
            options=options,
            matrix_document=matrix_document,
            constraints=decision_constraints,
            current_left=current_left,
            current_right=right,
        )
        if result["decision"] != "FAIL_CLOSED" or case["expectReason"] not in result["reasons"] or result["publishable"]:
            fail(f"{case['id']} {result['decision']} {result['reasons']}")
        return
    if kind == "reissue":
        left = resolve_record({"source": "v2", "id": case["user"]}, v2_users, labels)
        right = resolve_record({"source": "v2", "id": case["other"]}, v2_users, labels)
        left["context"].update(case["contextPatch"])
        left_profile, right_profile = _issue_pair(left, right, catalog, options, as_of, fingerprint)
        result = _purpose(left_profile, right_profile, "ROMANTIC_MATCH", as_of=as_of, matrix=matrix, catalog=catalog, options=options, matrix_document=matrix_document, constraints=constraints, current_left=left, current_right=right)
        if result["decision"] != case["expectDecision"] or case["expectReason"] not in result["reasons"] or result["publishable"]:
            fail(f"{case['id']} {result['decision']} {result['reasons']}")
        return
    if kind == "self":
        left = resolve_record({"source": "v2", "id": case["user"]}, v2_users, labels)
        profile = ValidatedProfile.issue(left, catalog, options, as_of, fingerprint)
        result = _purpose(profile, profile, "ROMANTIC_MATCH", as_of=as_of, matrix=matrix, catalog=catalog, options=options, matrix_document=matrix_document, constraints=constraints, current_left=left, current_right=left)
        if result["decision"] != case["expectDecision"] or case["expectReason"] not in result["reasons"] or result["mayEnterFurtherEvaluation"] or result["publishable"]:
            fail(f"{case['id']} {result['decision']} {result['reasons']}")
        return
    if kind == "duplicate":
        left = resolve_record({"source": "supplement", "label": case["left"]}, v2_users, labels)
        right = resolve_record({"source": "supplement", "label": case["right"]}, v2_users, labels)
        left_profile, right_profile = _issue_pair(left, right, catalog, options, as_of, fingerprint)
        screened = screen_identities([left_profile, right_profile])
        forged_pool = screen_identities([left_profile, {"id": left["id"], "findings": [], "validated": True}])
        result = _purpose(left_profile, right_profile, "ROMANTIC_MATCH", as_of=as_of, matrix=matrix, catalog=catalog, options=options, matrix_document=matrix_document, constraints=constraints, current_left=left, current_right=right)
        if screened["decision"] != "FAIL_CLOSED" or case["expectReason"] not in screened["reasons"]:
            fail(f"{case['id']} screen {screened}")
        if forged_pool["reasons"] != ["UNVALIDATED_PROFILE"]:
            fail(f"{case['id']} forged pool {forged_pool}")
        if case["expectReason"] not in result["reasons"] or result["decision"] == "ELIGIBLE" or result["publishable"]:
            fail(f"{case['id']} pair {result['decision']} {result['reasons']}")
        return
    if kind == "adapter-fake-findings":
        left = resolve_record({"source": "v2", "id": case["user"]}, v2_users, labels)
        right = resolve_record({"source": "v2", "id": case["other"]}, v2_users, labels)
        left["findings"] = [{"code": "UNDERAGE", "severity": "error", "field": "birthday", "detail": "forged"}]
        left["validated"] = True
        result = assess_pair(left, right, as_of, matrix, "soft", "soft", catalog=catalog, options=options)
        if result["decision"] != case["expectDecision"] or result["suppliedFindingsUsed"]:
            fail(f"{case['id']} {result['decision']}")
        return
    if kind == "adapter-empty-findings":
        left = resolve_record({"source": "v2", "id": case["user"]}, v2_users, labels)
        right = resolve_record({"source": "v2", "id": case["other"]}, v2_users, labels)
        left["findings"] = []
        right["findings"] = []
        left["validated"] = True
        result = assess_pair(left, right, as_of, matrix, "soft", "soft", catalog=catalog, options=options)
        if case["expectReason"] not in result["reasons"] or result["decision"] == "ELIGIBLE":
            fail(f"{case['id']} {result['decision']} {result['reasons']}")
        return
    fail(f"{case['id']} unknown trust kind {kind}")
