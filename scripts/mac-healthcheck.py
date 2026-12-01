#!/usr/bin/env python3
"""OpenClaw Mac mini health check.

Usage:
    python3 -I mac-healthcheck.py daily
    python3 -I mac-healthcheck.py weekly

Read-only. Prints one line per check, prefixed OK / WARN / FAIL / INFO, then a
SUMMARY line. Always exits 0 so the calling automation can report the result.

Settings (environment, all optional):
    HC_BACKUP_LOCATION   OpenClaw storage location name for backups (default: local)
    HC_BACKUP_MAX_DAYS   warn when the newest backup is older (default: 8)
    HC_RESTART_LOG       weekly-restart log file (default: /var/log/atlatron-weekly-restart.log)
    HC_APPS              comma-separated apps that must be running
                         (default: OpenClaw,Tailscale,1Password)
"""

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys

MODE = (sys.argv[1] if len(sys.argv) > 1 else "daily").lower()
HOME = os.path.expanduser("~")
BACKUP_LOCATION = os.environ.get("HC_BACKUP_LOCATION", "local")
BACKUP_MAX_DAYS = float(os.environ.get("HC_BACKUP_MAX_DAYS", "8"))
RESTART_LOG = os.environ.get("HC_RESTART_LOG", "/var/log/atlatron-weekly-restart.log")
APPS = [a.strip() for a in os.environ.get("HC_APPS", "OpenClaw,Tailscale,1Password").split(",") if a.strip()]
ENV = dict(os.environ)
ENV["PATH"] = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:" + ENV.get("PATH", "")
ENV["HOMEBREW_NO_AUTO_UPDATE"] = "1"

results = []  # (level, name, detail)


def add(level, name, detail):
    results.append((level, name, detail))


def run(cmd, timeout=120):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=ENV)
        return p.returncode, p.stdout, p.stderr
    except FileNotFoundError:
        return 127, "", "not found"
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"


def run_json(cmd, timeout=120):
    code, out, err = run(cmd, timeout)
    start = out.find("{")
    if start < 0:
        return None, code, err.strip()[:200]
    try:
        return json.loads(out[start:]), code, ""
    except json.JSONDecodeError as e:
        return None, code, f"bad json: {e}"


def gb(n):
    return f"{n / 1024**3:.0f} GB"


# ---------------------------------------------------------------- daily checks

def check_uptime():
    code, out, _ = run(["sysctl", "-n", "kern.boottime"])
    m = re.search(r"sec = (\d+)", out)
    if not m:
        add("WARN", "uptime", "could not read boot time")
        return
    boot = dt.datetime.fromtimestamp(int(m.group(1)))
    days = (dt.datetime.now() - boot).total_seconds() / 86400
    level = "WARN" if days > 8 else "OK"
    add(level, "uptime", f"up {days:.1f} days (booted {boot:%a %d %b %H:%M})")


def check_disk():
    u = shutil.disk_usage("/")
    pct = u.free / u.total * 100
    level = "FAIL" if pct < 5 else "WARN" if (pct < 15 or u.free < 30 * 1024**3) else "OK"
    add(level, "disk", f"{gb(u.free)} free of {gb(u.total)} ({pct:.0f}% free)")


def check_memory():
    code, out, _ = run(["memory_pressure"], timeout=30)
    m = re.search(r"free percentage:\s*(\d+)%", out)
    _, swap, _ = run(["sysctl", "-n", "vm.swapusage"])
    sm = re.search(r"used = ([\d.]+)M", swap)
    swap_used = float(sm.group(1)) if sm else 0.0
    if not m:
        add("WARN", "memory", "could not read memory pressure")
        return
    free = int(m.group(1))
    level = "FAIL" if free < 10 else "WARN" if (free < 20 or swap_used > 4096) else "OK"
    add(level, "memory", f"{free}% free, swap used {swap_used:.0f} MB")


def check_load():
    l1, l5, l15 = os.getloadavg()
    cores = os.cpu_count() or 1
    level = "WARN" if l15 > cores * 1.5 else "OK"
    add(level, "cpu load", f"{l1:.1f} / {l5:.1f} / {l15:.1f} (1/5/15 min, {cores} cores)")


def check_gateway():
    data, code, err = run_json(["openclaw", "health", "--json"], timeout=90)
    if not data:
        add("FAIL", "gateway", f"openclaw health failed ({err or code})")
        return
    plugin_errors = (data.get("plugins") or {}).get("errors") or []
    if not data.get("ok"):
        add("FAIL", "gateway", "health reports not ok")
    elif plugin_errors:
        add("WARN", "gateway", f"ok, but plugin errors: {plugin_errors[:3]}")
    else:
        add("OK", "gateway", "healthy")


def check_cron():
    data, code, err = run_json(["openclaw", "cron", "list", "--json"], timeout=90)
    if not data or not data.get("ok", True):
        add("WARN", "automations", f"could not list ({err or code})")
        return
    bad = []
    jobs = data.get("jobs") or []
    for j in jobs:
        if not j.get("enabled", True):
            continue
        st = (j.get("state") or {})
        status = st.get("lastRunStatus") or st.get("lastStatus")
        if status and status not in ("ok", "skipped", "suppressed", "running"):
            bad.append(f"{j.get('name')}: {status}")
    if bad:
        add("WARN", "automations", "; ".join(bad[:5]))
    else:
        add("OK", "automations", f"{len(jobs)} jobs, no failed last runs")


def check_tailscale():
    data, code, err = run_json(["tailscale", "status", "--json"], timeout=30)
    if not data:
        add("WARN", "tailscale", f"CLI unavailable ({err or code})")
        return
    state = data.get("BackendState")
    online = (data.get("Self") or {}).get("Online")
    if state == "Running" and online:
        ip = (data.get("TailscaleIPs") or ["?"])[0]
        add("OK", "tailscale", f"connected ({ip})")
    else:
        add("WARN", "tailscale", f"state={state} online={online}")


def check_apps():
    missing = []
    for name in APPS:
        code, _, _ = run(["pgrep", "-x", name], timeout=10)
        if code != 0:
            missing.append(name)
    if missing:
        add("WARN", "apps", "not running: " + ", ".join(missing))
    else:
        add("OK", "apps", ", ".join(APPS) + " running")


def check_backup_age():
    data, code, err = run_json(["openclaw", "backup", "list", "--from", BACKUP_LOCATION, "--json"], timeout=120)
    if not data:
        add("WARN", "backup", f"could not list location '{BACKUP_LOCATION}' ({err or code})")
        return
    backups = data.get("backups") or []
    if not backups:
        add("WARN", "backup", "no backups found")
        return
    newest = max(backups, key=lambda b: b.get("createdAt", ""))
    when = dt.datetime.fromisoformat(newest["createdAt"].replace("Z", "+00:00"))
    age = (dt.datetime.now(dt.timezone.utc) - when).total_seconds() / 86400
    level = "WARN" if age > BACKUP_MAX_DAYS else "OK"
    add(level, "backup", f"newest {age:.1f} days old ({newest.get('storedBytes', 0) / 1024**2:.0f} MB), {len(backups)} kept")


def check_log_errors():
    path = os.path.join(HOME, ".openclaw", "logs", f"openclaw-{dt.date.today():%Y-%m-%d}.log")
    if not os.path.exists(path):
        add("INFO", "gateway log", "no log file for today yet")
        return
    errors = 0
    with open(path, errors="replace") as fh:
        for line in fh:
            if '"logLevelName":"ERROR"' in line or '"logLevelName":"FATAL"' in line:
                errors += 1
    level = "WARN" if errors > 100 else "OK"
    add(level, "gateway log", f"{errors} error lines today")


# --------------------------------------------------------------- weekly checks

def check_doctor():
    data, code, err = run_json(["openclaw", "doctor", "--lint"], timeout=300)
    if not data:
        add("WARN", "doctor", f"could not run ({err or code})")
        return
    findings = data.get("findings") or []
    if not findings:
        add("OK", "doctor", "no findings")
        return
    worst = "FAIL" if any(f.get("severity") in ("error", "critical") for f in findings) else "WARN"
    add(worst, "doctor", "; ".join(f"{f.get('checkId')}" for f in findings[:6]))


def check_security():
    data, code, err = run_json(["openclaw", "security", "audit", "--deep", "--json"], timeout=300)
    if not data:
        add("WARN", "security audit", f"could not run ({err or code})")
        return
    s = data.get("summary") or {}
    level = "FAIL" if s.get("critical") else "INFO"
    add(level, "security audit", f"critical={s.get('critical')} warn={s.get('warn')} info={s.get('info')}")


def check_updates():
    parts = []
    code, out, _ = run(["softwareupdate", "-l"], timeout=300)
    labels = re.findall(r"\* Label: (.+)", out)
    parts.append(f"macOS: {len(labels)} available" + (f" ({', '.join(labels[:3])})" if labels else ""))
    code, out, _ = run(["brew", "outdated", "--quiet"], timeout=120)
    outdated = [l for l in out.split() if l]
    parts.append(f"Homebrew: {len(outdated)} outdated")
    code, cur, _ = run(["openclaw", "--version"], timeout=60)
    code2, latest, _ = run(["npm", "view", "openclaw", "version"], timeout=60)
    cur_v = re.search(r"\d{4}\.\d+\.\d+", cur or "")
    parts.append(f"OpenClaw: {cur_v.group(0) if cur_v else '?'} installed, {latest.strip() or '?'} latest")
    add("INFO", "updates available (manual only)", "; ".join(parts))


def check_autoupdate_drift():
    drift = []

    def read(domain, key):
        code, out, _ = run(["defaults", "read", domain, key], timeout=10)
        return out.strip() if code == 0 else None

    expect_off = [
        ("/Library/Preferences/com.apple.SoftwareUpdate", "AutomaticDownload"),
        ("/Library/Preferences/com.apple.SoftwareUpdate", "AutomaticallyInstallMacOSUpdates"),
        ("/Library/Preferences/com.apple.SoftwareUpdate", "CriticalUpdateInstall"),
        ("/Library/Preferences/com.apple.commerce", "AutoUpdate"),
        ("ai.openclaw.mac", "SUAutomaticallyUpdate"),
        ("io.tailscale.ipn.macsys", "SUAutomaticallyUpdate"),
    ]
    for domain, key in expect_off:
        v = read(domain, key)
        if v not in ("0", None):
            drift.append(f"{domain.split('/')[-1]} {key}={v}")
    code, out, _ = run(["openclaw", "config", "get", "update.auto.enabled"], timeout=60)
    if "true" in out:
        drift.append("openclaw update.auto.enabled=true")
    if drift:
        add("WARN", "auto-update settings", "re-enabled: " + "; ".join(drift))
    else:
        add("OK", "auto-update settings", "still disabled")


def check_backup_verify():
    code, out, err = run(["openclaw", "backup", "verify", "--from", BACKUP_LOCATION, "latest", "--json"], timeout=900)
    if code == 0:
        add("OK", "backup verify", "latest archive decrypts and verifies")
    else:
        add("FAIL", "backup verify", (err or out).strip()[-200:] or f"exit {code}")


def check_restart_log():
    try:
        with open(RESTART_LOG) as fh:
            lines = [l.strip() for l in fh if l.strip()]
        add("INFO", "weekly restart", lines[-1] if lines else "log empty (no scheduled restart yet)")
    except OSError:
        add("INFO", "weekly restart", "no restart log yet")


def check_sizes():
    out = []
    for p in (os.path.join(HOME, ".openclaw"), os.path.join(HOME, "Backups")):
        code, o, _ = run(["du", "-sh", p], timeout=300)
        if code == 0 and o:
            out.append(o.split()[0] + " " + p.replace(HOME, "~"))
    add("INFO", "sizes", ", ".join(out) or "n/a")


def check_macos_security():
    parts = []
    _, o, _ = run(["fdesetup", "status"], timeout=10)
    parts.append(o.strip() or "FileVault ?")
    _, o, _ = run(["/usr/libexec/ApplicationFirewall/socketfilterfw", "--getglobalstate"], timeout=10)
    parts.append(o.strip() or "firewall ?")
    _, o, _ = run(["csrutil", "status"], timeout=10)
    parts.append(o.strip().replace("System Integrity Protection status: ", "SIP ") or "SIP ?")
    add("INFO", "macOS security", "; ".join(parts))


DAILY = [check_uptime, check_disk, check_memory, check_load, check_gateway, check_cron,
         check_tailscale, check_apps, check_backup_age, check_log_errors]
WEEKLY = DAILY + [check_doctor, check_security, check_autoupdate_drift, check_backup_verify,
                  check_restart_log, check_updates, check_sizes, check_macos_security]


def main():
    checks = WEEKLY if MODE == "weekly" else DAILY
    for fn in checks:
        try:
            fn()
        except Exception as e:  # keep going; report the broken check
            add("WARN", fn.__name__.replace("check_", ""), f"check crashed: {e}")
    print(f"OpenClaw Mac health check ({MODE}) {dt.datetime.now().astimezone():%Y-%m-%d %H:%M %Z}")
    for level, name, detail in results:
        print(f"{level:4} {name}: {detail}")
    worst = "FAIL" if any(r[0] == "FAIL" for r in results) else "WARN" if any(r[0] == "WARN" for r in results) else "OK"
    n_warn = sum(1 for r in results if r[0] == "WARN")
    n_fail = sum(1 for r in results if r[0] == "FAIL")
    print(f"SUMMARY: {worst} ({n_fail} fail, {n_warn} warn, {len(results)} checks)")


if __name__ == "__main__":
    main()
