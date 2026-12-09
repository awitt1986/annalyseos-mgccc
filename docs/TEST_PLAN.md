# Test Plan

## Layers
1. Unit tests: pure state/hash logic.
2. Contract tests: serialized twin/validator result schemas.
3. Golden-file tests: synthetic DOCX/XLSX/PPTX fixtures.
4. Failure injection: corrupt files, stale candidate, conflicting requirements, unavailable dependency.
5. Integration: twin + candidate fingerprint + validation evidence.
6. Security/policy: private-data and secret fixtures cannot enter publish package.
7. Regression: every fixed bug gets a permanent fixture/test.

## Fail-system pattern
`detect -> classify -> capture sanitized context -> contain -> recover/fallback -> re-test -> close incident`

## Required incident fields
incident_id, correlation_id, module, entity_id, error_class, severity, last_good_state, retry_count, fallback_used, recovery_action, verification_result, status.
