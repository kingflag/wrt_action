# Aigo AGS21

Personal-fork build profiles for the Aigo AGS21. Shared hardware and U-Boot
metadata is in [device.json](device.json).

## Hardware

- SoC: MediaTek MT7981B, dual-core Cortex-A53
- RAM: 1 GB DDR4
- Flash: 64 GB eMMC
- Ethernet: 1x Gigabit WAN, 2x Gigabit LAN through MT7531
- Wi-Fi: dual-band Wi-Fi 6 using MediaTek vendor driver packages
- LEDs: red status, blue status, green Internet, white Wi-Fi
- Buttons: Reset and Mesh
- UART: 115200 8n1

## Supported targets

| Repository | Branch | ImmortalWrt / kernel | Target notes |
| --- | --- | --- | --- |
| `chasey-dev/immortalwrt-mt798x-rebase` | `25.12` | 25.12 / Linux 6.12 | [target notes](targets/chasey-dev/immortalwrt-mt798x-rebase/25.12/README.md) |
| `padavanonly/immortalwrt-mt798x-mtwifi` | `openwrt-24.10-6.6` | 24.10 / Linux 6.6 | [target notes](targets/padavanonly/immortalwrt-mt798x-mtwifi/openwrt-24.10-6.6/README.md) |

The targets use different boot/image layouts and configuration bases. Select the
matching repository, branch and device tuple and read its target notes before
flashing. Both keep the same optional Yuzhii U-Boot board id `aigo_s21`.

The optional U-Boot builds from the pinned submodule
`Yuzhii0718/bl-mt798x-dhcpd`: board `aigo_s21`, SoC `mt7981`, version `SP2`,
variant `default`, failsafe theme `bootstrap`. Yuzhii's tree is a modified
version of `hanwckf/bl-mt798x`.

These builds use MediaTek proprietary Wi-Fi packages from the selected
downstream source. They are personal-fork builds, not official ImmortalWrt or
OpenWrt device-support submissions. Review upstream licenses before
redistributing.

The first installation can change the boot chain and partition layout. Back up
the full eMMC contents, `mmcblk0boot0`, the existing FIP data and factory data
before flashing. Do not flash an AGS21 image to a GL-X3000, CLX S20P or other
model.
