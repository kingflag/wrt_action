# CLX S20P

Personal-fork build profile for the CLX S20P. Device metadata shared by all
firmware variants is in [device.env](device.env).

## Hardware

- SoC: MediaTek MT7986A (Filogic 830), quad-core Cortex-A53
- RAM: 2 GB DDR4
- Flash: eMMC (HS400); the common S20P configuration is 128 GB
- Ethernet: MT7531 switch and Realtek 2.5GbE PHYs
- Wi-Fi: MT7986 platform Wi-Fi 6 using MediaTek vendor driver packages
- Expansion: USB 3.0, PCIe / M.2 NVMe
- LEDs: status LED and WLAN LEDs
- Button: Reset
- UART: 115200 8n1

## Firmware variants

| `firmware` input | ImmortalWrt / kernel | Source tree | Upstream profile | Variant notes |
| --- | --- | --- | --- | --- |
| `chasey-25.12` | 25.12 / Linux 6.12 | `kingflag/immortalwrt` `mt798x-25.12` (rebased from `chasey-dev/immortalwrt-mt798x-rebase`) | `clx_s20p` | [chasey-25.12](variants/chasey-25.12/README.md) |
| `padavanonly-24.10` | 24.10 / Linux 6.6 | `padavanonly/immortalwrt-mt798x-mtwifi` | `supergateway_s20p` | [padavanonly-24.10](variants/padavanonly-24.10/README.md) |

The 24.10 source identifies this hardware as `supergateway_s20p`; the 25.12
source uses `clx_s20p`. Select the matching variant and read its firmware
notes before flashing. Both keep the same optional Yuzhii U-Boot board id
`clx_s20`.

The optional U-Boot builds from the submodule
`Yuzhii0718/bl-mt798x-dhcpd` at
`e4cf4dc72d451dc7a86c9508390ad5a2e50743c4`:
board `clx_s20`, SoC `mt7986`, version `SP2`, variant `default`, failsafe
theme `bootstrap`. Yuzhii's tree is a modified version of
[`hanwckf/bl-mt798x`](https://github.com/hanwckf/bl-mt798x); this build uses
the pinned Yuzhii tree unmodified.

These builds use MediaTek proprietary Wi-Fi packages from the selected
downstream source. They are personal-fork builds, not official ImmortalWrt or
OpenWrt device-support submissions. Review the upstream licenses before
redistributing a build.

Back up the eMMC data, `mmcblk0boot0`, the existing FIP area and factory data
before changing layouts or a bootloader. Do not mix images, FIP or BL2 files
with another model.
