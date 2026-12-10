# Windows alpha installation

Verify the checksum in the accompanying SHA256SUMS file with Get-FileHash -Algorithm SHA256. Use a test account without production monitoring data.

## Portable

Extract the whole ZIP to a folder you can write to. Open the Rajon_Tracker folder and double-click Rajon_Tracker.exe. Keep the _internal directory beside the executable.

## Setup

Run the unsigned setup EXE in the test account and follow the wizard. Start Rajon Tracker 2.0 from the Start menu. Use Windows Settings → Apps to uninstall. Setup and uninstallation preserve the profile in Local AppData.

## Data and backup

The default profile is %LOCALAPPDATA%\Rajon Tracker 2.0\. Settings offers a database backup. Keep database backups and any separately copied recordings in a private location. To manually restore an alpha database backup, close the application, copy the entire existing 2.0 profile to a safe location, then restore the verified database into a new test profile. Keep the original profile and compare record counts and totals before using the restored profile further. See the [migration guide](MIGRATION_GUIDE.md).

## Capture

Open a sample project, start a session, choose Record screen, select the display and confirm. Use two displays with visibly different synthetic windows to verify the capture bounds. Stop the recording and open the MP4 from Recordings folder in Windows Media Player.
