"""Source of the V2 synthetic fixture. The checked-in JSON is rendered from this module."""

from __future__ import annotations

import copy

DELETE = object()


def _merge(base: dict, patch: dict | None) -> dict:
    merged = copy.deepcopy(base)
    for key, value in (patch or {}).items():
        if value is DELETE:
            merged.pop(key, None)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def _music(extra: dict | None = None, hobbies: list[str] | None = None) -> dict:
    answers = {
        "hobbies": hobbies or ["Music"],
        "musicTime": ["Small shows"],
        "musicExperience": "A small show.",
    }
    if extra:
        answers.update(extra)
    return answers


def _case(case_id, left, right, decision, reasons, intent, domain, issues, preferences=None, age="soft", height="soft"):
    return {
        "id": case_id,
        "issues": issues,
        "a": left,
        "b": right,
        "ageMode": age,
        "heightMode": height,
        "expectDecision": decision,
        "expectReasons": sorted(reasons),
        "expectPreferences": sorted(preferences or []),
        "expectIntent": intent,
        "expectDomain": domain,
    }


def build_document(options: dict) -> dict:
    opt_out = options["heightRange"]["optOut"]
    budget = options["firstDateBudget"][1]
    no_budget = options["firstDateBudget"][4]
    base_answers = {
        "name": "Synthetic",
        "birthday": "2000-01-01",
        "gender": "Woman",
        "expectedGender": ["Men"],
        "expectedAgeRange": [23, 34],
        "locationLabel": "Synthetic City",
        "locationModes": "Transit",
        "locationTimeMinutes": 45,
        "height": 165,
        "heightRange": opt_out,
        "relationshipLooking": ["Serious relationship"],
        "matchingStyle": "A steady mix",
        "firstDateBudget": budget,
        "hearAbout": "Friend",
        "dealbreakers": "",
        "educationLevel": "college degree",
        "educationImportance": "doesn't matter",
        "occupation": "Office worker",
        "firstMessage": "Looking forward to meeting someone.",
        "datingHelp": ["just get me a date"],
    }
    base_context = {"consent": "GRANTED", "active": True, "blocked": [], "revision": 1}

    def person(person_id, answers=None, context=None, pool="publishable", flags=None, info=None):
        merged_answers = _merge(base_answers, answers)
        merged_answers["name"] = f"Synthetic {person_id}"
        return {
            "id": person_id,
            "pool": pool,
            "answers": merged_answers,
            "context": _merge(base_context, context),
            "expectFlags": flags or [],
            "expectInfo": info or [],
        }

    known = {"smoking": False}
    users = [
        person("A", {
            "birthday": "1998-01-01", "gender": "Man", "expectedGender": ["Women"], "height": 178,
            "hobbies": ["Cooking", "Music"],
            "cookingVibe": ["Making my own recipes", "Cooking for friends"],
            "cookingFavoritePart": "I enjoy sharing meals with friends.",
            "musicTime": ["Playing an instrument", "Down to do this on a date"],
            "musicExperience": "Small acoustic shows.",
            "relationshipLooking": ["Serious relationship"],
            "matchingStyle": "Fewer, better matches",
            "dealbreakers": "I cannot accept smoking.",
        }, {"confirmedNoSmoking": True}),
        person("B", _music({"birthday": "2000-01-01", "cookingVibe": ["Baking"], "cookingFavoritePart": "Trying new cakes.", "hobbies": ["Cooking", "Music"]}), known),
        person("C", {"birthday": "1999-01-01", "hobbies": ["Travel", "Art"], "matchingStyle": "Wait for the one"}, known),
        person("D", _music({"birthday": "2001-01-01", "hobbies": ["Music", "Gaming"], "relationshipLooking": ["New friends"], "matchingStyle": "More dates, faster"}), known),
        person("E", _music(), {"smoking": True}),
        person("F", _music(), {}),
        person("G", _music(), {"consent": "REVOKED", **known}),
        person("H", _music(), {"blocked": ["A"], **known}),
        person("I", _music({"birthday": "2010-01-15"}), known, pool="eligibility", flags=["UNDERAGE_AT_ASOF"]),
        person("J", _music({"expectedGender": ["Women"]}), known),
        person("K", _music({"relationshipLooking": ["Not sure yet"]}), known),
        person("K2", _music({"gender": "Man", "expectedGender": ["Women"], "relationshipLooking": ["Not sure yet"]}), known),
        person("L", _music({"expectedAgeRange": [30, 34]}), known),
        person("M", _music({"relationshipLooking": ["Life partner"]}), known),
        person("LP_MAN", _music({"gender": "Man", "expectedGender": ["Women"], "relationshipLooking": ["Life partner"]}), known),
        person("N", _music({"heightRange": [170, 180]}), known),
        person("O", _music({"gender": "Man", "expectedGender": ["Women"], "birthday": "1998-01-01", "height": 160}), known),
        person("P", _music({"relationshipLooking": ["Serious relationship", "Not sure yet"]}), known),
        person("Q", _music({"educationLevel": "prefer not to say"}), known),
        person("R", _music({"firstDateBudget": no_budget}), known),
        person("S", _music({
            "hobbies": ["Cooking", "Music", "Birdwatching"],
            "cookingVibe": ["Cooking for friends", "Down to do this on a date"],
            "cookingFavoritePart": "Feeding people.",
        }), known, info=["CUSTOM_HOBBY"]),
        person("T", _music({"gender": "Man", "expectedGender": ["Women"], "relationshipLooking": ["New friends"], "locationTimeMinutes": 10, "hobbies": ["Music", "Gaming"]}), known),
        person("U", _music({"relationshipLooking": ["Life partner", "Serious relationship"], "locationTimeMinutes": 120}), known),
        person("V", _music({"gender": "Man", "expectedGender": ["Women"], "relationshipLooking": ["Casual dates"]}), known),
        person("X", _music({
            "birthday": "2010-01-15", "gender": "Man", "expectedGender": ["Men"], "relationshipLooking": ["New friends"],
        }), {"consent": "REVOKED", "active": False, "blocked": ["Y"], "smoking": True}, pool="eligibility", flags=["UNDERAGE_AT_ASOF"]),
        person("Y", _music({"expectedGender": ["Women"], "relationshipLooking": ["Life partner"]}), {"blocked": ["X"], "smoking": False, "confirmedNoSmoking": True}),
        person("BB", _music(), {"smoking": True, "confirmedNoSmoking": True}),
        person("ADULT18", _music({"birthday": "2008-11-29", "gender": "Man", "expectedGender": ["Women"], "expectedAgeRange": [18, 50]}), known),
        person("MINOR17", _music({"birthday": "2008-11-30", "gender": "Man", "expectedGender": ["Women"], "expectedAgeRange": [18, 50]}), known, pool="eligibility", flags=["UNDERAGE_AT_ASOF"]),
        person("WIDE", _music({"expectedAgeRange": [18, 50]}), known),
        person("TEXTONLY", {"gender": "Man", "expectedGender": ["Women"], "hobbies": ["Reading"], "dealbreakers": "I cannot accept smoking."}, known),
        person("Z", _music({"height": 170, "heightRange": DELETE}), known),
        person("ALL5", {"hobbies": ["Reading"], "relationshipLooking": ["Life partner", "Serious relationship", "Casual dates", "New friends", "Not sure yet"]}, known),
        person("EVERYONE", {"hobbies": ["Reading"], "expectedGender": ["Everyone"]}, known),
        person("OTHERG", {"gender": "Other", "expectedGender": ["Men"], "hobbies": ["Reading"]}, known),
        person("OTHER_ALL", {"gender": "Other", "expectedGender": ["Everyone"], "hobbies": ["Reading"]}, known),
        person("MAN_EVERYONE", {"gender": "Man", "expectedGender": ["Everyone"], "hobbies": ["Reading"]}, known),
        person("FIVE", {"hobbies": ["Travel", "Reading", "Gym", "Gaming", "Art"]}, known),
        person("DH5", {"hobbies": ["Reading"], "datingHelp": options["datingHelp"][:5]}, known),
        person("RANGE1850", {"hobbies": ["Reading"], "expectedAgeRange": [18, 50]}, known),
        person("INACTIVE", _music(), {"active": False, **known}),
        person("WS", _music(), {"smoking": "WITHHELD"}),
    ]

    expected_errors = {
        "music-without-parent": ["BRANCH_FOLLOWUP_WITHOUT_PARENT"],
        "cooking-without-parent": ["BRANCH_FOLLOWUP_WITHOUT_PARENT"],
        "missing-music-followup": ["BRANCH_FOLLOWUP_MISSING"],
        "empty-cooking-text": ["REQUIRED_EMPTY"],
        "historical-music-genre": ["ILLEGAL_OPTION"],
        "unverified-travel-followup": ["UNVERIFIED_BRANCH"],
        "everyone-plus-specific": ["EXCLUSIVE_VIOLATION"],
        "ethnicity-exclusive": ["EXCLUSIVE_VIOLATION"],
        "position-exclusive": ["EXCLUSIVE_VIOLATION"],
        "hobbies-six": ["CARDINALITY_VIOLATION"],
        "dating-help-six": ["CARDINALITY_VIOLATION"],
        "dating-help-empty": ["CARDINALITY_VIOLATION"],
        "duplicate-hobby": ["DUPLICATE_OPTION"],
        "relationship-extra": ["CARDINALITY_VIOLATION", "ILLEGAL_OPTION"],
        "illegal-goal": ["ILLEGAL_OPTION"],
        "importance-illegal": ["ILLEGAL_OPTION"],
        "importance-missing": ["REQUIRED_MISSING"],
        "budget-hyphen": ["ILLEGAL_OPTION"],
        "matching-style-multi": ["ILLEGAL_TYPE"],
        "unknown-field": ["UNKNOWN_FIELD"],
        "empty-name": ["REQUIRED_EMPTY"],
        "missing-hobbies": ["REQUIRED_MISSING"],
        "illegal-date-feb31": ["ILLEGAL_DATE"],
        "illegal-date-month": ["ILLEGAL_DATE"],
        "illegal-date-leap": ["ILLEGAL_DATE"],
        "future-birthday": ["ILLEGAL_DATE"],
        "age-range-crossed": ["ILLEGAL_INTERVAL"],
        "age-range-low": ["RANGE_OUTSIDE_OBSERVED"],
        "age-range-aria-not-reachable": ["RANGE_OUTSIDE_OBSERVED"],
        "age-range-high": ["RANGE_OUTSIDE_OBSERVED"],
        "time-low": ["RANGE_OUTSIDE_OBSERVED"],
        "time-high": ["RANGE_OUTSIDE_OBSERVED"],
        "height-low": ["RANGE_OUTSIDE_OBSERVED"],
        "height-high": ["RANGE_OUTSIDE_OBSERVED"],
        "height-range-crossed": ["ILLEGAL_INTERVAL"],
    }

    def invalid(case_id, issues, answers=None, info=None):
        return {
            "id": case_id,
            "issues": issues,
            "answers": _merge(base_answers, answers),
            "context": copy.deepcopy(base_context),
            "expectErrors": expected_errors[case_id],
            "expectInfo": info or [],
        }

    raw_invalid = [
        ("music-without-parent", ["1", "2"], {"hobbies": ["Travel", "Art"], "musicTime": ["Small shows"], "musicExperience": "leftover"}),
        ("cooking-without-parent", ["2"], {"hobbies": ["Music"], "musicTime": ["Listening solo"], "musicExperience": "A small show.", "cookingVibe": ["Baking"], "cookingFavoritePart": "Cakes."}),
        ("missing-music-followup", ["2"], {"hobbies": ["Music"]}),
        ("empty-cooking-text", ["2"], {"hobbies": ["Cooking"], "cookingVibe": ["Baking"], "cookingFavoritePart": ""}),
        ("historical-music-genre", ["2", "3"], {"hobbies": ["Music"], "musicTime": ["Jazz"], "musicExperience": "A small show."}),
        ("unverified-travel-followup", ["2"], {"hobbies": ["Travel"], "travelVibe": ["Backpacking"]}),
        ("everyone-plus-specific", ["4"], {"hobbies": ["Reading"], "expectedGender": ["Everyone", "Women"]}),
        ("ethnicity-exclusive", ["4", "6"], {"hobbies": ["Reading"], "expectedEthnicity": ["No Preference", "East Asian"]}, ["SENSITIVE_ISOLATED"]),
        ("position-exclusive", ["4", "6"], {"hobbies": ["Reading"], "expectedPosition": ["Prefer not to say", "They're flexible"]}, ["PRIVATE_ROLE_ISOLATED"]),
        ("hobbies-six", ["4"], {"hobbies": ["Travel", "Reading", "Gym", "Gaming", "Movies/TV", "Art"]}),
        ("dating-help-six", ["4"], {"hobbies": ["Reading"], "datingHelp": options["datingHelp"]}),
        ("dating-help-empty", ["4"], {"hobbies": ["Reading"], "datingHelp": []}),
        ("duplicate-hobby", ["4"], {"hobbies": ["Music", "Music"], "musicTime": ["Small shows"], "musicExperience": "A small show."}),
        ("relationship-extra", ["4"], {"hobbies": ["Reading"], "relationshipLooking": ["Life partner", "Serious relationship", "Casual dates", "New friends", "Not sure yet", "Soulmate"]}),
        ("illegal-goal", ["3"], {"hobbies": ["Reading"], "relationshipLooking": ["Soulmate"]}),
        ("importance-illegal", ["3"], {"hobbies": ["Reading"], "educationImportance": "whatever"}),
        ("importance-missing", ["3"], {"hobbies": ["Reading"], "educationImportance": DELETE}),
        ("budget-hyphen", ["3"], {"hobbies": ["Reading"], "firstDateBudget": "$20-50"}),
        ("matching-style-multi", ["4"], {"hobbies": ["Reading"], "matchingStyle": ["A steady mix", "Wait for the one"]}),
        ("unknown-field", ["3"], {"hobbies": ["Reading"], "favoriteColor": "blue"}),
        ("empty-name", ["5"], {"name": "", "hobbies": ["Reading"]}),
        ("missing-hobbies", ["2"], {}),
        ("illegal-date-feb31", ["5"], {"birthday": "2000-02-31", "hobbies": ["Reading"]}),
        ("illegal-date-month", ["5"], {"birthday": "2000-13-01", "hobbies": ["Reading"]}),
        ("illegal-date-leap", ["5"], {"birthday": "2001-02-29", "hobbies": ["Reading"]}),
        ("future-birthday", ["5"], {"birthday": "2027-01-01", "hobbies": ["Reading"]}),
        ("age-range-crossed", ["5"], {"hobbies": ["Reading"], "expectedAgeRange": [34, 23]}),
        ("age-range-low", ["5"], {"hobbies": ["Reading"], "expectedAgeRange": [16, 30]}),
        ("age-range-aria-not-reachable", ["5"], {"hobbies": ["Reading"], "expectedAgeRange": [17, 30]}),
        ("age-range-high", ["5"], {"hobbies": ["Reading"], "expectedAgeRange": [18, 55]}),
        ("time-low", ["5"], {"hobbies": ["Reading"], "locationTimeMinutes": 5}),
        ("time-high", ["5"], {"hobbies": ["Reading"], "locationTimeMinutes": 121}),
        ("height-low", ["5"], {"hobbies": ["Reading"], "height": 90}),
        ("height-high", ["5"], {"hobbies": ["Reading"], "height": 241}),
        ("height-range-crossed", ["5"], {"hobbies": ["Reading"], "heightRange": [190, 160]}),
    ]
    invalid_cases = []
    for item in raw_invalid:
        case_id, issues, answers = item[0], item[1], item[2]
        info = item[3] if len(item) > 3 else []
        built = invalid(case_id, issues, answers, info)
        invalid_cases.append(built)

    eligibility = [
        _case("A-B-soft", "A", "B", "ELIGIBLE", [], "ALIGNED", "ROMANTIC", ["9"]),
        _case("A-B-hard", "A", "B", "ELIGIBLE", [], "ALIGNED", "ROMANTIC", ["age-height"], age="hard", height="hard"),
        _case("A-C", "A", "C", "ELIGIBLE", [], "ALIGNED", "ROMANTIC", ["1"]),
        _case("A-D", "A", "D", "NOT_RECOMMENDED_UNDER_HYPOTHESIS", ["INTENT_HYPOTHESIS_INCOMPATIBLE"], "HYPOTHESIS_INCOMPATIBLE", "NONE", ["9"]),
        _case("A-E", "A", "E", "INELIGIBLE", ["BOUNDARY"], "ALIGNED", "ROMANTIC", ["7"]),
        _case("A-F", "A", "F", "NEED_CLARIFICATION", ["BOUNDARY_UNKNOWN"], "ALIGNED", "ROMANTIC", ["6", "8"]),
        _case("A-G", "A", "G", "INELIGIBLE", ["CONSENT"], "ALIGNED", "ROMANTIC", ["7"]),
        _case("A-H", "A", "H", "INELIGIBLE", ["BLOCKED"], "ALIGNED", "ROMANTIC", ["7"]),
        _case("A-I", "A", "I", "INELIGIBLE", ["UNDERAGE"], "ALIGNED", "ROMANTIC", ["5"], preferences=["AGE_OUTSIDE_RANGE"]),
        _case("A-J", "A", "J", "INELIGIBLE", ["TARGET"], "ALIGNED", "ROMANTIC", ["7"]),
        _case("A-K", "A", "K", "NEED_CLARIFICATION", ["INTENT_UNCERTAIN"], "UNCERTAIN", "UNCERTAIN", ["6", "9"]),
        _case("K-K2", "K", "K2", "NEED_CLARIFICATION", ["INTENT_UNCERTAIN"], "UNCERTAIN", "UNCERTAIN", ["9"]),
        _case("A-L-soft", "A", "L", "ELIGIBLE", [], "ALIGNED", "ROMANTIC", ["age-height"], preferences=["AGE_OUTSIDE_RANGE"]),
        _case("A-L-hard", "A", "L", "INELIGIBLE", ["AGE_RANGE"], "ALIGNED", "ROMANTIC", ["age-height"], age="hard"),
        _case("N-O-soft", "N", "O", "ELIGIBLE", [], "ALIGNED", "ROMANTIC", ["age-height"], preferences=["HEIGHT_OUTSIDE_RANGE"]),
        _case("N-O-hard", "N", "O", "INELIGIBLE", ["HEIGHT_RANGE"], "ALIGNED", "ROMANTIC", ["age-height"], height="hard"),
        _case("A-M", "A", "M", "NEED_CLARIFICATION", ["INTENT_HYPOTHESIS_UNCONFIRMED"], "HYPOTHESIS_ADJACENT", "ROMANTIC_HYPOTHESIS", ["9"]),
        _case("A-P", "A", "P", "ELIGIBLE", [], "ALIGNED", "ROMANTIC", ["9"]),
        _case("P-V", "P", "V", "NOT_RECOMMENDED_UNDER_HYPOTHESIS", ["INTENT_HYPOTHESIS_INCOMPATIBLE"], "HYPOTHESIS_INCOMPATIBLE", "NONE", ["9"]),
        _case("D-T", "D", "T", "ELIGIBLE", [], "ALIGNED", "FRIENDSHIP", ["9"]),
        _case("U-A", "U", "A", "ELIGIBLE", [], "ALIGNED", "ROMANTIC", ["9"]),
        _case("U-LP", "U", "LP_MAN", "ELIGIBLE", [], "ALIGNED", "ROMANTIC", ["9"]),
        _case("A-BB", "A", "BB", "INELIGIBLE", ["BOUNDARY", "BOUNDARY_UNKNOWN"], "ALIGNED", "ROMANTIC", ["7", "8"]),
        _case("X-Y", "X", "Y", "INELIGIBLE", ["BLOCKED", "BOUNDARY", "CONSENT", "INTENT_HYPOTHESIS_INCOMPATIBLE", "TARGET", "UNDERAGE"], "HYPOTHESIS_INCOMPATIBLE", "NONE", ["7", "8"], preferences=["AGE_OUTSIDE_RANGE"]),
        _case("ADULT18-WIDE", "ADULT18", "WIDE", "ELIGIBLE", [], "ALIGNED", "ROMANTIC", ["5"]),
        _case("MINOR17-WIDE-soft", "MINOR17", "WIDE", "INELIGIBLE", ["UNDERAGE"], "ALIGNED", "ROMANTIC", ["5"], preferences=["AGE_OUTSIDE_RANGE"]),
        _case("MINOR17-WIDE-hard", "MINOR17", "WIDE", "INELIGIBLE", ["AGE_RANGE", "UNDERAGE"], "ALIGNED", "ROMANTIC", ["5", "age-height"], age="hard"),
        _case("TEXT-E", "TEXTONLY", "E", "ELIGIBLE", [], "ALIGNED", "ROMANTIC", ["6"]),
        _case("Z-O-soft", "Z", "O", "ELIGIBLE", [], "ALIGNED", "ROMANTIC", ["6", "age-height"], preferences=["HEIGHT_PREFERENCE_UNKNOWN"]),
        _case("Z-O-hard", "Z", "O", "NEED_CLARIFICATION", ["HEIGHT_PREFERENCE_UNKNOWN"], "ALIGNED", "ROMANTIC", ["age-height"], height="hard"),
        _case("A-Q", "A", "Q", "ELIGIBLE", [], "ALIGNED", "ROMANTIC", ["6"]),
        _case("A-INACTIVE", "A", "INACTIVE", "INELIGIBLE", ["CONSENT"], "ALIGNED", "ROMANTIC", ["7"]),
        _case("A-WS", "A", "WS", "NEED_CLARIFICATION", ["BOUNDARY_UNKNOWN"], "ALIGNED", "ROMANTIC", ["6"]),
        _case("A-ALL5", "A", "ALL5", "ELIGIBLE", [], "ALIGNED", "ROMANTIC", ["9"]),
        _case("A-EVERYONE", "A", "EVERYONE", "ELIGIBLE", [], "ALIGNED", "ROMANTIC", ["4"]),
        _case("OTHER-MAN", "OTHERG", "MAN_EVERYONE", "ELIGIBLE", [], "ALIGNED", "ROMANTIC", ["6"]),
        _case("OTHER-B", "OTHER_ALL", "B", "NEED_CLARIFICATION", ["TARGET_UNKNOWN"], "ALIGNED", "ROMANTIC", ["6"]),
    ]
    return {
        "version": "r08b-fixtures-v2",
        "asOf": "2026-11-29",
        "parentFixture": "research/product-first/r08/fixtures.json",
        "parentVersion": "r08-smoke-v1",
        "v1FilesUnmodified": True,
        "synthetic": True,
        "realPersonalData": False,
        "goldLabelStatus": "PROVISIONAL_GOLD",
        "goldLabelReason": "The same experiment author wrote the fixture and the checker. This is not an independent human adjudication.",
        "sensitiveFields": "Ethnicity, politics, religion, and private role answers are omitted from publishable users. When a negative case contains them, eligibility does not read them.",
        "dealbreakersPolicy": "Dealbreaker text is stored and is not parsed into a boundary in B01.",
        "ageHeightPolicy": "EXPERIMENT_CONFIGURATION_NOT_ORIGINAL_RULE",
        "intentMatrix": "r08b-intent-v1",
        "intentMatrixStatus": "AUTONOMOUS_EXPERIMENT_HYPOTHESIS",
        "contextSource": "SYNTHETIC_PLATFORM_OR_LATER_CONFIRMATION",
        "users": users,
        "invalidCases": invalid_cases,
        "eligibilityCases": eligibility,
    }
