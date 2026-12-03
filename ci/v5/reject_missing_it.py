import os, pathlib, sys, xml.etree.ElementTree as ET
required = {
    "PublishSafetyIT": [
        "unknownCannotPublishAndAdminOrDemoCannotBypass",
        "grantedDraftPublishes",
        "publishRollsBackWithTheTransaction",
        "revokeBeforePublishHoldsTheDraft",
        "revokeAfterPublishHoldsWithoutPenalty",
        "revokedMatchHidesContact",
        "revokeRacesPublishAndDoesNotPublish",
        "blockRacesPublishAndDoesNotPublish",
        "deleteRacesPublishAndDoesNotPublish",
        "hardConstraintRacesPublishAndDoesNotPublish",
        "duplicatePublishIsIdempotent",
        "sharedUsersLockInUserIdOrder",
        "holdDoesNotAddReportOrStreak",
        "weekRunnerPublishesAndRepeatIsIdempotent",
    ],
    "ConsentLegacyIT": ["revokedStillCannotPublishWhenUnknownIsAllowed"],
    "MatchIT": [
        "matchNowIsFastAndClean",
        "realUsersAreNotPairedWithSyntheticOnesAndResetLeavesThemAlone",
        "partnerActionRefusesARealPartnerAndStepsResume",
        "deadlineTickIsIdempotentAndSyntheticPhonesGetNoCode",
    ],
    "RelationshipProfileIT": [
        "persistsAndReadsTheSnapshot",
        "sameInputDoesNotCreateAnotherVersion",
        "differentInputCreatesTheNextVersion",
        "olderSourceCannotOverwrite",
        "uniqueCurrentAndHashConstraints",
        "legacyProfileAndTasteStayReadable",
        "deletingUserIsRefusedAndEraseRemovesRows",
        "delayedSourceCannotReplaceAHigherWatermark",
        "returningToAnEarlierHashCreatesAnotherVersion",
        "claimedSourceMustMatchTheStoredProfileVersion",
        "sameSourceDifferentContentIsADeterministicConflict",
        "modelRevisionIsRefused",
        "revokedGenerationCannotWriteAndANewGenerationCan",
        "matchingConsentAndModelExportDoNotGrantProcessing",
        "offeredSnapshotMustMatchTheServerProjection",
        "concurrentSavesKeepASingleCurrentRow",
        "retractCurrentBlocksTheOldGeneration",
        "eraseRacesSaveAndLeavesNoReadableProfile",
    ],
    "ProfileExtractionIT": [
        "provisionalFeatureIsStoredAsARevision",
        "modelExportAbsentDoesNotCallTheModel",
        "processingGrantIsRequired",
        "revokedModelExportDiscardsTheInFlightResult",
        "revokedProcessingDiscardsTheInFlightResult",
        "changedSourceDiscardsTheModelResult",
        "sameInputDoesNotCallTheModelTwice",
        "invalidJsonOrTimeoutLeavesTheDeterministicSnapshot",
        "degradedAttemptCanBeRetried",
        "deletingUserCannotWrite",
        "concurrentExtractsCallTheModelOnce",
        "forgedEvidenceDoesNotChangeTheCurrentHash",
        "scenarioChoiceCanSupportASignalWithoutExportingThePrompt",
        "oldExportEpochCannotWriteAfterRegrant",
        "revokeBeforeSendDoesNotCallTheModel",
        "expiredRunningAttemptIsReclaimedAndStaleFenceCannotWrite",
        "exhaustedLeaseDoesNotStayRunning",
        "missingOrCompletedTaskCannotCommit",
        "modelExceptionDoesNotLeaveTheTaskRunning",
        "unapprovedFreeTextAndSameLetterDoNotBecomeMeaning",
    ],
    "FeedbackEventIT": [
        "sameKeyIsOneRow",
        "replayMatchesTheStoredProjection",
        "eraseRemovesTheActorAndBlocksLearning",
        "concurrentAcceptsKeepOne",
        "acceptAndRetractBothRemainAndLearningStops",
        "secondConsumptionDoesNotClaimAgain",
        "erasedUserCannotAppendLater",
        "failedClaimRetriesAndASecondPolicyIsSeparate",
        "claimRollsBackAndRevokeKeepsTheArtifactTrace",
        "eraseRacesAppendAndRevokeRacesClaim",
    ],
    "ProfileLearningIT": [
        "proposalIsStoredBeforeItIsConfirmed",
        "confirmationWritesOneProfileVersion",
        "rejectionAndExpiryDoNotEnterTheProfile",
        "pendingProposalIsNotReadableByMatching",
        "illegalFeatureAndHardConstraintAreRejected",
        "crossUserAndMissingConsentAreRejected",
        "retractedSourceDoesNotWrite",
        "secondConfirmDoesNotApplyTwice",
        "oldVersionDoesNotOverwrite",
        "concurrentConfirmsLeaveOneCurrentVersion",
        "eraseRacesConfirm",
        "confirmRollsBackWithTheConsumption",
        "replayReadsTheStoredProfile",
        "questionnaireEvidenceSurvivesOnePreferenceUpdate",
        "reprojectionKeepsTheConfirmedPreference",
        "revokedGenerationDoesNotUseTheCommandFlags",
        "concurrentProfileWritesLeaveOneCurrentSnapshot",
        "storedProposalCannotBeExtendedOrRebound",
        "retractingTheSourceRemovesDerivedEvidence",
    ],
    "StrategyEvaluationIT": [
        "publishedSnapshotStaysBoundAfterALaterProfile",
        "missingLearningConsentStillRecordsTheGroup",
        "profileLearningDoesNotBlockGroupEvaluation",
        "revokedSourceWithdrawsTheObservation",
        "secondClaimDoesNotRestoreAWithdrawnObservation",
        "erasureDropsTheObservationFromTheLegalSet",
        "proposalCannotBeActivated",
        "oneAcceptDoesNotCreateMutualLabels",
        "correctedOrUnknownSourceIsRefused",
        "oneConsentDoesNotAuthorizeBoth",
        "withdrawLeavesTheOtherObservation",
        "replayDoesNotDuplicateOrRestore",
        "concurrentBuildsLeaveOneObservation",
        "datasetChangeInvalidatesProposalAndCalibration",
    ],
    "MatchLabIT": [
        "anonymousAndUserAreRejectedAndAdminCanScoreWithoutWritingProfiles",
    ],
    "ProductProfileIntegrationIT": [
        "projectsOnboardingIntoTheAuthoritativeSnapshot",
        "answerEditKeepsOtherEvidenceAndConfirmedPreference",
        "revokeAndRegrantFollowTheLifecycle",
        "catalogCoverageStaysExplicit",
        "correctionRacesAProfileSaveWithoutSplittingTheReadableSnapshot",
    ],
    "AccountLifecycleIT": [
        "deleteStopsProcessingAndDoesNotClaimFullErasure",
        "repeatedDeleteAndLateTasksDoNotRestore",
        "externalFailureStaysPartial",
        "consentRevokesAreSeparate",
        "anotherUserIsUntouched",
        "revokeRacesAProfileSave",
        "deleteRacesLearningConfirm",
        "deleteRacesFeedbackAppend",
        "deleteRacesGroupObservation",
        "bothUsersDeleteTogether",
        "deleteRacesExtraction",
        "consentRevokeRacesProfileUpdate",
    ],
    "LegacyProductModeIT": [
        "legacyDeleteDoesNotOpenV4Erasure",
        "v3LearningRemainsEnabled",
    ],
    "PurposeConsentIT": [
        "scenarioMatrixAtoV",
        "databaseEvidenceAndPolicyDigestsMatchServer",
    ],
    "PurposeConsentHardeningIT": [
        "negativeGatesAndIdempotentReplay",
        "transactionRollsBackOrphanReceipt",
        "concurrentGrantsKeepSingleLatestPointer",
        "eraseRevokesWritableUnderCallerTransaction",
    ],
    "PurposeConsentAuthorityIT": [
        "threeWayBindingAndLegacyGateCounterExamples",
    ],
    "TrustedUserKnowledgeIT": [
        "onboardingToTrustedKnowledgeMatrix",
        "flywayV29TablesExist",
        "flywayV30ColumnsExist",
        "flywayV31SupersededSnapshotKeyReleased",
        "finalAuthorityAndLifecycleGates",
        "authorityLineageCounterexamples",
        "proposalDependencyRevisionBinding",
        "knowledgeAuthorityConcurrency",
    ],
    "MessageDittoIT": [
        "sessionPersistsAndOwnerOnly",
        "messageIdempotencyAndConflicts",
        "contextUsesOnlyConfirmedOwnData",
        "modelGatesRefuseWithoutConsentExportKillSwitchOrBudget",
        "budgetLedgerConcurrencySettlementAndUnknownCharge",
        "quarantineAndToolDenials",
        "messageEvidenceRejectsAssistantForeignAndBadOutput",
        "verticalConfirmStopAndLateResult",
        "consentRevokeBlocksLateCommit",
        "recoverableWriteLimitsAndM1M2Gates",
        "concurrentSameMessageHasSingleExecutor",
        "stopDuringHeldTurnRejectsLateCommitOnce",
        "logicalTaskKeyBindsContextAndReusesRetryBudget",
        "executionAuthorityFailAndStaleRecovery",
        "flywayV32TablesExist",
    ],
    "AdminControlPlaneIT": [
        "userTokenCannotAccessAdminAndUnauthenticatedIs401",
        "disabledAdminRejectedAndReadOnlyCannotPublish",
        "noBudgetPermCannotReviseAndSecurityAuditorCannotPublish",
        "proxyConsentConfirmEndpointsAbsentAndHardBan",
        "secretsNotEchoedIllegalCredentialAndSsrfRejected",
        "draftNotConsumedPublishCasIdempotencyRollbackAndResolver",
        "publishThenDittoOpenConsumesMaxTurnsAndDisableSessions",
        "hardGatePaidCallsStayZeroAndHardGateConfigRejected",
        "budgetReviseDoesNotResetConsumedAndUnknownUncleared",
        "overviewSafetyAuditAndLiveVerifiedRejected",
        "costLedgerDoesNotCoerceUnavailableToZero",
        "usersReadDoesNotImplyGlobalDataScope",
    ],
    "AdminControlPlaneFinalIT": [
        "wrongPasswordPersistsFailedAttempts",
        "lockoutThresholdRejectsCorrectPassword",
        "concurrentBadPasswordsDoNotLoseCounts",
        "disabledAdminSessionCannotWrite",
        "concurrentSameIdempotencyKeyPublishesOnce",
        "sameIdempotencyKeyDifferentBodyConflicts",
        "concurrentPublishVersionsLeaveOneCurrent",
        "publishValidationFailureLeavesNoSuccessAudit",
        "newResolverReadsCommittedSafetySwitch",
        "corruptPublishedSafetyPayloadFailsClosed",
        "publishRouteRejectsUnknownVersions",
        "publishBudgetPolicyRejectsUnknownDraftVersion",
        "notImplementedProtocolCannotPublishExecutableRoute",
        "promptDraftDoesNotChangePublishedRuntime",
        "publishedPromptReachesExecutionConfig",
        "newRouteFreezesDigestOnNewSession",
        "historicalTurnResolvesFrozenConfig",
        "failedTurnReclaimKeepsFrozenRoute",
        "modelAndPolicyPublishDoNotResetConsumed",
        "lowerLimitBlocksOverHeadroomReserve",
        "blockedAccountRejectsNewReserve",
        "unknownChargeSurvivesRevise",
        "promptCannotBypassToolAllowlist",
        "illegalProviderUriAndCredentialHostMismatchRejected",
        "adminToM3OfflineStubClosedLoop",
    ],
}
surefire_required = {
    "ProfileExtractionParserTest": [
        "acceptsOnlyAFeatureArray",
        "stripsAFenceAndRejectsMissingOrBrokenJson",
        "readsTheTaskShapeAndDoesNotRewriteCodes",
    ],
    "ProfileAblationRunnerTest": [
        "preflightNamesTheStageWithoutPrintingTheKey",
    ],
    "MatchLabFilterTest": [
        "aClosedSwitchRejectsTheApiBeforeTheRestOfTheChain",
        "enabledWithoutANamedEnvironmentStaysClosed",
        "productionStaysClosedWhenTheSwitchIsOn",
        "aNamedIsolatedEnvironmentReachesTheChain",
        "anOpenSwitchLeavesOtherPathsAlone",
    ],
    "ProductIntegrationSettingsTest": [
        "legacyIsTheDefaultAndIntegrationTestDoesNotEnableProduction",
        "defaultStaysLegacyWithoutAnEnvironment",
        "illegalModeFailsClosed",
        "testModeWithoutEnvironmentFails",
        "productionProfileRejectsTestMode",
        "isolatedEnvironmentAcceptsTestMode",
        "isolatedDatasourceIsRequired",
    ],
    "V4VectorSyncTest": [
        "syncIsIdempotentAndAStaleVersionCannotOverwrite",
        "withdrawnSubjectLeavesTheIndex",
        "hashingSyncIsAnEngineeringStandIn",
        "productionCollectionIsRefused",
        "syntheticPopulationBaselineStaysTwoHundred",
    ],
}
reports = pathlib.Path("aiditto-app/target/failsafe-reports")
guard = list(pathlib.Path("aiditto-app/target/surefire-reports").glob("TEST-*TestDatabaseGuardTest.xml"))
out = pathlib.Path("../ci-meta")
out.mkdir(parents=True, exist_ok=True)
lines = []
blocked = []
failures = []

def clean(text):
    text = " ".join((text or "").split())
    lowered = text.lower()
    if any(word in lowered for word in ("password", "jdbc:", "api-key", "api_key", "bearer ")):
        return "(redacted)"
    return text[:240]

def note_failure(class_name, case):
    bad = case.find("failure")
    if bad is None:
        bad = case.find("error")
    if bad is None:
        return
    where = ""
    for line in (bad.text or "").splitlines():
        if ".java:" in line and "at " in line:
            where = line.strip()
            break
    failures.append(f"{class_name}.{case.attrib.get('name', '')} {clean(bad.attrib.get('message', ''))} {clean(where)}")

if not guard:
    blocked.append("TestDatabaseGuardTest report missing")
    lines.append("TestDatabaseGuardTest MISSING")
else:
    groot = ET.parse(guard[0]).getroot()
    gtests = int(groot.attrib.get("tests", "0"))
    gfail = int(groot.attrib.get("failures", "0")) + int(groot.attrib.get("errors", "0"))
    gskip = int(groot.attrib.get("skipped", "0"))
    lines.append(f"TestDatabaseGuardTest tests={gtests} failures={gfail} errors=0 skipped={gskip}")
    if gtests <= 0 or gfail or gskip:
        blocked.append("TestDatabaseGuardTest")
    for case in groot.findall("testcase"):
        note_failure("TestDatabaseGuardTest", case)
for name, methods in required.items():
    files = sorted(reports.glob(f"TEST-*{name}.xml"))
    if not files:
        blocked.append(name + " report missing")
        lines.append(name + " MISSING")
        continue
    root = ET.parse(files[0]).getroot()
    tests = int(root.attrib.get("tests", "0"))
    skipped = int(root.attrib.get("skipped", "0"))
    fail_n = int(root.attrib.get("failures", "0"))
    err_n = int(root.attrib.get("errors", "0"))
    seen = []
    for case in root.findall("testcase"):
        seen.append(case.attrib.get("name", ""))
        if case.find("skipped") is not None:
            blocked.append(name + "." + case.attrib.get("name", "") + " skipped")
        note_failure(name, case)
    missing = [method for method in methods if method not in seen]
    lines.append(f"{name} tests={tests} failures={fail_n} errors={err_n} skipped={skipped} methods={len(seen)}")
    if tests <= 0 or skipped or fail_n or err_n or missing:
        blocked.append(name)
    for method in missing:
        lines.append(f"{name}.{method} NOT_RUN")
surefire = pathlib.Path("aiditto-app/target/surefire-reports")
for name, methods in surefire_required.items():
    files = sorted(surefire.glob(f"TEST-*{name}.xml"))
    if not files:
        blocked.append(name + " report missing")
        lines.append(name + " MISSING")
        continue
    root = ET.parse(files[0]).getroot()
    tests = int(root.attrib.get("tests", "0"))
    skipped = int(root.attrib.get("skipped", "0"))
    fail_n = int(root.attrib.get("failures", "0"))
    err_n = int(root.attrib.get("errors", "0"))
    seen = []
    for case in root.findall("testcase"):
        seen.append(case.attrib.get("name", ""))
        if case.find("skipped") is not None:
            blocked.append(name + "." + case.attrib.get("name", "") + " skipped")
        note_failure(name, case)
    missing = [method for method in methods if method not in seen]
    lines.append(f"{name} tests={tests} failures={fail_n} errors={err_n} skipped={skipped} methods={len(seen)}")
    if tests <= 0 or skipped or fail_n or err_n or missing:
        blocked.append(name)
    for method in missing:
        lines.append(f"{name}.{method} NOT_RUN")
version = pathlib.Path("../ci-meta/postgres-version.txt")
pg = version.read_text(encoding="utf-8").strip() if version.exists() else "unread"
sha = os.environ.get("GITHUB_SHA", "")
url = f"{os.environ.get('GITHUB_SERVER_URL', '')}/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}"
text = "\n".join(lines)
(out / "it-summary.txt").write_text(text + "\n", encoding="utf-8")
summary = [
    "## V5 CI integration",
    "",
    f"- commit: `{sha}`",
    f"- run: {url}",
    f"- postgres: {clean(pg)}",
    "",
    "```",
    text,
    "```",
]
if failures:
    summary.extend(["", "Failures:"])
    summary.extend(f"- `{item}`" for item in failures[:20])
if blocked:
    summary.extend(["", f"Acceptance blocked: {', '.join(blocked)}"])
body = "\n".join(summary) + "\n"
print(body)
for item in blocked[:20]:
    print(f"::error title=v5-integration::{item}")
for item in failures[:12]:
    print(f"::error title=v5-integration::{item}")
step = os.environ.get("GITHUB_STEP_SUMMARY")
if step:
    with open(step, "a", encoding="utf-8") as handle:
        handle.write(body)
if blocked:
    print("ACCEPTANCE_BLOCKED " + ", ".join(blocked))
    sys.exit(1)
