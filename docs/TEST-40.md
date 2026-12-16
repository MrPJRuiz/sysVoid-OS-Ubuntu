# sysVoid OS Build 40 • private desktop test

Use the installed session to test these features. The live session is for
checking hardware and launching the installer. Keep Build 37 as a fallback. Builds 38 and 39 are superseded due to a Control Center startup error.
Do not select the Windows drive. See the separate machine-specific test kit.

## First session

Choose a layout in the welcome screen if the dock extension is available.
Weather is optional. Skip it to avoid city lookup. Use the first mascot icon
in the dock or Alt + Space to open Start. Choose Finish setup. All seven
tasks are optional. Use the Search tab to return to Start.

| Area | Test | Outstanding |
| --- | --- | --- |
| Desktop | Search for a document and an app. Try the four layout choices and native GNOME tiling. | Dedicated snap chooser, unified quick panel and calendar widgets |
| Windows | Open a trusted EXE or MSI. Check profile selection, desktop shortcuts and vendor removal. Start → Manage software lists Windows profiles, installed catalog packages, Snap entries and Flatpak apps where available. Removal still uses the appropriate management tools. | Automatic dependency resolution and one inventory across every package manager |
| Gaming | Check the library, controller console, graphics report, save protection and automatic profile. | Real games, anti-cheat support, controller mappings and automatic per-title tuning |
| Files | Use Super + E, Files sidebar, Network servers and Storage. Verify NAS browsing. Control Center → Storage → File actions adds optional Scripts entries in Files. Try Preview file on a short text file, Run with Windows Compatibility on a trusted installer and Open terminal here. | Dedicated Explorer redesign, spacebar preview and additional context actions |
| Setup | Pick a layout, skip or enable city weather, then open the setup checklist. | Single uninterrupted wizard with saved progress |
| Control Center | Search the sidebar for VPN, EXE, repair, files and privacy. Check Network, Storage and Help. | Full-text search of individual options |
| Performance | Compare identical benchmarks with motion off and on. Test full-screen pause. | Physical GPU, NVMe, HDR, VRR, power, memory and latency tuning |
| Live desktop | Check sky colors, rain, snow, clouds, wildlife, shooting stars, fog and mug steam. Verify Density Off. | Crossfades, lightning, seasonal scenes, synchronized login and ambient sound |
| Recovery | Open Help, run a local check and inspect the recommended actions. Set a backup destination before creating snapshots. | Full rollback drills and automatic package or driver repair |
| Shortcuts | Test Alt + Space, Super + R for search, Super + E for Files, Super + V for optional clipboard, Super + D for desktop, Super + Shift + S for capture and Ctrl + Shift + Esc for activity. | Emoji picker, shell command dialog, monitor placement and broader undo |

Super + M opens notifications. Alt + F3 opens the window menu. Existing
personal shortcut assignments can override the defaults. Clipboard history
stays off until enabled and is cleared when closed. The activity shortcut
shows resource usage. It does not terminate processes.

Record the build, hardware, action, expected outcome and actual result for
each failure. Do not publish credentials, city data, disk identifiers or
private file names in reports. This is a development image.
