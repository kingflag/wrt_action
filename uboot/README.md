# Optional friendly U-Boot (`bl-mt798x` family)

The **Build bl-mt798x U-Boot** workflow builds an optional U-Boot with the
Web failsafe interface from the `bl-mt798x` family. It is independent of
**Build Router Firmware** and the in-tree OpenWrt U-Boot support on the
ImmortalWrt source branches. It does not modify those branches or push any
commits to ImmortalWrt.

## Source and supported targets

The workflow uses the community
[`Yuzhii0718/bl-mt798x-dhcpd`](https://github.com/Yuzhii0718/bl-mt798x-dhcpd)
tree, a modified `hanwckf/bl-mt798x` with an enhanced DHCP/Web failsafe UI.
The source is pinned in each target file to the commit behind the upstream
`2026.10.30-1213-all` release:
`e4cf4dc72d451dc7a86c9508390ad5a2e50743c4`.

The `hanwckf/bl-mt798x` releases do not contain AGS21 or S20P. The Yuzhii tree
provides the board support used by these targets:

| wrt_action target | Source board id | SoC | Storage | Default version | Variant |
| --- | --- | --- | --- | --- | --- |
| `aigo-ags21` | `aigo_s21` | MT7981 | eMMC | `SP2` | `default` |
| `clx-s20p` | `clx_s20` | MT7986 | eMMC | `SP2` | `default` |

The source repository uses `aigo_s21` and `clx_s20` as its board directory
names for the Aigo AGS21 and CLX S20 series respectively. Target metadata is
kept in [`targets/`](targets).

The selected variant is the fork's `default` eMMC build. Its documentation
recommends the default variant for devices with a GPT `production` partition
and says the `ubootmod` variant is mainly for OpenWrt U-Boot UBIMOD layouts.
The default variant includes the Web failsafe UI.

## Running

Open **Actions**, select **Build bl-mt798x U-Boot**, and click **Run workflow**.
Inputs:

- **router**: `aigo-ags21` or `clx-s20p`
- **version**: `SP2` (default), `2025`, or `SP1`
- **failsafe_theme**: `bootstrap` (default), `gl`, or `mtk`
- **publish_release**: publish the results as a separate GitHub Release
  (default `true`)

The workflow checks out the pinned source at a full commit SHA, installs the
dependencies listed by that source, runs its `build.sh`, and collects one FIP
and one BL2 image.

An Actions artifact named `bl-mt798x-uboot-<router>-<run_number>` contains:

- `fip-*.bin`: ATF BL31 plus the friendly U-Boot, including its Web failsafe UI
- `bl2-*.img`: the matching BL2 preloader from the same build
- `build-info.txt`: source repository, commit, board, SoC, version, variant,
  failsafe theme, build time, and workflow run
- `SHA256SUMS`: SHA-256 checksums for the files above

When `publish_release` is enabled, the same files are attached to a release
tag named `uboot-<router>-<YYYYMMDD-HHMM>-r<run_number>`. This helper release
does not mark itself as latest, so the firmware release remains the primary
download.

## Relationship to ImmortalWrt U-Boot

- The official-style ImmortalWrt branches (`ags21-support` and `s20p-support`)
  are unchanged. Their firmware build still produces and uses the in-tree
  OpenWrt U-Boot artifacts.
- This workflow only produces an **optional** `bl-mt798x`-family U-Boot for
  users who prefer its Web failsafe UI and extra recovery features.
- This U-Boot is not a replacement dependency for an upstream ImmortalWrt
  device-support submission.
- Do not mix the generated FIP or BL2 with the in-tree OpenWrt U-Boot artifacts
  from a different build without checking the GPT layout and environment.

## Flashing warning

These files can replace the boot chain and can brick a device if written to the
wrong area or mixed with another layout. Back up the existing eMMC contents and
boot partitions first and keep UART or MaskROM recovery available.

For a device already running a compatible `bl-mt798x` U-Boot, use its own Web
failsafe interface or documented recovery procedure to update the FIP, and
write the BL2 only to its matching boot area when required. For a device using
the in-tree OpenWrt U-Boot and FIT/OpenWrt layout, do not flash these files
until the compatible GPT/layout and recovery path have been verified on that
hardware.

The workflow builds from the pinned upstream source. Test the result on the
target hardware before relying on it.

## Adding or updating a target

Add or edit a file in [`targets/`](targets) and include:

```bash
UBOOT_DISPLAY_NAME="Vendor Model"
UBOOT_SOURCE_REPO="owner/repository"
UBOOT_SOURCE_REF="full 40-character commit SHA"
UBOOT_BOARD="board id in that repository"
UBOOT_SOC="mt7981"
UBOOT_DEFAULT_VERSION="SP2"
UBOOT_VARIANT="default"
UBOOT_DEFAULT_FSTHEME="bootstrap"
```

If a new board has a different variant, check that its version-specific ATF
and U-Boot config directories exist before changing the metadata.
