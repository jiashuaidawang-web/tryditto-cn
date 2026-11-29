"""Read-only V1 smoke and V2 questionnaire baseline. Does not rewrite frozen files."""

from __future__ import annotations

import hashlib
import json
import subprocess
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

from questionnaire.eligibility import assess_pair
from questionnaire.fixture_spec import build_document
from questionnaire.freeze import FreezeError, verify_frozen
from questionnaire.generate_b011 import build_supplement, reference_projection
from questionnaire.intent import load_matrix
from questionnaire.paths import CONFIGS, DATASETS, OPTIONS, ROOT, V1_FIXTURE, V1_RESULTS, V1_SMOKE
from questionnaire.validate import (
    context_epistemic,
    error_codes,
    flag_codes,
    info_codes,
    validate_answers,
    validate_context,
)

V1_FIXTURE_SHA256 = "a5bcca8ecec9c8412146fa4ec82589577b3ad00c268ecf49f88504d55ed8506e"
V1_RESULTS_SHA256 = "2973ace6455549277e7d04854cd68288dee7e144b708e0fe96b4fba44c10f608"
FIXTURE_PATH = DATASETS / "fixtures-v2.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _dump(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _fail(failures: list[str], message: str) -> None:
    failures.append(message)


def run_v1_smoke() -> dict:
    completed = subprocess.run(
        ["node", str(V1_SMOKE)],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr or completed.stdout)
    return json.loads(completed.stdout)


def run_v1_diagnostic(payload: dict) -> dict:
    script = Path(__file__).with_name("v1_gate_diagnostic.mjs")
    completed = subprocess.run(
        ["node", str(script)],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        input=json.dumps(payload),
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr or completed.stdout)
    return json.loads(completed.stdout)


def _prepare_users(document: dict, catalog: dict, options: dict, as_of: date) -> dict[str, dict]:
    prepared = {}
    for user in document["users"]:
        answer_result = validate_answers(user["answers"], catalog, options, as_of)
        context_findings = validate_context(user["context"], catalog)
        findings = answer_result["findings"] + context_findings
        prepared[user["id"]] = {
            **user,
            "findings": findings,
            "epistemic": answer_result["epistemic"],
            "contextEpistemic": context_epistemic(user["context"]),
            "errorCodes": error_codes(findings),
            "infoCodes": info_codes(findings),
            "flagCodes": flag_codes(findings),
        }
    return prepared


def _check_users(prepared: dict[str, dict], failures: list[str]) -> None:
    for user in prepared.values():
        if user["errorCodes"]:
            _fail(failures, f"user {user['id']} errors {user['errorCodes']}")
        if user["infoCodes"] != sorted(user["expectInfo"]):
            _fail(failures, f"user {user['id']} info {user['infoCodes']} != {sorted(user['expectInfo'])}")
        if user["flagCodes"] != sorted(user["expectFlags"]):
            _fail(failures, f"user {user['id']} flags {user['flagCodes']} != {sorted(user['expectFlags'])}")
        if user["pool"] == "publishable" and "UNDERAGE_AT_ASOF" in user["flagCodes"]:
            _fail(failures, f"publishable user {user['id']} is underage")
        if "Music" not in user["answers"].get("hobbies", []) and ("musicTime" in user["answers"] or "musicExperience" in user["answers"]):
            _fail(failures, f"user {user['id']} keeps music follow-ups without Music")
        if "Cooking" not in user["answers"].get("hobbies", []) and ("cookingVibe" in user["answers"] or "cookingFavoritePart" in user["answers"]):
            _fail(failures, f"user {user['id']} keeps cooking follow-ups without Cooking")


def _check_invalid(document, catalog, options, as_of, failures: list[str]) -> list[dict]:
    checked = []
    for case in document["invalidCases"]:
        result = validate_answers(case["answers"], catalog, options, as_of)
        result_findings = result["findings"] + validate_context(case["context"], catalog)
        actual_errors = error_codes(result_findings)
        actual_info = info_codes(result_findings)
        passed = actual_errors == sorted(case["expectErrors"]) and actual_info == sorted(case["expectInfo"])
        if not passed:
            _fail(failures, f"invalid {case['id']} errors {actual_errors} info {actual_info}")
        checked.append({
            "id": case["id"],
            "issues": case["issues"],
            "expectErrors": sorted(case["expectErrors"]),
            "actualErrors": actual_errors,
            "expectInfo": sorted(case["expectInfo"]),
            "actualInfo": actual_info,
            "findings": result_findings,
            "pass": passed,
        })
    return checked


def _check_eligibility(document, prepared, as_of, matrix, catalog, options, failures: list[str]) -> list[dict]:
    checked = []
    for case in document["eligibilityCases"]:
        left = prepared[case["a"]]
        right = prepared[case["b"]]
        forward = assess_pair(left, right, as_of, matrix, case["ageMode"], case["heightMode"], catalog=catalog, options=options)
        backward = assess_pair(right, left, as_of, matrix, case["ageMode"], case["heightMode"], catalog=catalog, options=options)
        problems = []
        if forward["decision"] != case["expectDecision"]:
            problems.append(f"decision {forward['decision']}")
        if forward["reasons"] != case["expectReasons"]:
            problems.append(f"reasons {forward['reasons']}")
        if forward["preferenceCodes"] != case["expectPreferences"]:
            problems.append(f"preferences {forward['preferenceCodes']}")
        if forward["intent"]["status"] != case["expectIntent"]:
            problems.append(f"intent {forward['intent']['status']}")
        if forward["intent"]["domain"] != case["expectDomain"]:
            problems.append(f"domain {forward['intent']['domain']}")
        if backward["decision"] != forward["decision"] or backward["reasons"] != forward["reasons"] or backward["preferenceCodes"] != forward["preferenceCodes"] or backward["intent"]["status"] != forward["intent"]["status"]:
            problems.append("swap mismatch")
        if problems:
            _fail(failures, f"pair {case['id']}: " + "; ".join(problems))
        checked.append({
            "id": case["id"],
            "issues": case["issues"],
            "ageMode": case["ageMode"],
            "heightMode": case["heightMode"],
            "pass": not problems,
            "decision": forward["decision"],
            "reasons": forward["reasons"],
            "preferenceCodes": forward["preferenceCodes"],
            "intent": forward["intent"],
            "swappedDecision": backward["decision"],
            "swappedReasons": backward["reasons"],
        })
    return checked


def _v1_music_defects(v1_document: dict) -> list[str]:
    defects = []
    for user in v1_document["users"]:
        hobbies = user["answers"].get("hobbies", [])
        stray = [key for key in ("musicTime", "musicExperience") if key in user["answers"] and "Music" not in hobbies]
        if stray:
            defects.append({"id": user["id"], "fields": stray, "hobbies": hobbies})
    return defects


def _run_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{uuid.uuid4().hex[:8]}"


def execute(output_dir: Path | None = None) -> dict:
    """Read-only V1 and V2 run. It does not regenerate fixtures or rewrite frozen manifests."""
    verify_frozen(ROOT)
    failures: list[str] = []
    run_id = _run_id()
    options = _load(OPTIONS)["cards"]
    catalog = _load(CONFIGS / "field-catalog.json")
    matrix_document = _load(CONFIGS / "intent-compatibility-matrix.json")
    matrix = load_matrix(matrix_document)
    as_of = date(2026, 11, 29)
    document = _load(FIXTURE_PATH)
    if document != build_document(options):
        raise FreezeError("frozen fixtures-v2.json does not match the V2 generator")
    supplement_path = DATASETS / "fixtures-b01.1.json"
    reference_path = DATASETS / "reference-answers-v2.json"
    if _load(reference_path) != reference_projection(document):
        raise FreezeError("frozen reference answers do not match fixtures-v2.json")
    if _load(supplement_path) != build_supplement(document):
        raise FreezeError("frozen B01.1 supplement does not match its generator")
    if document["asOf"] != "2026-11-29":
        _fail(failures, "fixture asOf drifted")

    v1_smoke = run_v1_smoke()
    stored = _load(V1_RESULTS)
    if v1_smoke["passed"] != 56 or v1_smoke["failed"] != 0 or v1_smoke["tests"] != stored["tests"]:
        _fail(failures, f"V1 smoke diverged: passed={v1_smoke.get('passed')} failed={v1_smoke.get('failed')}")
    if _sha256(V1_FIXTURE) != V1_FIXTURE_SHA256 or _sha256(V1_RESULTS) != V1_RESULTS_SHA256:
        _fail(failures, "frozen V1 bytes changed")

    prepared = _prepare_users(document, catalog, options, as_of)
    _check_users(prepared, failures)
    invalid_checked = _check_invalid(document, catalog, options, as_of, failures)
    eligibility_checked = _check_eligibility(document, prepared, as_of, matrix, catalog, options, failures)

    v1_document = _load(V1_FIXTURE)
    by_id = {user["id"]: user for user in v1_document["users"]}
    diagnostic_pairs = []
    for left, right, _expected in v1_document["expectedPairs"]:
        diagnostic_pairs.append({"id": left + right, "a": by_id[left], "b": by_id[right]})
    probe_user = {"id": "probe", "answers": {"educationImportance": "whatever", "gender": "Woman"}, "context": {}}
    illegal_gender = {"id": "probe-gender", "answers": {"gender": "NotAGender"}, "context": {}}
    diagnostic = run_v1_diagnostic({
        "asOf": v1_document["asOf"],
        "pairs": diagnostic_pairs,
        "options": options,
        "optionProbes": [
            {"id": "importance-whatever", "user": probe_user},
            {"id": "illegal-gender", "user": illegal_gender},
        ],
    })
    stored_by_id = {item["id"]: item for item in stored["tests"]}
    for item in diagnostic["pairs"]:
        gate = stored_by_id.get(f"gate:{item['id']}")
        swap = stored_by_id.get(f"swap:{item['id'][1]}{item['id'][0]}")
        if gate is None or swap is None or gate["actual"] != item["ab"] or swap["actual"] != item["ba"]:
            _fail(failures, f"V1 diagnostic mismatch {item}")
    probes = {item["id"]: item["bad"] for item in diagnostic["optionMisses"]}
    if probes.get("importance-whatever") != [] or probes.get("illegal-gender") != ["gender"]:
        _fail(failures, f"V1 option probe mismatch {probes}")

    bug_pair = run_v1_diagnostic({
        "asOf": document["asOf"],
        "pairs": [{"id": "ABB", "a": prepared["A"], "b": prepared["BB"]}],
        "options": options,
        "optionProbes": [],
    })["pairs"][0]
    if bug_pair["ab"] == bug_pair["ba"]:
        _fail(failures, "V1 diagnostic did not reproduce the directional first-reason split")
    v2_bug = next(item for item in eligibility_checked if item["id"] == "A-BB")
    if v2_bug["reasons"] != v2_bug["swappedReasons"]:
        _fail(failures, "V2 reason set changed after swap")

    user_c = prepared["C"]["answers"]
    if "musicTime" in user_c or "musicExperience" in user_c:
        _fail(failures, "V2 user C still contains music follow-ups")
    if prepared["P"]["epistemic"]["relationshipLooking"] != "ANSWERED_WITH_UNCERTAINTY":
        _fail(failures, "combined Not sure yet was not kept as answered uncertainty")
    if prepared["K"]["epistemic"]["relationshipLooking"] != "ANSWERED_UNCERTAIN":
        _fail(failures, "Not sure yet alone lost its uncertain state")
    if prepared["Q"]["epistemic"]["educationLevel"] != "WITHHELD":
        _fail(failures, "prefer not to say was not withheld")
    if prepared["R"]["epistemic"]["firstDateBudget"] != "NO_PREFERENCE":
        _fail(failures, "budget no preference was reclassified")
    if prepared["A"]["epistemic"]["heightRange"] != "NO_PREFERENCE":
        _fail(failures, "height opt-out was reclassified")
    if prepared["B"]["epistemic"]["dealbreakers"] != "STATED_EMPTY":
        _fail(failures, "empty dealbreakers were not stated-empty")
    if prepared["Z"]["epistemic"]["heightRange"] != "UNKNOWN":
        _fail(failures, "absent height preference was not unknown")
    if prepared["C"]["epistemic"]["musicTime"] != "NOT_APPLICABLE":
        _fail(failures, "music follow-up for C was not not-applicable")
    if "EXCLUSIVE_VIOLATION" in prepared["P"]["errorCodes"]:
        _fail(failures, "Not sure yet was treated as exclusive")

    covered = {issue for case in document["invalidCases"] + document["eligibilityCases"] for issue in case["issues"]}
    for required in ["1", "2", "3", "4", "5", "6", "7", "8", "9", "age-height"]:
        if required not in covered:
            _fail(failures, f"missing coverage {required}")

    fixture_hash = _sha256(FIXTURE_PATH)
    validation_report = {
        "version": "r08b-questionnaire-validation-v1",
        "asOf": document["asOf"],
        "fixtureVersion": document["version"],
        "fixtureSha256": fixture_hash,
        "catalogVersion": catalog["version"],
        "intentMatrix": matrix["id"],
        "intentMatrixStatus": matrix["status"],
        "constraintPolicy": "EXPERIMENT_CONFIGURATION_NOT_ORIGINAL_RULE",
        "goldLabelStatus": document["goldLabelStatus"],
        "userCount": len(prepared),
        "publishableUsers": [user["id"] for user in prepared.values() if user["pool"] == "publishable"],
        "users": [
            {
                "id": user["id"],
                "pool": user["pool"],
                "errorCodes": user["errorCodes"],
                "infoCodes": user["infoCodes"],
                "flagCodes": user["flagCodes"],
                "epistemic": {
                    "relationshipLooking": user["epistemic"].get("relationshipLooking"),
                    "heightRange": user["epistemic"].get("heightRange"),
                    "educationLevel": user["epistemic"].get("educationLevel"),
                    "educationImportance": user["epistemic"].get("educationImportance"),
                    "firstDateBudget": user["epistemic"].get("firstDateBudget"),
                    "dealbreakers": user["epistemic"].get("dealbreakers"),
                    "musicTime": user["epistemic"].get("musicTime"),
                    "musicExperience": user["epistemic"].get("musicExperience"),
                    "cookingVibe": user["epistemic"].get("cookingVibe"),
                    "hobbies": user["epistemic"].get("hobbies"),
                },
                "contextEpistemic": user["contextEpistemic"],
                "musicFollowupPresent": "musicTime" in user["answers"] or "musicExperience" in user["answers"],
                "hobbies": user["answers"].get("hobbies"),
            }
            for user in prepared.values()
        ],
        "invalidCases": [{key: value for key, value in item.items() if key != "findings"} | {"findingCodes": error_codes(item["findings"])} for item in invalid_checked],
        "eligibilityCases": eligibility_checked,
        "summary": {
            "usersChecked": len(prepared),
            "usersWithErrors": sum(1 for user in prepared.values() if user["errorCodes"]),
            "invalidCases": len(invalid_checked),
            "invalidPassed": sum(1 for item in invalid_checked if item["pass"]),
            "eligibilityCases": len(eligibility_checked),
            "eligibilityPassed": sum(1 for item in eligibility_checked if item["pass"]),
            "swapMismatches": sum(1 for item in eligibility_checked if item["reasons"] != item["swappedReasons"] or item["decision"] != item["swappedDecision"]),
        },
    }
    regression = {
        "v1": {
            "command": "node research/product-first/r08/smoke.mjs",
            "passed": v1_smoke["passed"],
            "failed": v1_smoke["failed"],
            "testCount": len(v1_smoke["tests"]),
            "matchesStoredResults": v1_smoke["tests"] == stored["tests"],
            "fixtureSha256": _sha256(V1_FIXTURE),
            "resultsSha256": _sha256(V1_RESULTS),
            "filesModified": False,
            "musicFollowupDefectsStillPresent": _v1_music_defects(v1_document),
            "optionCheckSkipsUnlistedKeys": probes,
            "firstReasonSwap": {"ab": bug_pair["ab"], "ba": bug_pair["ba"], "v2Reasons": v2_bug["reasons"]},
        },
        "v2": {
            "fixture": "research/product-first/r08-b/datasets/fixtures-v2.json",
            "fixtureSha256": fixture_hash,
            "fixtureVersion": document["version"],
            "invalidPassed": validation_report["summary"]["invalidPassed"],
            "invalidCases": validation_report["summary"]["invalidCases"],
            "eligibilityPassed": validation_report["summary"]["eligibilityPassed"],
            "eligibilityCases": validation_report["summary"]["eligibilityCases"],
            "userChecks": validation_report["summary"]["usersChecked"],
            "failures": failures,
        },
    }
    result = {"ok": not failures, "failures": failures, "validation": validation_report, "regression": regression, "runId": run_id, "wroteFrozenArtifacts": False}
    if output_dir is not None:
        _dump(output_dir / "v2-run.json", {"runId": run_id, "ok": result["ok"], "failureCount": len(failures), "failures": failures, "fixtureSha256": fixture_hash})
    return result


def main() -> None:
    result = execute()
    print(json.dumps({"ok": result["ok"], "failures": result["failures"], "summary": result["validation"]["summary"]}, ensure_ascii=False, indent=2))
    if not result["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
