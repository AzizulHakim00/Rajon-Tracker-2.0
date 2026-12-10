# Troubleshooting

- If the portable app cannot start, extract the complete ZIP and keep the _internal directory beside the executable. Verify the SHA-256 checksum before testing a fresh copy.
- If recording fails, confirm the workstation is unlocked, the display configuration is stable and free space exceeds 256 MiB. Retry with the desired display selected.
- If a report cannot be saved, close the file in other apps and choose a writable folder. Report generation may take time for a large profile.
- Check %LOCALAPPDATA%\Rajon Tracker 2.0\logs for startup errors. Logs can contain private local paths or diagnostic details. Review and redact them before sharing.
- If a legacy import fails, keep the original database and use an unused destination profile. See the [migration guide](MIGRATION_GUIDE.md).
