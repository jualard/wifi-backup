# WifiBackup

Portable Windows utility built with Python and customtkinter to inspect saved Wi-Fi profiles and keys before formatting, check active link speed, scan nearby signals, and export a single .TXT report.

- Author: JUALARD (https://github.com/jualard)
- Links: https://links.jualard.workers.dev/

## Features (v1.1.0)

- Dark Windows 11-style interface with bilingual ES / EN toggle.
- Saved profiles and keys (mask/unmask, copy selected key).
- Active link speed (RX/TX Mbps) and nearby signals scan (SSID, signal %, channel, estimated speed).
- Single .TXT export (wifi_respaldo_HOSTNAME.txt).
- Portable PyInstaller build with .ico taskbar/window fix, version_info.txt, and UAC support.

## Build

```bat
build_portable.bat
```

## Notes

- Windows cannot decrypt passwords of unsaved neighbor Wi-Fi networks.
- Run only on systems you administer or are authorized to audit.
