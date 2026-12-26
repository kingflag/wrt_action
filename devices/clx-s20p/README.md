# CLX S20P

Personal-fork build profiles for the CLX S20P. Shared hardware and U-Boot
metadata is in [device.json](device.json).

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

## Supported targets

| Repository | Branch | ImmortalWrt / kernel | Upstream profile | Target notes |
| --- | --- | --- | --- | --- |
| `chasey-dev/immortalwrt-mt798x-rebase` | `25.12` | 25.12 / Linux 6.12 | `clx_s20p` | [target notes](targets/chasey-dev/immortalwrt-mt798x-rebase/25.12/README.md) |
| `padavanonly/immortalwrt-mt798x-mtwifi` | `openwrt-24.10-6.6` | 24.10 / Linux 6.6 | `supergateway_s20p` | [target notes](targets/padavanonly/immortalwrt-mt798x-mtwifi/openwrt-24.10-6.6/README.md) |

The 24.10 source identifies this hardware as `supergateway_s20p`; the 25.12
source uses `clx_s20p`. Select the matching repository, branch and device tuple
and read its target notes before flashing. Both keep the optional Yuzhii
U-Boot board id `clx_s20`.

The optional U-Boot builds from the pinned submodule
`Yuzhii0718/bl-mt798x-dhcpd`: board `clx_s20`, SoC `mt7986`, version `SP2`,
variant `default`, failsafe theme `bootstrap`. Yuzhii's tree is a modified
version of `hanwckf/bl-mt798x`.

These builds use MediaTek proprietary Wi-Fi packages from the selected
downstream source. They are personal-fork builds, not official ImmortalWrt or
OpenWrt device-support submissions. Review upstream licenses before
redistributing.

Back up eMMC data, `mmcblk0boot0`, the existing FIP area and factory data before
changing layouts or a bootloader. Do not mix images, FIP or BL2 files with
another model.
