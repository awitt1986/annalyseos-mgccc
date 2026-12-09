# Component Test & Failure-Mode Gap Checklist

## Assignment Digital Twin
- [x] Empty twin is not submission-ready
- [x] Pending requirement blocks readiness
- [x] All verified requirements permit review-ready state
- [x] Duplicate requirement ID raises error
- [x] Requirement source reference cannot be blank
- [ ] Requirement version/supersession support
- [ ] Changed requirement invalidates dependent validation evidence
- [ ] Artifact from another assignment cannot attach
- [ ] Conflicting source facts remain visible
- [ ] Serialization/schema version round-trip
- [ ] Malformed import rejected without damaging existing twin

## Workspace Guardian
- [x] Unchanged starter candidate blocked
- [x] Changed candidate accepted by basic integrity layer
- [x] Wrong file type blocked
- [x] Fingerprint changes with content
- [x] Corrupt DOCX/XLSX/PPTX blocked (structural check only; not yet quarantined)
- [x] Candidate modification after validation makes readiness false (via is_ready)
- [ ] Same-name files in different directories retain separate lineage
- [ ] Candidate linked to wrong assignment blocked
- [ ] Missing source handled according to assignment type
- [x] Symlink protection (path traversal still open)
- [x] Very large file handling/resource limits

## Cross-component
- [ ] Twin references candidate fingerprint
- [x] Validator evidence binds to exact candidate hash
- [x] Candidate changes invalidate twin readiness
- [ ] Incident record created for guardian hard failure
- [ ] Continuity checkpoint captures last-good candidate and next action
- [ ] Policy engine blocks private/proprietary test fixture from publish path

## Release gate
Do not call the component production-ready until every critical failure mode has a deterministic test, expected error classification, safe recovery path, and regression test.
