# KyuubiMask for Linux (prototype)

[日本語版 README](README.ja.md)

Mask desktop notification content on Linux: you can tell something
arrived, but the sender, subject, and body do not show on screen.
The Linux sibling of [KyuubiMask for Android](https://github.com/soraiyu/KyuubiMask)
— same idea, adapted to how Linux notification daemons work.
Useful when screen-sharing, presenting, or just working where other
people can see your screen.

Fully offline. No network access, no accounts, no telemetry. MIT.

## How it works

The freedesktop notification spec has no interception hook, so this
tool does not replace your notification daemon. It toggles a
**mask mode** in the daemon you already run:

- **mako** (Wayland/wlroots): a `[mode=kyuubimask]` section in the
  mako config, switched with `makoctl mode`.
- **dunst** (X11/Wayland): `kyuubimask setup-dunst` appends a
  masking rule to the end of your `dunstrc` (backup kept);
  `kyuubimask on/off` switches it with
  `dunstctl rule kyuubimask enable/disable`. Rules start enabled
  when dunst starts, so notifications are masked until you turn
  mask off — fail-safe if you forget before sharing.

In mask mode every notification shows only `新しい通知`
("new notification") — no app name, no summary, no body, no icon.
The original notification still exists in the daemon's history,
so you can read it after the meeting.

## Usage

```sh
# once, depending on your daemon:
./bin/kyuubimask setup-mako    # or: ./bin/kyuubimask setup-dunst

./bin/kyuubimask on       # mask mode on
./bin/kyuubimask off      # mask mode off
./bin/kyuubimask toggle
./bin/kyuubimask status
```

Bind `toggle` to a key in your compositor/WM, or auto-toggle while
screen-sharing on wlroots via xdg-desktop-portal-wlr
(see `config/portal-wlr-screencast.conf`).

### Settings

Copy `config/config.ini.example` to `~/.config/kyuubimask/config.ini`:

- `mask_text` — text shown instead of the content (default `新しい通知`)
- `show_app_name` — also show which app sent it
- `mask_critical` — mask critical-urgency notifications too
  (set `false` to let critical ones show; dunst only for now)

Note: after changing settings, re-run `setup-dunst` (it refreshes
the managed block; restart dunst if yours is older than 1.10).
mako users remove the managed section and re-run `setup-mako`,
or edit the `[mode=kyuubimask]` section directly.

## Verified / not yet verified

Verified in a headless VM (Xvfb virtual screen + real dunst,
screenshots in `docs/`):

- With mask off, a notification shows its summary and body.
- After `kyuubimask on`, the same notification shows only `新しい通知`.
- After `kyuubimask off`, content shows again. Verified with
  dunst 1.9.2 (Ubuntu noble), which has no `dunstctl reload`;
  the rule-toggle approach works there.
- With `mask_critical = false`, critical notifications show their
  content while normal ones stay masked (checked visually).
- Unit tests for config generation: `python3 -m unittest discover -s tests`

Not yet verified:

- mako mode switching on a real Wayland session (config follows the
  mako man page; no compositor available in the test VM).
- Auto-toggle on screen-share start (portal-wlr recipe untested).
- GNOME / KDE: no mask mode exists there — GNOME needs a Shell
  extension, KDE already auto-enables Do Not Disturb while sharing.
  Out of scope for this prototype.
- Notification history (`dunstctl history`) still contains the
  original text by design — that is how you read it later. Anyone
  with access to your unlocked session could read it too.

## Tests

```sh
python3 -m unittest discover -s tests -v   # unit tests
./tests/integration-xvfb.sh                # real dunst + screenshots
```

The integration test needs Xvfb, dbus, dunst, libnotify-bin and
ffmpeg (`sudo apt install xvfb dbus dunst libnotify-bin ffmpeg`).

## License

MIT
