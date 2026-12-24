# Aigo AGS21

Personal-fork build profile for the Aigo AGS21. Device metadata shared by all
firmware variants is in [device.env](device.env).

## Hardware

- SoC: MediaTek MT7981B, dual-core Cortex-A53
- RAM: 1 GB DDR4
- Flash: 64 GB eMMC
- Ethernet: 1x Gigabit WAN, 2x Gigabit LAN through MT7531
- Wi-Fi: dual-band Wi-Fi 6 using MediaTek vendor driver packages
- LEDs: red status, blue status, green Internet, white Wi-Fi
- Buttons: Reset and Mesh
- UART: 115200 8n1

## Firmware variants

| `firmware` input | ImmortalWrt / kernel | Source tree | Variant notes |
| --- | --- | --- | --- |
| `chasey-25.12` | 25.12 / Linux 6.12 | `kingflag/immortalwrt` `mt798x-25.12` (rebased from `chasey-dev/immortalwrt-mt798x-rebase`) | [chasey-25.12](variants/chasey-25.12/README.md) |
| `padavanonly-24.10` | 24.10 / Linux 6.6 | `padavanonly/immortalwrt-mt798x-mtwifi` | [padavanonly-24.10](variants/padavanonly-24.10/README.md) |

The variants use different boot/image layouts and configuration bases. Select
the matching variant and read its firmware notes before flashing. Both keep
the same device identity and optional Yuzhii U-Boot board id `aigo_s21`.

The optional U-Boot builds from the submodule
`Yuzhii0718/bl-mt798x-dhcpd` at
`e4cf4dc72d451dc7a86c9508390ad5a2e50743c4`:
board `aigo_s21`, SoC `mt7981`, version `SP2`, variant `default`, failsafe
theme `bootstrap`. Yuzhii's tree is a modified version of
[`hanwckf/bl-mt798x`](https://github.com/hanwckf/bl-mt798x); this build uses
the pinned Yuzhii tree unmodified.

These builds use MediaTek proprietary Wi-Fi packages from the selected
downstream source. They are personal-fork builds, not official ImmortalWrt or
OpenWrt device-support submissions. Review the upstream licenses before
redistributing a build.

The first installation can change the boot chain and partition layout. Back
up the full eMMC contents, `mmcblk0boot0`, the existing FIP data and factory
data before flashing. Do not flash an AGS21 image to a GL-X3000, CLX S20P, or
any other model.
