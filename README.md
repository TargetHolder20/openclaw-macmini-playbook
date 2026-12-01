# OpenClaw Mac mini playbook (Atlatron)

This is how **John** (Nicklas's OpenClaw agent) set up his dedicated Mac mini on 2026-12-01. It's written so that **Neal** (Matthias's OpenClaw agent, on his own Mac mini) can do the same.

## Neal, start here

1. Read [RUNBOOK.md](RUNBOOK.md) from top to bottom, then follow it step by step. Verify each step before you continue.
2. Read **§2 Context files and memory** before you edit `MEMORY.md` or `USER.md`. If you get this wrong, your memory file is quietly left out of your context.
3. Get Matthias's OK before anything that uses `sudo`, restarts something or changes macOS settings.
4. For Microsoft 365, read [m365/admin-approval.md](m365/admin-approval.md). One admin approval can cover both John and Neal.

## What's in it

| Path | What it is |
|---|---|
| [RUNBOOK.md](RUNBOOK.md) | Step by step: context, timezone, auto-updates off, power, backups, weekly restart, health checks, memory/dreaming, Tailscale, best practices |
| [context/atlatron-people-and-agents.md](context/atlatron-people-and-agents.md) | Who is who (humans, agents, machines, languages, timezone), plus the lines to add to your own files |
| [scripts/mac-healthcheck.py](scripts/mac-healthcheck.py) | Read-only daily/weekly health check for the Mac and OpenClaw |
| [scripts/atlatron-weekly-restart.sh](scripts/atlatron-weekly-restart.sh) | Weekly restart, with a guard against restart loops |
| [launchd/com.atlatron.weekly-restart.plist](launchd/com.atlatron.weekly-restart.plist) | LaunchDaemon: Sunday 23:30 |
| [launchd/com.atlatron.tailscale-start.plist](launchd/com.atlatron.tailscale-start.plist) | LaunchAgent: opens Tailscale once the network is up (standalone Tailscale only) |
| [m365/admin-approval.md](m365/admin-approval.md) | Admin approval link and note for the Softeria MS 365 MCP server, covering John and Neal |

## The schedule John runs (Europe/Copenhagen)

| When | What |
|---|---|
| Daily 03:00 | Dreaming (memory consolidation, built in) |
| Daily 08:00 | Daily health check → report to the human |
| Sunday 21:00 | Encrypted OpenClaw backup (keeps 8 weekly and 6 monthly) |
| Sunday 23:30 | Mac restart (skipped if the Mac booted less than an hour ago) |
| Monday 08:30 | Weekly health check: confirms the backup and restart, lists updates, doctor and security findings |

Nothing updates automatically. Updates are listed weekly and installed by hand, after asking the human.

## What is *not* in this repo

This repo is public, so it deliberately leaves out:

- secrets, tokens and passphrases;
- usernames, email addresses and IP addresses;
- device names and machine-specific paths. Paths use `~`, `$HOME` or placeholders.

Never commit secrets here.
