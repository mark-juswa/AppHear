# Settings tidy-up + login / sign-up restored - 2026-11-29

Branch `claude/settings-auth-5e8484`, cut from the frozen baseline (`avatar-baseline-2026-11-29`). Plan approved by the
user before any code. Not a redesign: same colors, fonts, row / pill / coffee-panel components.

## What was wrong

* **Login / sign-up were never deleted.** The full Supabase account flow from 2026-09-28
  ([profile-account-restoration-results-2026-09-28.md](profile-account-restoration-results-2026-09-28.md)) is still
  in the code, behind the debug flag `-PprofileAccounts=true`. The Live Lab flag set (`I:/AppHear-AvatarSignsV2/flags.txt`)
  never had it, the no-keys build blanks the Supabase URL / key, and the worktree the private APKs were built from has
  no Supabase keys. So every recent APK was guest-only.
* **Settings** (Profile tab, "Preference / Your Setting"): 13 rows in one list, no grouping, long texts. "Text-to-ASL
  character" does nothing (`AslSingleAvatarPolicy` always plays the Original); "Account Sync" repeats the profile card.
* The separate `SettingsFragment` page is unreachable (nothing navigates to it). Left as is.

## What changed

| Flag | Change |
|---|---|
| `settingsV2` (new, debug, default off) | Profile page settings grouped: Signing / Recognition / Two devices / Voice / About / Developer. Removed: Text-to-ASL character (dead), Account Sync (duplicate of the card). Privacy + About merged. Renamed: Signer, Sign mode, Phone-to-phone only, Display name, Voice, Speech input. Shorter texts, rows 8 dp apart instead of 10-12. A group caption hides when none of its rows is in the build. Heading "Your / Settings". Guest profile card no longer shows three empty, disabled profile fields (they appear once signed in). |
| `profileAccounts` (existing) | Now also requires a configured backend (`AppConfiguration.supabaseConfigured`): a build without keys stays guest-only instead of showing a login that cannot work. Remembered session restored at app start (`AccountServices.restoreAtStart`, from `AppHearApplication`), so the two-device display name knows the account name before Profile is opened. |

Files: `res/layout/profile_settings_v2.xml` (same view IDs as the old rows, so `SettingsContent` wires both),
`res/values/settings_v2_strings.xml`, `ui/profile/ProfileFragment.kt` (swaps the panel when the flag is on),
`ui/settings/SettingsContent.kt` (null-safe for missing rows, v2 status texts, hide empty groups),
`data/profile/AccountServices.kt`, `AppHearApplication.kt`, `build.gradle.kts` (flag), test
`ui/settings/SettingsV2LayoutTest.kt`.

Not changed: recognition, fingerspelling, avatar clips / signers / catalog, two-device (keeps its own anonymous
Supabase session), the account code itself (login, register, remember me in Android Keystore, edit name / username /
photo, logout).

## Guest vs account

Everything works as a guest: all settings are on-phone preferences. An account adds the synced profile (name,
username, photo) and the default two-device display name. No other restriction. Guest: card shows "Guest" and a
Login / Register button; signed in: name + email, Edit profile, Logout.

Not added: "Forgot password" (Supabase's reset email links to a web page this project does not have), delete account
(needs a server function / service key), change password (would be new UI; possible follow-up).

## Build

Add `-PsettingsV2=true -PprofileAccounts=true` to the Live Lab + avatar flags. Supabase URL / anon key come from the
git-ignored `android/gradle.properties` (copied from the main checkout's); never committed. Build script:
`I:/AppHear-SettingsAuth/build-lab.ps1` (copy of the vocab v4 one, refuses to build without recognition models).

## Results

| Check | Result |
|---|---|
| Unit tests, new flags off (= baseline) | 564 run, 0 failed, 1 skipped (`SignSegmenterParityTest`, same as baseline 560/0/1; +4 new) |
| Unit tests, `settingsV2` + `profileAccounts` on (private and no-keys) | 564 run, 0 failed, 1 skipped; `AccountRepositoryTest` 19/19 (login, register, remember / memory-only, refresh, logout, offline), `SettingsV2LayoutTest` 4/4 |
| APK assets vs approved baseline APKs | all 603 `assets/` entries byte-identical (8 recognition models, both signers, vocabulary v4) for flags-off, private and no-keys builds |
| Supabase backend (read-only `GET /auth/v1/settings`) | reachable; email sign-up on, auto-confirm on, anonymous sign-ins on (two-device) |
| Phone | not connected: APKs not installed; no live login / screen check yet |

APKs (stay on I: and the user's phone; the private one holds the Supabase anon key + Gemini / context-assist keys):
`I:/AppHear-SettingsAuth/apks/apphear-settings-auth-20261129-private.apk` (accounts on) and `-nokeys.apk` (guest only).
Install with `adb install -r` (keeps local preferences).

## Still to check on the phone

1. Profile tab as guest: card shows Guest + Login / Register, no empty fields; grouped settings, every row works
   (Signer, Sign mode, two-device rows, demo, engine).
2. Register or log in with the user's own account; close and reopen the app with Remember me: still signed in;
   Edit profile / photo / Save; Logout returns to Guest.
3. Two-device display name shows the account name when none was typed.
4. Recognition (words + fingerspelling) and both signers in Text-to-ASL, as in the baseline.
