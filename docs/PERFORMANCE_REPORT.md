# Alpha performance measurements

Windows 11 x64 build 26300, Intel64 family 6 model 140, CPython 3.13.5 and SQLite 3.49.1. A temporary database contained one synthetic project, 1,000 completed sessions and 10,000 foreground segments. The timings below were measured locally with perf_counter.

| Operation | Runs | Median | Maximum |
|---|---:|---:|---:|
| Grouped project usage query | 25 | 4.2 ms | 7.4 ms |
| Project snapshot | 25 | 39.4 ms | 54.5 ms |
| Excel workbook render and write | 5 | 6.13 s | 6.59 s |

Workbook creation and serialization dominated this sample, so rendering runs on a background worker. Snapshot acquisition remains synchronous. These measurements do not cover live recording CPU, memory, mixed display scaling, startup latency or long-running workloads.
