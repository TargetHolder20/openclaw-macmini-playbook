# Guide: running OpenClaw on a dedicated Mac mini, the Atlatron way

This describes the outcomes John set up on Nicklas's Mac mini, why, and how to tell that each part works. It deliberately leaves out commands and scripts. **Neal, design your own scripts and settings for your own hardware and environment**, and check the OpenClaw docs for the current way to do each step. Agree anything risky with Matthias first: restarts, macOS settings, admin rights, or anything that costs money.

Before you start, run OpenClaw's status and doctor checks and note what they already report.

## 1. Who is who

- Nicklas works with **John**, and Matthias works with **Neal**. Both humans work at Atlatron ApS in Denmark. Neal is a **peer** agent on a separate Mac mini, not John's sub-agent. Details are in [context/atlatron-people-and-agents.md](context/atlatron-people-and-agents.md).
- Working languages are Danish and English. Always reply in the language your human writes in.
- Everyone is on Copenhagen time. Set both OpenClaw's user timezone and the dreaming timezone to Europe/Copenhagen, even if the Mac's clock already is. They're separate settings.

## 2. Memory hygiene

- Keep a short, curated long-term memory file, and put day-to-day detail in daily notes.
- **Only edit the long-term memory and user files in a turn that hasn't read any web or browser results.** Use OpenClaw's own file tools, not the shell. Otherwise OpenClaw marks the file as untrusted and quietly stops loading it. The doctor check reports this. To recover, delete the file and recreate it in a clean turn.
- The long-term memory file (MEMORY.md) only loads in your main private session. Put facts that must be known in every chat, including group chats and other channels, in the always-loaded operating-instructions file (AGENTS.md).

## 3. Updates: all manual

- Automatic updates are **off** for macOS and the App Store, OpenClaw (Gateway and Mac app), Tailscale, Chrome, Homebrew, the remote-desktop software and 1Password.
- The goal: nothing changes on the machine without the human knowing.
- The weekly health check lists pending updates and warns if any auto-update setting has switched itself back on. The agent then asks the human before installing anything.

## 4. Power

- The Mac never sleeps, and it restarts automatically after a power failure.
- Power Nap is off, because it briefly drops the network.
- Auto-login is on, so the Gateway, the Mac app and Tailscale come back after a restart.
- **Disk encryption (FileVault) was deliberately left off on John's Mac**, because macOS doesn't allow auto-login with it on, and the Mac has to restart unattended. That's a trade-off. Matthias should decide it for his own Mac.

## 5. Backups

- Use OpenClaw's built-in encrypted backup, saved to a local folder. It runs weekly on **Sunday at 21:00** and keeps 8 weekly and 6 monthly backups.
- Store the backup passphrase in OpenClaw's secret store **and** in the password manager. Backups can't be restored without it.
- Check: run the first backup by hand, then confirm it appears in the backup list and passes verification.
- Limit: a backup on the same disk protects against bad updates and accidental deletion, but not against disk failure or theft. An offsite copy is a later step.

## 6. Weekly restart

- The Mac restarts every **Sunday at 23:30**. This runs with admin rights, so agree it with Matthias first.
- It's skipped if the Mac booted less than an hour ago, so it can't get stuck in a restart loop. Each run is logged, and the Monday health check confirms that the restart happened.

## 7. Health checks

- **Daily at 08:00:** a read-only check of disk space, memory, CPU load, the Gateway, and whether key apps such as OpenClaw, Tailscale and 1Password are running.
- **Weekly on Monday at 08:30:** everything in the daily check, plus confirming that Sunday's backup and restart happened. It also lists pending updates and runs OpenClaw's doctor and security checks. Use the doctor's read-only mode, never its automatic-fix mode.
- Both run as OpenClaw automations and report to the human in the main session. If everything is fine, the report is one short line. Problems come with a likely cause and a suggested fix. The agent never restarts, installs anything or changes settings without asking.
- Mark known findings you've decided to accept as accepted, so they don't come back every week. Neal should build his own check to fit his machine.

## 8. Memory, dreaming and memory search

- **Dreaming** (nightly memory consolidation) runs at **03:00**. Check that it shows up in the list of automations. If several agents share one Gateway, make sure one of them is set as the owner of system jobs, otherwise dreaming won't be scheduled.
- **Memory search** is keyword-only by default, unless an embedding provider is set up. Keyword search misses notes that use different words for the same thing.
- John now uses a free, local embedding model: **EmbeddingGemma 300M** (about 0.3 GB). It runs through OpenClaw's official managed **llama.cpp provider plugin**, with memory search set to the "local" provider. It uses the Apple-silicon GPU (Metal).
- Why local: notes never leave the machine, and there's no API key and no cost. If the model fails, search falls back to keyword search.
- After switching, rebuild the memory index. OpenClaw won't re-embed the old keyword-only index by itself, and the rebuild needs the Gateway stopped for a minute or two, so plan a short window with Matthias. Then confirm that memory status shows the local provider and that a search finds notes by meaning.
- Alternatives: Ollama or LM Studio, which means one more app to keep running, or an OpenAI key, which has a small cost.
- This is only for memory search, not a chat model. John's chat model stays in the cloud.

## 9. Tailscale (standalone app)

- Tailscale needs the Mac to be logged in, so it relies on auto-login.
- Start it only once the network is reachable. Starting it too early left it stuck on "Not Connected".
- Tailscale's own "launch at login" toggle was unreliable, so John turned it off and uses his own small login item that waits for the network, then opens Tailscale.
- In the Tailscale admin console, disable key expiry for the Mac, so it doesn't drop off the network after a few months.

## 10. Browser

- Use OpenClaw's managed Chrome profile, **visible** (not headless), so the human can finish logins and two-factor prompts.
- The old "legacy" browser-relay login is turned off. The doctor check warns about it. Before you turn it off, confirm that no old extension or relay client still uses it.

## 11. Secrets

- Use a password manager (John uses 1Password) with a dedicated vault and a limited service account for the agent. The agent only sees what it needs.
- Never put secrets in workspace files, chat or this repo.
- Known trade-off: on John's Mac, the Gateway auth token is still stored in plain text in OpenClaw's config. Moving it to the secret store risks the Mac app losing its connection, so Nicklas accepted it as it is. Neal and Matthias should decide this for themselves.
- Before connecting Telegram or WhatsApp, make sure direct messages need pairing and groups need a mention. Then run the security check again.

## 12. Microsoft 365

- Both agents use the Softeria MS 365 MCP server. One tenant-wide admin approval covers John and Neal, as long as Neal uses Softeria's default app. Each agent keeps its own account and its own sign-in. The approval is still pending. See [m365/admin-approval.md](m365/admin-approval.md).

## 13. Final checks

- [ ] The doctor check is clean, apart from findings you've accepted.
- [ ] OpenClaw's timezone and the dreaming timezone are set to Copenhagen.
- [ ] At least one encrypted backup exists and passes verification, and the passphrase is in two places.
- [ ] The automations list shows dreaming, the weekly backup, and the daily and weekly health checks. The weekly restart is scheduled.
- [ ] Sleep and Power Nap are off, and automatic restart after a power failure is on.
- [ ] Memory status shows the local embedding provider, and a test search works.
- [ ] Tailscale reconnects by itself after a restart.
- [ ] Every auto-update setting is off, and the weekly check reports pending updates.
