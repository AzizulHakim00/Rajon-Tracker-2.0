# Test plan

Use independent temporary profiles with synthetic project and activity data. Run the complete Windows unittest suite and package smoke tests. Preserve the test log, coverage, dependency inventory and exact Git SHA for each candidate.

| Area | Evidence required |
|---|---|
| Timing and recovery | Monotonic time, cross-segment idle correction, atomic exam finish, checkpoint restart, sleep and wall-clock change |
| Database | Both legacy database shapes, retained keys and records, failed import leaves source and destination intact, verified backup and recovery |
| Reports | Selected project wins, live snapshot is consistent, formula-like cells are literal, Unicode, pagination and save errors |
| Recording | Consent and display choice, media loss or failure, validated decoding and retry, interactive scope and playback |
| Windows install | Packaged startup and encoder check, isolated setup payload extraction, clean-account practical install, upgrade and uninstall |
| Accessibility and performance | Keyboard flow, scaling matrix, Bangla text, long sessions and concurrent capture/export |

See the [developer guide](DEVELOPER_GUIDE.md), [test results](TEST_RESULTS.md) and [device checklist](RELEASE_CHECKLIST.md).
