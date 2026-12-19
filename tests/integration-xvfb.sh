#!/usr/bin/env bash
# End-to-end check against a real dunst on a virtual X screen.
#
# Requirements: Xvfb, dbus-run-session, dunst, notify-send, ffmpeg
# (x11grab). On Debian/Ubuntu:
#   sudo apt install xvfb dbus dunst libnotify-bin ffmpeg
#
# It sends the same "secret" notification three times -- mask off,
# mask on, mask off again -- and saves a screenshot of each state to
# docs/. A human (or a vision model) then confirms that only
# "新しい通知" is visible in the masked shot.
set -euo pipefail

cd "$(dirname "$0")/.."
REPO="$PWD"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

export KYUUBIMASK_CONFIG_HOME="$WORK/config"
export KYUUBIMASK_STATE_HOME="$WORK/state"
export KYUUBIMASK_BACKEND=dunst

mkdir -p "$KYUUBIMASK_CONFIG_HOME/dunst" docs
cat > "$KYUUBIMASK_CONFIG_HOME/dunst/dunstrc" <<'EOF'
[global]
    font = Noto Sans CJK JP 14
    width = 420
    offset = 30x30
    origin = top-right
    frame_width = 2
    padding = 16
    horizontal_padding = 16
    format = "<b>%s</b>\n%b"

[urgency_normal]
    background = "#2b2b2b"
    foreground = "#f0f0f0"
    timeout = 30
EOF

# Everything below needs a D-Bus session and an X display.
export WORK REPO
dbus-run-session -- bash -euo pipefail -c '
    Xvfb :99 -screen 0 1280x800x24 &
    XVFB_PID=$!
    export DISPLAY=:99
    sleep 1

    "$REPO/bin/kyuubimask" setup-dunst
    dunst -config "$KYUUBIMASK_CONFIG_HOME/dunst/dunstrc" &
    DUNST_PID=$!
    sleep 1
    cleanup() { kill "$DUNST_PID" "$XVFB_PID" 2>/dev/null || true; }
    trap cleanup EXIT

    shot() {
        ffmpeg -hide_banner -loglevel error -y \
            -f x11grab -video_size 1280x800 -i "$DISPLAY" \
            -frames:v 1 -vf "crop=620:220:660:0" "$REPO/docs/$1"
        echo "screenshot: docs/$1"
    }
    notify_secret() {
        notify-send -a "SecretChat" -t 30000 \
            "秘密の件名：会議メモ" "これは見えてはいけない本文です。パスワードは hunter2。"
        sleep 1
    }

    echo "== 1. mask off (baseline: content visible) =="
    # Rules start enabled, so turn mask off first.
    "$REPO/bin/kyuubimask" off
    "$REPO/bin/kyuubimask" status
    notify_secret
    shot before-mask.png
    dunstctl close-all; sleep 0.5

    echo "== 2. mask on =="
    "$REPO/bin/kyuubimask" on
    "$REPO/bin/kyuubimask" status
    notify_secret
    shot masked.png
    dunstctl close-all; sleep 0.5

    echo "== 3. mask off again (content visible again) =="
    "$REPO/bin/kyuubimask" off
    "$REPO/bin/kyuubimask" status
    notify_secret
    shot after-mask-off.png
    dunstctl close-all

    echo "integration run finished"
'
