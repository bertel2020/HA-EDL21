# Changelog (English)

> Deutsche Version: [CHANGELOG.md](CHANGELOG.md)

## 1.4.0 - 2026-12-03

### Changed

- **Requirement:** Home Assistant 2026.12 or newer.
- **Dependencies:** `pysml>=0.1.9` to match Home Assistant, plus `bitstring>=5.0`.
- **Installation:** HACS installs the integration from the `edl21.zip` of the release.

### Fixed

- **No values since Home Assistant 2026.12:** parsing telegrams failed with `module 'bitstring' has no attribute 'Reader'`, and all meter sensors were unavailable.

## 1.3.1 - 2026-10-14

No functional changes compared to 1.3.0.

### Changed

- **Dependencies:** `pysml>=0.1.8` instead of a fixed pin (Hassfest requirement); `bitstring` stays pinned to 4.4.0.
- **CI:** tests, Hassfest and HACS validation pass. The brands check is skipped because the integration shares its domain with the core integration.

## 1.3.0 - 2026-10-14

Requires Home Assistant 2026.10 or newer.

### New

- **Setup:** choose a USB/serial device from a list or enter the host and port of a ser2net server; the connection can be reconfigured later.
- **Diagnostics:** sensors for last telegram, reconnects and telegram rate (disabled by default).
- **“Test connection” button:** waits for the next telegram and reports its OBIS codes.
- **OBIS codes:** more values, among them feed-in power (2.7.0), tariff T3 and device ID (96.1.1).

### Changed

- **Immediate updates:** identifiers, versions and status values update as soon as they change.

### Fixed

- **Diagnostics download:** no more blocking call.

## 1.2.1 - 2026-10-14

First release of the EDL21 custom integration. It replaces the core `edl21` integration (same domain, see the README).

### New

- **Setup:** config flow with connection check and reconfigure, options for update interval and minimum power change.
- **Diagnostics:** last-telegram sensor, availability handling, repair issue on missing data and diagnostics download.
- **OBIS codes:** additional values; unknown codes as disabled sensors.
- **Dependencies:** `pysml` 0.1.8 (fixes reading via ser2net/socket), `bitstring` pinned to 4.4.0.
