# First setup • Build 50

## Installing on a shared computer

1. Create the administrator account and choose a strong password. Keep automatic login off on shared machines.
2. Choose **Add standard users** to enter up to 12 usernames separated by commas. The installer shows the lowercase sign-in names. Each must start with a letter and contain only letters, digits, underscores and hyphens, up to 32 characters.
3. Confirm the time zone in the installer. The system clock and zone are shared by all users.
4. At the login screen, have each person select their own name and set a password promptly. **Anyone with access to the login screen can claim an unclaimed account.** Add absent people later through Settings → Users.

The live installer hands off only the extra usernames. A one-time service asks AccountsService to create standard accounts in set-password-at-login mode before the display manager starts. Existing users and groups are never repurposed. If a name is missing, check Settings → Users and the journal for sysvoid-first-users.service. The administrator can review /var/lib/sysvoid/first-users.failed if provisioning failed.

## Each person's first login

- Review date and time, then choose the desktop layout. Settings → Date & Time changes the computer's clock.
- Choose **Allow · Turn on Location Services** to enable system location requests for your account. The wallpaper requests a city-level location once. A separate system permission prompt may appear. If unavailable, enter a ZIP or city and state. Search sends that text to Open-Meteo. Select the matching region before enabling weather.
- Choose **Use local time only** to keep the animated day cycle and matching colors without weather queries. Theme Studio controls these preferences for each account. The standard image includes no saved city. Weather consent does not enroll anyone in news or other services.
- Choose apps and desktop shortcuts. Steam is included. Its first launch can download updates. VLC, 7-Zip, GIMP, LibreOffice and OBS use system packages. An administrator must approve missing packages. Other users can choose their own shortcuts for existing packages. The 7-Zip shortcut lists archive contents.
- Battle.net downloads a checksum-pinned Blizzard installer and starts it in the user's Windows profile. Complete the vendor prompts and sign in. The launcher must finish installing before a shortcut can appear. This does not install games or guarantee compatibility.
- Reopen **Start → Finish setup → Choose applications** to retry. Existing personal shortcuts are preserved.

## Offline installation

Build 49 fixes offline installation. Build 50 also consolidates the location prompts. Builds 46 through 48 include a
32-bit JPEG XL package incompatible with the 64-bit desktop update. The
offline Steam step fails on those images. Use the corrected image for a
fresh install. If installation has already failed on a disk containing
personal files, back up those files before making further changes.

The image builder checks matching desktop and Steam package versions.
When refreshing the desktop lock, review the i386 candidates in the same
signed repository snapshot. Include Steam in the offline APT simulations
for both graphics configurations and test an actual offline installation.

## Validation checklist

Use a disposable VM. Check Back and Next with and without extra users. Test duplicate and reserved names. Confirm the additional user has no administrative privileges and receives the password prompt. Sign out and sign in again to check normal authentication. Test two different wallpaper choices, decline automatic location, try a ZIP with a leading zero and verify independent shortcuts. Check that cancelled app authorization can be retried. Confirm Settings opens Displays and Power directly.
