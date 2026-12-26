# Bananapi BPI-R3 Mini

Personal-fork build profiles for the Banana Pi BPI-R3 Mini (MT7986A). Shared
hardware and U-Boot metadata is in [device.json](device.json).

## Hardware

- SoC: MediaTek MT7986A (Filogic 830), quad-core Cortex-A53
- RAM: 2 GB DDR4
- Flash: 128 MB SPI-NAND and 8 GB eMMC
- Ethernet: 2x 2.5GbE (Airoha EN8811H PHYs)
- Wi-Fi: on-board MT7976C Wi-Fi 6 (2.4 GHz 2x2 + 5 GHz 3x3)
- Expansion: M.2 Key M (PCIe NVMe), M.2 Key B (USB 3.0 + SIM), USB 2.0
- Other: PWM fan, boot switch, 5 LEDs, USB-C PD power
- UART: 115200 8n1

## Supported targets

| Repository | Branch | ImmortalWrt / kernel | Wi-Fi stack | Target notes |
| --- | --- | --- | --- | --- |
| `immortalwrt/immortalwrt` | `openwrt-25.12` | 25.12 / Linux 6.12 | upstream mainline MT76 | [target notes](targets/immortalwrt/immortalwrt/openwrt-25.12/README.md) |
| `immortalwrt/immortalwrt` | `openwrt-24.10` | 24.10 / Linux 6.6 | upstream mainline MT76 | [target notes](targets/immortalwrt/immortalwrt/openwrt-24.10/README.md) |
| `chasey-dev/immortalwrt-mt798x-rebase` | `25.12` | 25.12 / Linux 6.12 | MediaTek vendor | [target notes](targets/chasey-dev/immortalwrt-mt798x-rebase/25.12/README.md) |
| `padavanonly/immortalwrt-mt798x-mtwifi` | `openwrt-24.10-6.6` | 24.10 / Linux 6.6 | MediaTek vendor | [target notes](targets/padavanonly/immortalwrt-mt798x-mtwifi/openwrt-24.10-6.6/README.md) |

All four targets use the upstream `bananapi_bpi-r3-mini` profile, its DTS and
its in-tree `u-boot-mt7986_bananapi_bpi-r3-mini-*` packages. No target needs a
`support.patch`. The two `immortalwrt/immortalwrt` targets use the upstream
in-tree MT76 Wi-Fi packages; the downstream branches use MediaTek vendor Wi-Fi.

## Bootloader

This device does **not** use the optional Yuzhii `bl-mt798x-dhcpd` U-Boot.
`device.json` sets `uboot.enabled=false`, so the workflow skips the friendly
U-Boot build even when `build_friendly_uboot` is enabled and records
`uboot_included=false`. The bundle ships the in-tree boot chain instead:

- eMMC: `*-emmc-gpt.bin`, `*-emmc-preloader.bin`, `*-emmc-bl31-uboot.fip`
- SPI-NAND: `*-snand-factory.bin` (and `*-snand-preloader.bin`,
  `*-snand-bl31-uboot.fip`)

All targets share image name prefixes but come from different sources and
Wi-Fi stacks. Treat them as separate firmware and do not mix them with AGS21
or S20P files. Keep the SD-card boot switch recovery path and back up eMMC and
SPI-NAND before changing the bootloader or partition layout. These are
personal-fork builds, not official ImmortalWrt or OpenWrt device-support
submissions. Review upstream licenses before redistributing.
