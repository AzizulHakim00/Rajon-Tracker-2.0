# Alpha limitations

- Selected-display capture requires clean-device checks with mixed scaling, hotplug, locked desktop, sleep and Windows media playback. The synthetic Windows recording tests exercise encoder transitions and decoded output.
- Manual capture is available. Examination clips, a recording catalog, legacy video conversion and configurable retention are pending. The recorder currently stops at a per-file cap or when free space falls below a fixed threshold.
- Database backup and legacy import are available. Restore preview, full-data archive restore and automatic migration of the actual video files are pending. Imported legacy database metadata preserves original video references.
- Project editing, templates, restore from archive, permanent-delete UX, tags, advanced analytics, exam countdown and full onboarding preferences are incomplete.
- PDF font coverage depends on installed fonts. The automated suite verifies English and Unicode export with fixtures. Full Bangla rendering, high-DPI accessibility and keyboard acceptance need a device review.
- Reports render on a worker after acquiring the database snapshot. Cancellation, large-data stress coverage, diagnostics sanitization and comprehensive performance assessment remain open.
- Windows 10 compatibility, signing and publication are pending separate verification and authorization.
