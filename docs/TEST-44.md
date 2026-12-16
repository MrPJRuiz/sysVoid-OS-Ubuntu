# sysVoid Files • Build 44

The installed desktop uses GNOME Files (Nautilus). Open it with Super + E, the folder icon on the dock, Start → Files or Control Center → Storage. The standalone Build 43 Explorer was removed. The live installer uses its own desktop.

## Working with files

- The sidebar uses native locations and GTK bookmarks. First login seeds available standard folders and File System when no bookmark file exists. Use Ctrl + D to add your own. Mounts and shares remain under GNOME's control.
- Select a file and press Space for GNOME Sushi preview. Press Escape to dismiss it. Use Ctrl + T for a new tab, Ctrl + L for the location and Ctrl + F to search.
- Right-click one local EXE or MSI to run or install it. Both actions use the existing compatibility launcher and ask for trust and a profile. The install option presents installer guidance. Pick an actual installer and reuse its profile for updates. Windows profiles do not isolate software from your personal files.
- Right-click a local item and open **sysVoid** to copy its full path, open a terminal or request a ClamAV scan. Regular files also offer SHA-256. Images can be set as the wallpaper in both color modes. Keep the image in place. Reapply the sysVoid theme in Theme Studio to restore changing scenes.
- Scan for Malware runs on demand and reports results without removing anything. FreshClam needs internet for its first signature update. Until daily definitions are available the action displays a warning. Check the summary for errors or skipped files.
- Open as Administrator opens a local folder through GVfs with authentication. Review the folder before modifying protected files. The desktop app stays in the user session.
- Native Files handles compression, extraction, multiple selections, tabs, drag and drop, transfers and Trash. Legacy Scripts entries remain optional. The sysVoid extension leaves remote and multi-item menus alone.

## Desktop verification

After installation run `bash tests/explorer-smoke.sh` in a disposable GNOME session. Test Space, both Windows actions with cancellation, a checksum against sha256sum, path copying, a folder with spaces and a temporary archive. Test the light, dark and high-contrast preferences. Check NAS browsing, transfers and Trash recovery with disposable files. Verify a first signature update before testing on-demand scanning. Never use the Windows system disk as a test destination.
