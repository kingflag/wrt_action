# wrt_action

A small personal GitHub Actions build repository for MediaTek MT798x routers.
It builds two devices from one pinned downstream firmware source and an optional
friendly U-Boot from one pinned subproject:

| Device id | Device | Firmware profile | U-Boot board |
| --- | --- | --- | --- |
| `aigo-ags21` | Aigo AGS21 | `aigo_ags21` | `aigo_s21` |
| `clx-s20p` | CLX S20P | `clx_s20p` | `clx_s20` |

This is a personal-fork build, not an official ImmortalWrt distribution.

## Based on two upstream repositories

This repository's configuration and workflow are **based on and modified for
this build** from these two projects:

1. **[chasey-dev/immortalwrt-mt798x-rebase](https://github.com/chasey-dev/immortalwrt-mt798x-rebase)**
   - Branch: `25.12`
   - Pinned commit: `6b6cb49719cc3ec228ee373fe767ddf48c525a70`
   - Used as the firmware source: Linux, DTS, device profiles, MTK Wi-Fi
     drivers/packages, rootfs and image recipes.
   - Device `.config` files here are derived from that project's
     `defconfig/mt7986-ax6000.config` and `defconfig/mt7981-ax3000.config`
     and trimmed to select one router for this build.
   - This downstream source includes MediaTek's proprietary/restricted Wi-Fi
     driver packages. They are used only for this personal fork; they are not
     open-source drivers and are not intended for an upstream ImmortalWrt
     submission. See the upstream project and its license files.
2. **[Yuzhii0718/bl-mt798x-dhcpd](https://github.com/Yuzhii0718/bl-mt798x-dhcpd)**
   - Submodule: `third_party/bl-mt798x-dhcpd`
   - Pinned commit: `e4cf4dc72d451dc7a86c9508390ad5a2e50743c4`
     (`2026.10.30-1213-all`)
   - Used unmodified as a subproject to build the optional ATF/U-Boot FIP and
     BL2 for the friendly U-Boot with Web failsafe UI.

The original projects retain their own copyrights and licenses. No official
`immortalwrt/immortalwrt` or `padavanonly` source is required.

## Repository layout

```text
.github/workflows/build.yml        Build firmware + optional friendly U-Boot
plugins/modules/<id>/module.json   Declarative plugin modules (defaults: devices/*/plugins.yml)
plugins/README.md                  Module catalog and extension contract
tools/plugin_builder/              Planner, config overlay, pinned-source installer
tests/test_plugin_builder.py       Unit tests for the plugin builder
devices/aigo-ags21/
  device.env                       Device and build settings
  firmware.config                  chasey-dev 25.12 .config for AGS21
  plugins.yml                      Default plugin module list (all modules)
  required-config.txt              Config symbols verified after make defconfig
  required-artifacts.txt           Firmware files required in the bundle
  README.md                        Hardware and installation notes
devices/clx-s20p/                  Same layout for CLX S20P
third_party/bl-mt798x-dhcpd/        Pinned Git submodule (Yuzhii U-Boot/ATF)
LICENSE
README.md
```

## Building

1. Open the repository's **Actions** tab.
2. Select **Build Firmware** and click **Run workflow**.
3. Choose `device`: `aigo-ags21` (default) or `clx-s20p`.
4. Keep `build_friendly_uboot` enabled (default) to produce the Yuzhii FIP and
   BL2 together with the firmware. Disable it to build only the chasey-dev
   firmware.
5. `plugins` defaults to `default`, which uses the device's `plugins.yml`
   (currently all 19 modules). Enter `none` for the pure firmware, or enter
   comma-separated IDs such as `ttyd,diskman` to override the selection. See
   the [plugin module guide](plugins/README.md) for the full catalog.
6. Wait for the run to finish, or use the firmware Release created at the end.

With `plugins: none`, only two external sources are used:

- `chasey-dev/immortalwrt-mt798x-rebase` at the pinned firmware commit above
- `Yuzhii0718/bl-mt798x-dhcpd` at the submodule commit above

The default build adds all modules listed in the device's `plugins.yml` and
fetches their pinned third-party sources into the throwaway build tree. It
copies the device `.config`, applies only the package options for selected
modules, and runs `make defconfig`/`make`. It does not use monolithic
`diy-part` scripts or patch the chasey-dev source tree.

## Output bundle

The artifact is named `wrt_action-<device>-<run_number>`. Release tags use
`<brand>-<model>-<version>-<YYYYMMDD-HHMM>-r<run_number>`, where the router id
provides `<brand>-<model>` (for example `aigo-ags21`), `<version>` is the
firmware branch (`25.12`), and the final field is the GitHub run number.

Examples:

```text
aigo-ags21-25.12-20261220-0126-r5
clx-s20p-25.12-20261220-0126-r6
```

The flat bundle contains:

- Firmware files listed in the device's `required-artifacts.txt`:
  - AGS21: `*aigo_ags21-emmc-gpt.bin`,
    `*aigo_ags21-initramfs-recovery.itb`,
    `*aigo_ags21-squashfs-sysupgrade.itb`
  - S20P: `*clx_s20p-initramfs-kernel.bin`,
    `*clx_s20p-squashfs-sysupgrade.bin`
- When enabled, one friendly U-Boot `fip-mt798x_*.bin` and its matching
  `bl2-mt798x_*.img` from `Yuzhii0718/bl-mt798x-dhcpd` (SP2, default variant,
  bootstrap failsafe theme)
- `build-info.txt`: both source repositories and commits, device, U-Boot
  settings, optional plugin IDs/source count, build time, workflow run and
  release tag
- `plugins-manifest.json`: selected module IDs, requested package/config
  overrides, and every included third-party source URL plus full commit SHA
- `device-plugin-defaults.yml`: the device's default module list
- `firmware.config`: the exact config after `make defconfig`
- `firmware-profiles.json` and `firmware-upstream-sha256sums` when produced by
  the upstream build
- `device.env`, `DEVICE_README.md`
- `SHA256SUMS`: SHA-256 checksums for the bundle members

Artifacts are kept for 30 days. The same files are attached to a GitHub
Release.

## Device notes

- [Aigo AGS21](devices/aigo-ags21/README.md)
- [CLX S20P](devices/clx-s20p/README.md)

Read the device README before flashing. The first installation can change the
boot chain and partition layout; always make a full backup and keep UART or
MaskROM recovery available.

## Updating the pins

- Firmware source: update `FIRMWARE_BRANCH`/`FIRMWARE_REF` in both
  `devices/*/device.env`, then re-check the configs and artifact names.
- Friendly U-Boot: update the submodule to the new commit and update the commit
  recorded here; keep the gitlink and the documentation in sync.
- Plugin modules: update only that module's `module.json`; third-party sources
  are pinned to full commit SHAs and fetched at build time.
- Wi-Fi packages in the chasey-dev tree are MediaTek proprietary code. Use
  them in this personal fork only within the permissions you have; see the
  upstream licensing terms.
