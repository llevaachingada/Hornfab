# B2 installed dry join ledger

Zero dispatch: every row is `dispatch_allowed: false` by policy.

| plan_id | spec_id | evidence sha16 | capability | case | blockers |
|---|---|---|---|---|---|
| `6a903e62e48f0a1e` | `ecbf55495a21ab54` | `68d50d40457e60534dac6f7ee0fd1fda77a4c975669b87f32f4cb446eaf115d4` | BL_CAPABILITY_OK | MISSING | NO_CASE_FOR_PLAN, BL_PROJECT_NOT_VALIDATED, NO_DISPATCH_GRANT, DRY_EVIDENCE_ONLY |
| `329b8fe30054d6bf` | `949b2895ab07399a` | `c56c9ee87a8296a96d81241c8f9c4f101eae12d89d792c45a2cdf07cba3d14ef` | BL_CAPABILITY_OK | MISSING | NO_CASE_FOR_PLAN, BL_PROJECT_NOT_VALIDATED, NO_DISPATCH_GRANT, DRY_EVIDENCE_ONLY |
| `2f436acb47af649a` | `32ceb66647cf1ff8` | `5ec2f0e8728ae19f57fd816a58354252edaeec4c9b7f32817bc9260d88a1e68e` | BL_CAPABILITY_OK | MISSING | NO_CASE_FOR_PLAN, BL_PROJECT_NOT_VALIDATED, NO_DISPATCH_GRANT, DRY_EVIDENCE_ONLY |

## Refusal controls

| control | result | ok |
|---|---|---|
| malformed: json is not a stage plan | DataQualityError: stage plan: kind must be 'system.stage_plan_v1', got None | PASS |
| missing field: drop pose | DataQualityError: stage plan: missing required key(s) ['pose'] | PASS |
| wrong plan_id | DataQualityError: stage plan: declared plan_id '0000000000000000' does not match the payload ('6a903e62e48f0a1e'); the file was edited or mismatched | PASS |
| stale spec: declared spec_id does not match the body | ValueError: stale stage spec | PASS |
| changed/frozen request | ValueError: stage evidence differs from frozen request | PASS |
| missing mesh evidence | ValueError: mesh mismatch or distinct full-domain join unsupported | PASS |
| replay miss: no case dir | blocked: NO_CASE_FOR_PLAN | PASS |
