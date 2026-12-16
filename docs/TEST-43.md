# sysVoid Explorer • Build 43

On a new installation, open **File Explorer** from Start, press **Super + E** or use the folder icon in the dock. Existing custom shortcuts or dock settings can override these defaults. The live installer uses its own desktop.

## Working with files

- Select a local item and press **Space**. Press **Escape** or **Space** again to close the preview. Supported text files up to 256 KiB and images up to 32 MiB can display inline. Other files, including EXE and MSI installers, show details only.
- Double-click to open a folder or file. Windows installers use the existing trust prompt. Check the source before running an installer.
- **Ctrl + L** focuses the location. **Ctrl + F** filters the current folder. Press Enter to return to the list. **Ctrl + H** toggles hidden files while the list has focus.
- Use **Alt + Left**, **Alt + Right** and **Alt + Up** for navigation. Change the sort order to see the newest or largest items first.
- Right-click an item to copy its path, rename it, open a terminal, or show it in GNOME Files. **F2** renames the selected item.
- Use **Ctrl + C** or **Ctrl + X**, open another folder in the same window and press **Ctrl + V**. Paste in a different window copies the item. GNOME Files performs the transfer.
- **Delete** asks before moving the selected item to Trash. Use **Trash** in the sidebar for recovery.
- Use **Open in Files** for multiple selections, tabs, bulk transfers or recursive search. Drives, network shares and Trash also open there.

## Verification

Run `dbus-run-session -- xvfb-run -a bash tests/explorer-smoke.sh` with GTK 4, PyGObject, Nautilus, Xvfb and xdotool installed. Use a disposable test session. The script uses a temporary home and the default virtual display scale.

On the installed desktop verify the three launch points, thumbnail and text previews, an existing-name conflict, the Windows trust prompt, and a NAS folder with spaces in its name. Test recovery using a disposable document. Leave the Windows system disk untouched.
