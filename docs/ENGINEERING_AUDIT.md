# Engineering audit

| Source | Tip inspected | Windows evidence |
|---|---|---|
| Ragon-Tracker main | 88bac68978bb45aeacf776e90ffa30e64e394c96 | [Failed run](https://github.com/AzizulHakim00/Ragon-Tracker/actions/runs/48010052546) |
| Ragon-Tracker exam feature | cc622b11820c739c973a52d96351216ff580b772 | [Successful run](https://github.com/AzizulHakim00/Ragon-Tracker/actions/runs/48010428183) |
| Ragon-Tracker H.264 hotfix | 4173b211539608648666e300d058172df4fb9b2b | [Successful Windows and frozen encoder checks](https://github.com/AzizulHakim00/Ragon-Tracker/actions/runs/48066425791) |
| Tracker-v2 main | c7b44e003097bad5cf420c66ff25da05e1d7e44c | [Successful Windows build](https://github.com/AzizulHakim00/Tracker-v2/actions/runs/48498655833) |

The production repository had no refs when checked. Neither predecessor had tags or published GitHub releases in the checked inventories. The original repository has an open [recording hotfix PR](https://github.com/AzizulHakim00/Ragon-Tracker/pull/1).

| Severity | Code and root cause | Engineering decision and acceptance |
|---|---|---|
| High | Tracker-v2 uses desktop-wide gdigrab in services/screen_recorder.py. The original hotfix scopes its Qt capture to a selected screen but produces frames on the GUI thread. | Keep the child encoder and require selection using Windows native display coordinates. Interactive multi-monitor and mixed-DPI checks must prove the capture stays within the selected display. |
| High | Tracker-v2 closes only the current segment in TrackerService.pause_session. The hotfix trims more segments using wall-clock cutoff and can miscount after clock adjustment. | Use monotonic, session-relative positions for all foreground segments and correct the full idle interval in the same transaction as session state. Test closed and open segments across a shifted wall clock. |
| High | Both projects share the same default profile. The hotfix has recording event metadata absent from Tracker-v2. | Keep an independent profile and explicitly import a verified copy. Preserve metadata, identifiers, and external video references. Test both schemas and reject inconsistent copies. |
| High | Recorder success in Tracker-v2 depends on process status and file size. The hotfix includes playback validation and conversion. | Decode staged output before marking ready and preserve the original during conversion. Verify failure and interrupted-process cases with synthetic inputs. |
| Medium | MainWindow.save_report exports the running project before the selected project and writes synchronously. The hotfix provides a Qt background worker. | Give selection priority and freeze the live snapshot before rendering on a worker. Test distinct selected and running projects. |
| Medium | Tracker-v2 has a broader process-based browser map and keyword classification in services/window_monitor.py. | Preserve the more complete implementation and keep contextual labels separate from verified websites. |
| Medium | Tracker-v2 project deletion is really archive, while its confirmation says permanent deletion. | Use explicit archive wording and provide a distinct, confirmed destructive operation when implemented. |
| Release gate | Both projects bundle Qt and an FFmpeg build with libx264. Neither tree contains a selected application source license. | Verify actual wheel and encoder licensing, corresponding-source terms, branding rights, and product licensing before publishing binaries. |

The baseline preserves Tracker-v2 Git ancestry. Hotfix-inspired changes are documented here. GitHub Actions success establishes build evidence only. Physical-device acceptance, release rights, and full dependency review are separate gates.
