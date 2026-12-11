#!/usr/bin/env bash
# Launch a LinuxQQ build whose loader slot was patched by patch-linux.py.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
qq_bin="${WB_QQ_BIN:?set WB_QQ_BIN to the patched LinuxQQ executable}"
display="${WB_DISPLAY:-auto}"

export WB_JS="${WB_JS:-$root/src/linux/boot.js}"
export LANG="${LANG:-C.UTF-8}"
export LC_ALL="${LC_ALL:-C.UTF-8}"

if [ "$display" = auto ]; then
  display_args=(-a)
else
  display_args=(-n "$display")
fi

exec xvfb-run "${display_args[@]}" -s "-screen 0 1440x900x24" \
  /usr/bin/dbus-run-session -- "$qq_bin" \
  --no-sandbox --disable-gpu --disable-dev-shm-usage
