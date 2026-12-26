# wrt_action

A small personal GitHub Actions build repository for MediaTek MT798x routers.
It builds three devices with pinned firmware variants (the Bananapi BPI-R3 Mini
also has official ImmortalWrt 24.10 and 25.12 variants), plus an optional
friendly U-Boot from one pinned subproject:

| Device id | Device | Friendly U-Boot |
| --- | --- | --- |
| `aigo-ags21` | Aigo AGS21 | `aigo_s21` (Yuzhii `bl-mt798x-dhcpd`) |
| `clx-s20p` | CLX S20P | `clx_s20` (Yuzhii `bl-mt798x-dhcpd`) |
| `bananapi-r3-mini` | Bananapi BPI-R3 Mini | not used (`UBOOT_ENABLED="false"`, in-tree preloader/FIP images) |

| `firmware` input | ImmortalWrt | Kernel | Firmware source | Branch | AGS21 / S20P / R3 Mini profile |
| --- | --- | --- | --- | --- | --- |
| `chasey-25.12` (default) | 25.12 | Linux 6.12.118 | `kingflag/immortalwrt` | `mt798x-25.12` | `aigo_ags21` / `clx_s20p` / `bananapi_bpi-r3-mini` |
| `padavanonly-24.10` | 24.10 | Linux 6.6.133 | `padavanonly/immortalwrt-mt798x-mtwifi` | `openwrt-24.10-6.6` | patched `aigo_ags21` / `supergateway_s20p` / `bananapi_bpi-r3-mini` |
| `official-24.10` (BPI-R3 Mini only) | 24.10 | Linux 6.6 | `immortalwrt/immortalwrt` | `openwrt-24.10` | — / — / `bananapi_bpi-r3-mini` |
| `official-25.12` (BPI-R3 Mini only) | 25.12 | Linux 6.12.122 | `immortalwrt/immortalwrt` | `openwrt-25.12` | — / — / `bananapi_bpi-r3-mini` |

This is a personal-fork build, not an official ImmortalWrt distribution.

## Based on upstream repositories

This repository's configuration and workflow are **based on and modified for
this build** from these projects:

1. **[immortalwrt/immortalwrt](https://github.com/immortalwrt/immortalwrt)** —
   branches `openwrt-24.10` and `openwrt-25.12`
   - 24.10 pinned commit: `dddb32150f89291c0b68e58dfdf098bfee0691fa`
   - Used as the `official-24.10` firmware source for the Bananapi BPI-R3 Mini:
     upstream Linux, DTS, device profile, boot-chain packages and the in-tree
     mainline MT76 Wi-Fi stack (not the MediaTek vendor Wi-Fi driver).
   - 25.12 pinned commit: `8ad73ba681cad9344e94cd4ca2093d681fe28471`
   - Used by the BPI-R3 Mini `official-25.12` variant: Linux 6.12.122 with the
     same official mainline MT76 Wi-Fi stack and in-tree boot chain.
2. **[kingflag/immortalwrt](https://github.com/kingflag/immortalwrt)** — branch `mt798x-25.12`
   - Pinned commit: `f5fe62b9cfb5c42205524b5e3f7708d4be6ce19c`
   - Used as the 25.12 / Linux 6.12 firmware source: Linux, DTS, device
     profiles, MTK Wi-Fi drivers/packages, rootfs and image recipes.
   - **Source of `mt798x-25.12`**: rebased from
     [chasey-dev/immortalwrt-mt798x-rebase](https://github.com/chasey-dev/immortalwrt-mt798x-rebase)
     branch `25.12` (commit `475b0929907b2fbc85420efc7ad4fcf588c8fc57`) onto
     official `immortalwrt/immortalwrt` `openwrt-25.12`
     (commit `8ad73ba681cad9344e94cd4ca2093d681fe28471`). It carries chasey-dev's
     MTK OpenWrt Feeds vendor-Wi-Fi stack and MT798x device support on top of
     the official ImmortalWrt tree. Full provenance, contents, purpose and why
     it is a separate branch (not merged into `master`) are documented in that
     branch's root `README.md`.
   - The `chasey-25.12` device `.config` files are derived from that branch's
     `defconfig/mt7986-ax6000.config` and `defconfig/mt7981-ax3000.config`
     (originally from chasey-dev) and trimmed to select one router.
3. **[padavanonly/immortalwrt-mt798x-mtwifi](https://github.com/padavanonly/immortalwrt-mt798x-mtwifi)**
   - Formerly addressed as `padavanonly/immortalwrt-mt798x-24.10` (redirect).
   - Branch: `openwrt-24.10-6.6`
   - Pinned commit: `c377f2a9263b499a6656a290481e19a9824629ea`
   - Used as the 24.10 / Linux 6.6 firmware source.
   - The `padavanonly-24.10` configs are derived from that source's
     `defconfig/mt7981-ax3000_dae.config` and
     `defconfig/mt7975-ipailna-high-power_dae.config`.
   - AGS21 is not defined in that tree; the `support.patch` stored with the
     AGS21 24.10 variant adds its DTS/profile/board handling. That integration
     is adapted from the `kingflag/Actions-OpenWrt-MT798X` `24.10/aigo-ags21`
     recipe, whose DTS credits dailook / `kiddin9/Kwrt`.
4. **[Yuzhii0718/bl-mt798x-dhcpd](https://github.com/Yuzhii0718/bl-mt798x-dhcpd)**
   - Submodule: `third_party/bl-mt798x-dhcpd`
   - Pinned commit: `e4cf4dc72d451dc7a86c9508390ad5a2e50743c4`
     (`2026.10.30-1213-all`)
   - Used unmodified to build the optional ATF/U-Boot FIP and BL2 for the
     friendly U-Boot with Web failsafe UI.
   - **Upstream provenance**: Yuzhii's tree is a modified version of
     [hanwckf/bl-mt798x](https://github.com/hanwckf/bl-mt798x), adding DHCPD,
     the advanced Web UI, internationalization, additional management features
     and board support. This repository consumes Yuzhii's downstream tree; it
     does not build directly from hanwckf's repository.

The original projects retain their own copyrights and licenses. The
`chasey-25.12` and `padavanonly-24.10` sources are downstream MediaTek
vendor-Wi-Fi trees; their Wi-Fi driver packages are proprietary/restricted and
are not intended for an upstream ImmortalWrt submission. The `official-24.10`
and `official-25.12` variants stay on official ImmortalWrt's mainline MT76
Wi-Fi stack. Review the upstream license files.

## Repository layout

```text
.github/workflows/build.yml             Build firmware + optional friendly U-Boot
firmwares/<variant>.env                 Shared firmware source pins for a variant
devices/<device>/
  device.env                            Hardware/U-Boot metadata shared by variants
  README.md                             Hardware and variant index
  variants/<variant>/
    firmware.config                     Device config for this source/kernel
    plugins.yml                         Default plugin modules for this variant
    required-config.txt                 Symbols verified after make defconfig
    required-artifacts.txt              Images required in this variant's bundle
    README.md                           Sources, outputs and installation notes
    support.patch                       Optional source-tree device integration
plugins/modules/<id>/module.json        Declarative optional plugin modules
plugins/README.md                       Module catalog and extension contract
tools/plugin_builder/                   Planner, config overlay, pinned-source installer
tests/test_plugin_builder.py            Unit and repository-layout tests
third_party/bl-mt798x-dhcpd/            Pinned Git submodule (Yuzhii U-Boot/ATF)
```

Available variants:

- `chasey-25.12` for all supported devices
- `padavanonly-24.10` for all supported devices
- `official-24.10` for `bananapi-r3-mini` only (official ImmortalWrt 24.10)
- `official-25.12` for `bananapi-r3-mini` only (official ImmortalWrt 25.12)

## Building

1. Open the repository's **Actions** tab.
2. Select **Build Firmware** and click **Run workflow**.
3. Choose `device`: `aigo-ags21` (default), `clx-s20p` or `bananapi-r3-mini`.
4. Choose `firmware`: `chasey-25.12` (default), `padavanonly-24.10` or
   `official-24.10` / `official-25.12` (official ImmortalWrt, available only
   for `bananapi-r3-mini`).
5. Choose `runner`: `self-hosted` (default, dedicated WSL2 runner) or
   `ubuntu-24.04` (GitHub-hosted).
6. Keep `build_friendly_uboot` enabled (default) to produce the Yuzhii FIP and
   BL2 together with the firmware. Devices whose `device.env` sets
   `UBOOT_ENABLED="false"` (currently `bananapi-r3-mini`) always skip that
   build and bundle their own in-tree preloader/FIP/GPT images instead.
7. `plugins` defaults to `default`, which reads that variant's `plugins.yml`
   (currently all 19 modules for every variant). Enter `none` for a firmware
   with no optional modules, or enter comma-separated IDs such as
   `ttyd,diskman` to override the selection. See the
   [plugin module guide](plugins/README.md).
8. Wait for the run to finish, or use the firmware Release created at the end.

The default build adds the selected variant's modules and fetches only their
pinned third-party source trees. It copies the variant `.config`, applies its
package options and runs `make defconfig` / `make`. If
`variants/<variant>/support.patch` exists it is checked and applied to the
pinned source checkout before configuration. There are no monolithic
`diy-part` scripts.

Each selected module is checked against the Go toolchains offered by the
installed firmware feeds. A declared-incompatible module (and anything that
depends on it) produces a warning and is omitted from config, sources and the
image; other compatible plugins still build. For example, official 24.10 only
offers Go 1.23.12 while the pinned `openlist2` needs Go >= 1.26.4, so that
variant warns and packs the remaining plugins. Official 25.12 packs all 19.
See the [plugin compatibility notes](plugins/README.md#environment-compatibility).

### Runner selection and caches

The `runner` input selects the job's `runs-on` target:

| `runner` | Actual runner | Setup | Build jobs |
| --- | --- | --- | ---: |
| `self-hosted` (default) | Dedicated WSL2 Ubuntu 24.04 runner (`self-hosted` label) | Verify preinstalled tools; no sudo | 8 |
| `ubuntu-24.04` | GitHub-hosted runner | Clean workspace and install dependencies automatically | 4 |

Both options run the same firmware/profile/plugin logic and produce the same
bundle. The setup step is selected by GitHub's `runner.environment` context,
so the destructive GitHub-hosted cleanup and APT installation are skipped on
the local runner.

The self-hosted runner user does not need sudo. Its preinstalled tools
include the ImmortalWrt build dependencies, `gcc-aarch64-linux-gnu`,
`qemu-aarch64-static`, `python3-yaml`, `gh`, `git` and `make`.

The persistent cache is kept outside the checked-out repository:

```text
$RUNNER_WORKSPACE/wrt_action-build-cache/<device>/<firmware>/
  openwrt/          source + dl/ + build_dir/ + staging_dir/
  uboot-dist/       freshly built Yuzhii FIP/BL2, if enabled
```

On the self-hosted runner, when the same device and firmware variant is rebuilt
at the same pinned commit, the OpenWrt tree and its downloaded/compiled caches
are reused; the device support patch is detected as already applied. If the
pinned commit changes, the incompatible source/build tree is recreated. Local
builds use `BUILD_JOBS=8` to stay within the WSL memory limit.
`actions/checkout` only cleans the repository workspace, not this sibling
cache directory. A GitHub-hosted job starts with a fresh empty cache on every
run.

## Output bundle

The artifact is named `wrt_action-<device>-<run_number>`. Release tags use
`<brand>-<model>-<version>-<YYYYMMDD-HHMM>-r<run_number>`, where `<version>`
is the selected ImmortalWrt version (`25.12` or `24.10`). Examples:

```text
aigo-ags21-25.12-20261220-0126-r5
clx-s20p-25.12-20261220-0126-r6
aigo-ags21-24.10-20261222-1000-r12
```

The flat bundle contains:

- Firmware files listed in the selected variant's `required-artifacts.txt`:
  - `chasey-25.12` AGS21: `*aigo_ags21-emmc-gpt.bin`,
    `*aigo_ags21-initramfs-recovery.itb`,
    `*aigo_ags21-squashfs-sysupgrade.itb`
  - `chasey-25.12` S20P: `*clx_s20p-initramfs-kernel.bin`,
    `*clx_s20p-squashfs-sysupgrade.bin`
  - `padavanonly-24.10` AGS21: `*aigo_ags21-initramfs-kernel.bin`,
    `*aigo_ags21-squashfs-sysupgrade.bin`
  - `padavanonly-24.10` S20P: `*supergateway_s20p-initramfs-kernel.bin`,
    `*supergateway_s20p-squashfs-sysupgrade.bin`
  - `chasey-25.12`, `padavanonly-24.10`, `official-24.10` and
    `official-25.12` R3 Mini:
    `*bpi-r3-mini-squashfs-sysupgrade.itb`,
    `*bpi-r3-mini-initramfs-recovery.itb`,
    `*bpi-r3-mini-emmc-gpt.bin`, `*bpi-r3-mini-emmc-preloader.bin`,
    `*bpi-r3-mini-emmc-bl31-uboot.fip`, `*bpi-r3-mini-snand-factory.bin`,
    `*bpi-r3-mini-snand-preloader.bin`, `*bpi-r3-mini-snand-bl31-uboot.fip`
- When enabled (and not disabled by the device's `UBOOT_ENABLED="false"`), one
  friendly U-Boot `fip-mt798x_*.bin` and matching `bl2-mt798x_*.img` from
  `Yuzhii0718/bl-mt798x-dhcpd`
- `build-info.txt`: firmware variant/version/kernel, both source repositories
  and commits, device, U-Boot settings, whether a variant patch was applied,
  included/skipped optional plugin IDs and source count, build time, workflow
  run and release tag
- `firmware.env`: the selected immutable firmware source pins
- `plugins-manifest.json`: selected module IDs, requested package/config
  overrides, and every included third-party source URL plus full commit SHA
- `firmware.config`: the exact config after `make defconfig`
- `firmware-profiles.json` and `firmware-upstream-sha256sums` when produced
- `device.env`, `device-plugin-defaults.yml`, `DEVICE_README.md`,
  `FIRMWARE_README.md`
- `SHA256SUMS`: SHA-256 checksums for the bundle members

Artifacts are kept for 30 days. The same files are attached to a GitHub
Release. The 24.10 and 25.12 variants use different image formats and upstream
profile identifiers; do not treat their images as interchangeable.

## Device notes

- [Aigo AGS21](devices/aigo-ags21/README.md)
  - [chasey-25.12](devices/aigo-ags21/variants/chasey-25.12/README.md)
  - [padavanonly-24.10](devices/aigo-ags21/variants/padavanonly-24.10/README.md)
- [CLX S20P](devices/clx-s20p/README.md)
  - [chasey-25.12](devices/clx-s20p/variants/chasey-25.12/README.md)
  - [padavanonly-24.10](devices/clx-s20p/variants/padavanonly-24.10/README.md)
- [Bananapi BPI-R3 Mini](devices/bananapi-r3-mini/README.md)
  - [chasey-25.12](devices/bananapi-r3-mini/variants/chasey-25.12/README.md)
  - [padavanonly-24.10](devices/bananapi-r3-mini/variants/padavanonly-24.10/README.md)
  - [official-24.10](devices/bananapi-r3-mini/variants/official-24.10/README.md)
  - [official-25.12](devices/bananapi-r3-mini/variants/official-25.12/README.md)

Read the device and variant notes before flashing. Switching boot layout or
source line can require a full backup and recovery path; always keep UART or
MaskROM recovery available.

## Updating the pins

- Shared firmware source: update the corresponding
  `firmwares/<variant>.env`, then re-check every consuming device's variant
  config and artifacts. `official-24.10` and `official-25.12` each currently
  have one consumer (BPI-R3 Mini); `chasey-25.12` and `padavanonly-24.10` are
  shared by all three devices.
- Device-specific source changes: update `devices/<device>/variants/<variant>/`
  and verify any `support.patch` against the new pinned commit.
- Friendly U-Boot: update the submodule to the new commit and update the commit
  recorded here; keep the gitlink and the documentation in sync.
- Plugin modules: update only that module's `module.json`; third-party sources
  are pinned to full commit SHAs and fetched at build time.
