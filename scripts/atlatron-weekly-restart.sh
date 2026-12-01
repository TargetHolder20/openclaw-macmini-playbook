#!/bin/sh
# Atlatron: weekly maintenance restart (Sunday 23:30 Europe/Copenhagen, via launchd).
# Skips if the Mac booted less than an hour ago (guards against restart loops).
boot=$(/usr/sbin/sysctl -n kern.boottime | /usr/bin/sed -E 's/^\{ sec = ([0-9]+),.*/\1/')
now=$(/bin/date +%s)
if [ $((now - boot)) -lt 3600 ]; then
  echo "$(/bin/date) skip: uptime under 1h"
  exit 0
fi
echo "$(/bin/date) weekly maintenance restart"
/usr/bin/logger -t atlatron-weekly-restart "Weekly maintenance restart"
/sbin/shutdown -r now "Atlatron weekly maintenance restart"
