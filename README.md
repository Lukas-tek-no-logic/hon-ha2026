# Haier hOn — Home Assistant integration (maintained for HA 2026.x)

[![GitHub release](https://img.shields.io/badge/release-v0.14.1-blue)](../../releases)
[![Home Assistant](https://img.shields.io/badge/HA%20Core-2026.8%2B-blue)](https://www.home-assistant.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Upstream](https://img.shields.io/badge/based%20on-Andre0512%2Fhon-orange)](https://github.com/Andre0512/hon)
[![HACS](https://img.shields.io/badge/HACS-custom-41BDF5.svg)](https://hacs.xyz/)

**Unofficial Home Assistant integration for Haier, Hoover and Candy appliances connected through the hOn mobile app** — a patched fork of [Andre0512/hon](https://github.com/Andre0512/hon) that works on **Home Assistant Core 2026.x** (Python 3.13/3.14), where the original integration (unmaintained since August 2024) fails to load.

> ⚠️ **This integration is not affiliated with or endorsed by Haier, Hoover or Candy.** It talks to the same cloud API as the hOn mobile app. Everything runs through Haier's cloud — there is no local API on the appliance.

---

## Why this fork exists

The original [Andre0512/hon](https://github.com/Andre0512/hon) is a fantastic piece of work, but it has not seen a release since **v0.14.0 (August 2024)**. On Home Assistant 2026.x it fails to even load:

```
Error occurred loading flow for integration hon:
cannot import name 'HomeAssistantType' from 'homeassistant.helpers.typing'
```

This fork keeps the original code base and applies a minimal set of patches to make it a first-class citizen on current Home Assistant.

## What is patched / changed

### 1. Compatibility with Home Assistant 2026.x
- `HomeAssistantType` (removed deprecated alias) → `HomeAssistant` in all platform files.
- Deprecated `hass.config_entries.async_forward_entry_setup()` (singular, removed) → `await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)`.

### 2. Thread-safe MQTT push updates
The AWS IoT MQTT client (used by pyhOn for push updates) delivers appliance status from its own thread. Calling `coordinator.async_set_updated_data()` directly from that thread triggers:

```
RuntimeError: Detected that custom integration 'hon' calls async_write_ha_state
from a thread other than the event loop
```

~100 errors/minute and entities randomly flipping to `unavailable`. The update callback now hops to the event loop via `hass.loop.call_soon_threadsafe(...)`.

### 3. `errors` sensor is always created
Upstream only creates the `errors` sensor if the appliance currently reports an error — meaning the entity appears only *after* an error occurred **and** Home Assistant was restarted. Now the sensor is always created (empty state = no error), so you can build automations and dashboards around it before anything breaks.

### 4. Translated program / option names
Haier ships full translations (e.g. `pl.json` with 300+ program names like *"Pranie i suszenie 59'"*), but Home Assistant never applied them to `select` options and sensor states of custom integrations. This fork:
- renders `select` options and `current_option` using the integration's translation files,
- translates the `programName` sensor state (including its `options` list, so enum validation passes),
- maps translated option names back to hardware keys on selection,
- falls back across all program translation maps (`programs_wm`, `programs_td`, …) so washer-dryer unions resolve.

**Note:** currently the translation lookup uses the Polish file (`translations/pl.json`). If there is interest, this could be made language-aware.

### 5. Misc
- `pyhOn` requirement bumped to the last upstream release (`0.17.5`), which includes the 2024 Salesforce login-redirect fix.
- Blocking-call on `pl.json` read is lazy (one benign warning at startup).

## Supported appliances

Same as upstream: washing machines, washer-dryers, tumble dryers, dishwashers, air conditioners, air purifiers, hoods, induction hobs, ovens, fridges, wine cellars — as long as they are paired with the **hOn** app (Haier / Hoover / Candy / partly Candy simply-Fi). See the [upstream model list](https://github.com/Andre0512/hon#supported-appliances).

Verified working: **Hoover HDP 4149AMBC/1-S washer-dryer** on HA Core 2026.8.3 (Python 3.14), 42+ entities: program selection (160+ programs), temperature, spin, dry level, steam, delay start, start/pause, phase, remaining time, errors and more.

## Installation

### HACS (custom repository)
1. HACS → ⋮ → **Add custom repository**
2. URL: `https://github.com/Twozee-Tech/hon-ha2026`, category: **Integration**
3. Install **Haier hOn (HA 2026 fork)**, restart Home Assistant

### Manual
```bash
cd config/custom_components
git clone https://github.com/Twozee-Tech/hon-ha2026.git
cp -r hon-ha2026/custom_components/hon .
rm -rf hon/__pycache__
```
Restart Home Assistant afterwards.

## Configuration

Settings → Devices & Services → **Add Integration** → **Haier hOn** → enter the **e-mail + password of your hOn account**.

> **Logging in with Google/Facebook?** The hOn API requires an e-mail/password account. Workaround that works: register a second account with a normal e-mail + password in the hOn app, then use the app's *"share device"* invitation to grant it access to your appliances. Use that account here — your Google-linked account stays untouched.

## Notes & known limitations

- **Cloud only.** The appliance has no local API; states refresh via MQTT push + 60 s polling. Remote actions need the cloud too.
- No log-in via Google/Facebook SSO (API limitation, see above).
- When the appliance is running a cycle, `select` entities show the *next start* configuration — changing them does **not** affect the running cycle (same behaviour as the hOn app; there is no cycle queue in the API).
- One program key (`iot_wash_100_custom_wash`) has no official translation and shows as a raw key.
- `errors` sensor shows raw error codes (e.g. `E03`) — meaning is model-specific; ask your favourite LLM 😉

## Attribution & license

All credit for the integration, the pyhOn protocol reverse-engineering and years of maintenance goes to **[@Andre0512](https://github.com/Andre0512)** ([Andre0512/hon](https://github.com/Andre0512/hon), [Andre0512/pyhOn](https://github.com/Andre0512/pyhOn)) and the community contributors.

This repository contains their work, **released under the original [MIT license](LICENSE)** (© 2023 Andre Basche), plus compatibility and quality-of-life patches (© 2026). If this fork helped you, consider starring [the original repository](https://github.com/Andre0512/hon) — the author deserves it.

## Disclaimer

This is an unofficial integration. Haier has previously (2024) issued a takedown notice against the upstream project; the dispute was resolved and the project stayed up (see the [upstream takedown timeline](https://github.com/Andre0512/hon/blob/main/takedown_timeline.md)). Use at your own risk — no warranty, no affiliation with Haier Europe.
