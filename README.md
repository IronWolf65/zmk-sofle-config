**English** | [Русский](README.ru.md)

# ZMK Config for Sofle Choc (AliExpress/PandaKB)

This is a [ZMK Firmware](https://zmk.dev/) configuration for the **Sofle Choc** split keyboard.

**Kit:** Sofle Choc  
**Controller:** SuperMini nRF52840

## Hardware

- Encoder EC11 (low profile) — left half
- OLED 128x32 — both halves
- LED
- Battery
- Touchpad TPS43 — right half
- Dongle: third SuperMini nRF52840 connected to the host over USB (central device)

## Building Firmware

Four firmwares are built: `sofle_mod_left`, `sofle_mod_right`, `sofle_dongle` and `settings_reset`.
The keyboard only works with the dongle; after a firmware change, flash `settings_reset` on all three
controllers.

Firmware can be built automatically using **GitHub Actions** in this repository. Pre-built `.uf2` files will be available in the [Actions](https://github.com/IronWolf65/zmk-sofle-config/actions) runs or in the `output/` directory after a successful build.

## Local Build

For local firmware build, use [zmk-docker-build](https://github.com/IronWolf65/zmk-docker-build).  
Run `make build`.

## Resources

- [ZMK Documentation](https://zmk.dev/docs)
- [ZMK Keymaps Guide](https://zmk.dev/docs/keymaps)
