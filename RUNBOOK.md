# Runbook: setting up an OpenClaw Mac mini the Atlatron way

This is what John set up on Nicklas's Mac mini on 2026-12-01 (OpenClaw 2026.11.10, macOS 27). Neal can follow it to put Matthias's Mac mini in the same state.

**Rules for the agent running this:**

- Do the steps in order, and verify each one before moving on.
- Ask your human before anything that needs `sudo`, restarts something or changes macOS settings, unless they've already approved this runbook.
- Nothing here costs money or publishes anything.
- Never paste secret values into chat, files or this repo. Pipe them from your secret manager instead (see §0).

Placeholders used below:

| Placeholder | Meaning | John's value |
|---|---|---|
| `<agent-id>` | the OpenClaw agent that owns the automations | `coordinator` |
| `<workspace>` | that agent's workspace | `~/.openclaw/workspace/coordinator` |
| `<human>` | the human the agent reports to | Nicklas |

---

## 0. Before you start

- Run `openclaw status` and `openclaw doctor --lint`, and note any existing findings.
- **Two exec contexts.** Commands that touch the GUI session, macOS preferences, the 1Password app, `pmset` or `launchctl gui/...` must run on the **Mac app node** (`exec host=node`). OpenClaw CLI commands can run on the Gateway host (`exec host=gateway`).
- **Getting sudo without typing the password into chat.** John keeps the Mac admin password in 1Password and pipes it straight to sudo:
  `op read "op://<vault>/<item>/password" | sudo -S -p '' <command>; sudo -k`
  Adjust this to however your own credentials are stored.

## 1. Context: who is who

Copy the facts from [context/atlatron-people-and-agents.md](context/atlatron-people-and-agents.md) into your `USER.md`, `IDENTITY.md` and `MEMORY.md`. Read §2 first.

## 2. Context files and memory

**Important (memory provenance):** OpenClaw tracks who last wrote `MEMORY.md` and `USER.md`. A tracked write (`write`, `edit` or `apply_patch`) is recorded as **untrusted** in any of these cases:

- it happens in a turn that also read a **network** tool result (browser, web fetch, web search);
- it isn't an owner turn;
- the file was edited outside the tracked tools (shell, editor).

Once untrusted, a file **stays** untrusted and is **left out of your automatic context**. It's still on disk and searchable, but you stop seeing it at startup.

- Only edit `MEMORY.md` and `USER.md` in owner turns, before any browser or web result in that turn, and only with `write`, `edit` or `apply_patch`.
- Check with `openclaw doctor --lint` (finding `core/doctor/memory-provenance`).
- To recover, delete the file with a tracked tool (`apply_patch` → Delete File), then recreate it with `write` in a clean owner turn. Re-run `openclaw doctor --lint` to confirm. There is no documented "re-trust" command.

## 3. Timezone

The Mac's clock may already be on Copenhagen time while OpenClaw is not. Set both OpenClaw values explicitly:

```sh
openclaw config set agents.defaults.userTimezone Europe/Copenhagen
openclaw config set plugins.entries.memory-core.config.dreaming.timezone Europe/Copenhagen
```

## 4. Turn off automatic updates (everything is updated manually)

Updates are now manual only. The weekly health check lists what's available, and the agent asks the human before updating.

**macOS and App Store** (node, sudo):

```sh
sudo defaults write /Library/Preferences/com.apple.SoftwareUpdate AutomaticDownload -bool false
sudo defaults write /Library/Preferences/com.apple.SoftwareUpdate AutomaticallyInstallMacOSUpdates -bool false
sudo defaults write /Library/Preferences/com.apple.SoftwareUpdate CriticalUpdateInstall -bool false
sudo defaults write /Library/Preferences/com.apple.SoftwareUpdate AutomaticallyInstallAppUpdates -bool false
sudo defaults write /Library/Preferences/com.apple.commerce AutoUpdate -bool false
```

**OpenClaw Gateway.** This is off by default, but set it explicitly:

```sh
openclaw config set update.auto.enabled false
```

**OpenClaw Mac app and Tailscale (Sparkle)** (node). For the OpenClaw app, the documented route is **Dashboard → Settings → Updates → This Mac** → turn off automatic updates. John also set the Sparkle defaults:

```sh
for D in ai.openclaw.mac io.tailscale.ipn.macsys; do
  defaults write $D SUAutomaticallyUpdate -bool false
  defaults write $D SUEnableAutomaticChecks -bool false
done
```

**Google Chrome updater** (node):

```sh
defaults write com.google.Keystone.Agent checkInterval 0
for L in com.google.GoogleUpdater.wake com.google.keystone.agent com.google.keystone.xpcservice; do
  launchctl bootout gui/$(id -u)/$L 2>/dev/null; launchctl disable gui/$(id -u)/$L
done
```

**Homebrew:** add `export HOMEBREW_NO_AUTO_UPDATE=1` to `~/.zprofile`.

**1Password:** open 1Password → Settings → **Advanced**, and turn off automatic updates.

**NoMachine** (only if installed): in `/Applications/NoMachine.app/Contents/Frameworks/etc/server.cfg`, set `UpdateFrequency 0`. Keep a `.bak` copy of the file first. macOS protects app bundles, so this needs the **App Management** privacy permission for the process doing the edit, which in turn needs the human's password in System Settings. NoMachine picks the change up at its next restart.

**Verify:** the weekly health check (§8) re-reads these settings and warns if any drift back on.

## 5. Power settings

On an always-on Mac mini, the docs require no system sleep and no Power Nap, because maintenance sleep briefly takes the network down. Also turn on automatic restart after a power failure.

```sh
sudo pmset -a sleep 0 disksleep 0 standby 0 powernap 0 autorestart 1
pmset -g | grep -E "^ *(sleep|disksleep|standby|powernap|autorestart) "
```

**Auto-login** (System Settings → Users & Groups → *Automatically log in as*) is what brings the Gateway's LaunchAgent and the Mac app back after a restart. macOS only allows auto-login with **FileVault off**. Decide this with your human: either unattended restarts with FileVault off, or FileVault on and a manual unlock after every restart. The weekly restart in §7 assumes auto-login.

## 6. Backups: weekly, encrypted, Gateway-owned

OpenClaw has built-in backups (`openclaw backup`), written to a **storage location**. John's setup is a local encrypted location, backed up every Sunday at 21:00, keeping 8 weekly and 6 monthly archives.

1. **Create the folder** (OpenClaw never creates it for you):
   ```sh
   umask 077; mkdir -p ~/Backups/openclaw; chmod 700 ~/Backups ~/Backups/openclaw
   ```
2. **Create a random passphrase.** Store it in OpenClaw's secret store, and keep a recoverable copy in your password manager. **Without it, the backups cannot be restored.**
   ```sh
   P=$(node -e 'process.stdout.write(require("node:crypto").randomBytes(32).toString("base64url"))')
   printf '%s' "$P" | openclaw secrets store set OPENCLAW_BACKUP_PASSPHRASE --kind secret --value-file -
   # also save "$P" to 1Password (e.g. `op item create` from a temp JSON file), then:
   unset P
   ```
3. **Add, initialize and test the location:**
   ```sh
   openclaw config set storage.locations.local "{\"provider\":\"filesystem\",\"settings\":{\"path\":\"$HOME/Backups/openclaw\"},\"encryption\":{\"passphrase\":{\"source\":\"store\",\"provider\":\"default\",\"id\":\"OPENCLAW_BACKUP_PASSPHRASE\"}}}" --strict-json
   openclaw storage init local
   openclaw storage test local
   ```
4. **Run a first backup.** Verification runs automatically for `--to`:
   ```sh
   openclaw backup create --to local --keep-weekly 8 --keep-monthly 6
   ```
5. **Schedule it,** then pin it to Sunday 21:00. `backup enable` only takes an interval, so the fixed time is set by editing the job it creates:
   ```sh
   openclaw backup enable --to local --every 168h --keep-weekly 8 --keep-monthly 6
   openclaw cron list | grep -i backup          # copy the job id
   openclaw cron edit <job-id> --cron "0 21 * * 0" --tz Europe/Copenhagen --exact --name "Weekly backup (Sunday 21:00)"
   ```
6. **Check:** `openclaw backup list --from local` and `openclaw backup verify --from local latest`.

**Limit:** a backup on the same internal disk protects against bad updates and accidental deletion, but **not** against disk failure or theft. An offsite copy (external disk, R2, or a private Git remote) is a later step.

## 7. Weekly restart: Sunday 23:30

This is a root LaunchDaemon. It skips the restart if the Mac booted less than an hour ago, which guards against restart loops. Files: [scripts/atlatron-weekly-restart.sh](scripts/atlatron-weekly-restart.sh) and [launchd/com.atlatron.weekly-restart.plist](launchd/com.atlatron.weekly-restart.plist).

```sh
plutil -lint launchd/com.atlatron.weekly-restart.plist && sh -n scripts/atlatron-weekly-restart.sh
sudo mkdir -p /usr/local/sbin
sudo install -o root -g wheel -m 755 scripts/atlatron-weekly-restart.sh /usr/local/sbin/atlatron-weekly-restart.sh
sudo install -o root -g wheel -m 644 launchd/com.atlatron.weekly-restart.plist /Library/LaunchDaemons/com.atlatron.weekly-restart.plist
sudo launchctl bootout system/com.atlatron.weekly-restart 2>/dev/null; sudo launchctl bootstrap system /Library/LaunchDaemons/com.atlatron.weekly-restart.plist
sudo launchctl print system/com.atlatron.weekly-restart | grep -E "state|Weekday|Hour|Minute"
```

**Dry-check the uptime guard** without restarting. It should print the uptime in minutes:

```sh
boot=$(/usr/sbin/sysctl -n kern.boottime | /usr/bin/sed -E 's/^\{ sec = ([0-9]+),.*/\1/'); echo "uptime_min=$(( ($(date +%s)-boot)/60 ))"
```

The log is `/var/log/atlatron-weekly-restart.log`. The Monday weekly health check reports its last line.

## 8. Health checks: daily 08:00 and weekly Monday 08:30

[scripts/mac-healthcheck.py](scripts/mac-healthcheck.py) is read-only. It prints `OK` / `WARN` / `FAIL` / `INFO` lines and a `SUMMARY` line.

- **Daily checks:** uptime, disk, memory and swap, CPU load, Gateway health, automations (failed last runs), Tailscale, required apps running, newest backup age, and error lines in the Gateway log.
- **Weekly checks** add:
  - `openclaw doctor --lint`
  - `openclaw security audit`
  - auto-update drift (§4)
  - backup decrypt/verify
  - the weekly-restart log
  - available updates (macOS, Homebrew, OpenClaw), listed but never installed
  - state and backup sizes
  - FileVault, firewall and SIP status

It uses `openclaw doctor --lint`, never plain `doctor` or `--fix`, because those can change state.

```sh
mkdir -p <workspace>/scripts && cp scripts/mac-healthcheck.py <workspace>/scripts/
python3 -I <workspace>/scripts/mac-healthcheck.py daily
python3 -I <workspace>/scripts/mac-healthcheck.py weekly    # ~20 s
```

Optional settings (environment variables): `HC_BACKUP_LOCATION` (default `local`), `HC_BACKUP_MAX_DAYS` (default `8`), `HC_RESTART_LOG`, and `HC_APPS` (default `OpenClaw,Tailscale,1Password`).

**Schedule both** as automations in the agent's main session, so the reports reach the human:

```sh
S=<workspace>/scripts/mac-healthcheck.py
openclaw cron add --name "Daily health check (08:00)" --description "Mac mini + OpenClaw daily health check" \
  --agent <agent-id> --session main --cron "0 8 * * *" --tz Europe/Copenhagen --exact --timeout-seconds 900 \
  --declaration-key atlatron-healthcheck-daily \
  --message "Scheduled daily health check. Run exec (host=gateway): python3 -I $S daily. Then report to <human> in the language they last used. If SUMMARY is OK: one short line (all OK, disk free, newest backup age). If WARN or FAIL: list each WARN/FAIL line, the likely cause, and what you did or what they need to do. You may retry a failed check or fix obviously safe issues within existing approvals, but do not restart services, reboot, change settings or install anything without asking. If a check script error occurs, report it."

openclaw cron add --name "Weekly health check (Mon 08:30)" --description "Mac mini + OpenClaw weekly deep health check" \
  --agent <agent-id> --session main --cron "30 8 * * 1" --tz Europe/Copenhagen --exact --timeout-seconds 1800 \
  --declaration-key atlatron-healthcheck-weekly \
  --message "Scheduled weekly health check. Run exec (host=gateway): python3 -I $S weekly. Then send <human> a compact weekly report in the language they last used: overall status; confirm Sunday's backup ran and verifies, and that the Sunday 23:30 restart happened; disk, memory and backup trend; available updates (manual only, nothing auto-installs, so list them and ask before updating); doctor and security findings with a one-line recommendation each. Do not install updates, restart, or change settings without asking."

openclaw cron list
```

Until Telegram or WhatsApp is connected, the reports appear in the agent's main webchat session.

## 9. Memory and dreaming

- **Dreaming** (nightly memory consolidation) is on by default and runs at 03:00. Confirm a job with declaration key `memory-core:memory-dreaming-promotion` shows up in `openclaw cron list`.
- **Multi-agent Gateways only:** if you run several agents, set an ambient owner, otherwise dreaming is never scheduled:
  `openclaw config set agents.defaults.systemAgent.agentId <agent-id>`
- **Memory search embeddings.** The default provider is OpenAI. Without an OpenAI API key, search silently falls back to **keyword-only**. The options are:
  - add an OpenAI key (paid): `openclaw models auth paste-api-key --provider openai`;
  - use the local llama.cpp provider plugin;
  - accept keyword-only search.

  This is a human decision, and on John's machine it's still open.
- Keep `MEMORY.md` short and curated. Daily notes go in `memory/YYYY-MM-DD.md`.

## 10. Tailscale at login (standalone Tailscale app only)

The standalone Tailscale app's own "Launch at login" setting can fail ("Could not find the launch daemon"). Opening it before the network is up can also leave it stuck on "Not Connected". The fix is a LaunchAgent that waits for `controlplane.tailscale.com:443` (up to 180 s), waits 5 more seconds, then opens Tailscale.

```sh
sed "s#__HOME__#$HOME#g" launchd/com.atlatron.tailscale-start.plist > ~/Library/LaunchAgents/com.atlatron.tailscale-start.plist
plutil -lint ~/Library/LaunchAgents/com.atlatron.tailscale-start.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.atlatron.tailscale-start.plist
```

Leave Tailscale's own "Launch at login" unchecked. In the Tailscale admin console, disable key expiry for the Mac so its login doesn't lapse.

## 11. Microsoft 365

See [m365/admin-approval.md](m365/admin-approval.md). One admin approval can cover both John and Neal.

## 12. Best practices (from the OpenClaw docs)

These are done in the steps above:

- no sleep and no Power Nap
- auto-login, with the FileVault decision made and recorded
- the Gateway managed only through `openclaw gateway ...`
- no ad-hoc `ai.openclaw.*` launchd jobs
- state on a local, non-synced disk
- `update.auto.enabled false`
- encrypted weekly backups
- read-only scripted checks (`doctor --lint`)
- an explicit timezone

**Still open on John's machine.** These are recommended, but each needs a decision:

| Item | Why | How |
|---|---|---|
| Gateway token as a SecretRef | `openclaw secrets audit` flags `gateway.auth.token` as plaintext in `openclaw.json` | Move it to the secret store (`openclaw secrets configure` / `apply`). Test that the Mac app still connects. |
| Legacy Browser Relay auth off | flagged by `doctor --lint` | `openclaw config set browser.extensionRelay.allowLegacyAuth false`, once no extension uses the old relay |
| Session visibility `tree` | limits cross-session reach in multi-agent setups | `openclaw config set tools.sessions.visibility tree`. Then re-test delegation. |
| Channel security before Telegram/WhatsApp | DMs are pairing-gated and groups require a mention | `dmPolicy: "pairing"`, `requireMention: true`, `session.dmScope: "per-channel-peer"`. Then run `openclaw security audit --deep`. |
| Offsite backup | protects against disk loss | add a second storage location (external disk, R2 or a private Git remote) |
| Memory embeddings | search is keyword-only without a provider | see §9 |

## 13. Final verification

```sh
openclaw doctor --lint
openclaw cron list            # daily + weekly health check, weekly backup, dreaming
python3 -I <workspace>/scripts/mac-healthcheck.py weekly
pmset -g | grep -E "^ *(sleep|powernap|autorestart) "
sudo launchctl print system/com.atlatron.weekly-restart | grep state
```
