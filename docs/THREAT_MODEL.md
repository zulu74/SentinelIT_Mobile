# Threat model

## What the tool is for
Helping a person or an analyst decide which installed apps deserve review.

## Assets
The owner's SMS one-time codes, banking sessions, contacts, microphone, camera and location.

## Threats considered
| Threat | Signal used |
|---|---|
| Banking trojan using overlays and accessibility | SYSTEM_ALERT_WINDOW + BIND_ACCESSIBILITY_SERVICE |
| OTP theft | READ/RECEIVE_SMS (or notification listener) + INTERNET |
| Stalkerware | Microphone + camera + background location |
| Dropper apps | REQUEST_INSTALL_PACKAGES |
| Persistence | BIND_DEVICE_ADMIN, which can resist uninstall |
| PIN guessing | scrypt hash, 30 s to 15 min lockout, constant-time compare |

## Not covered
- Runtime behaviour, network traffic, obfuscated or packed code
- Apps that abuse a single permission quietly
- Devices without USB debugging, and iOS
- Anything on the device blocking, removing or quarantining an app
- A rooted or compromised device (it can lie to adb)

## Design choices
- Only **granted** permissions count; a denied request is not a risk.
- adb is called with argument lists, never a shell, and package names are validated with a strict regex.
- No network access and no secrets: the tool reads from a device the owner connects.
