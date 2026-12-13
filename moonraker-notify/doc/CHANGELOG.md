# Changelog

## 0.1.1 (2026-12-13)

- The Apprise URL no longer comes filled in. The old example address was a public ntfy topic, so
  anyone could read the notifications sent there. You now type your own address when you install.
- The Apprise URL is hidden on screen, since it often holds a bot token or a webhook key.
- If you installed 0.1.0 and never changed the example address, the app and the printer remember
  it: an update or a new install fills it in again. Type your own Apprise URL in the settings.

## 0.1.0

- First release. Push notifications for print complete/error/cancelled via Moonraker's `[notifier]`
  and Apprise. Apprise is baked into the package and linked into Moonraker's interpreter at install.
