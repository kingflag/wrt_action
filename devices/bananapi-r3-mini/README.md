# Bananapi BPI-R3 Mini

Personal-fork build profile for the Banana Pi BPI-R3 Mini (MT7986A). Device
metadata shared by all firmware variants is in [device.env](device.env).

## Hardware

- SoC: MediaTek MT7986A (Filogic 830), quad-core Cortex-A53
- RAM: 2 GB DDR4
- Flash: 128 MB SPI-NAND and 8 GB eMMC
- Ethernet: 2x 2.5GbE (Airoha EN8811H PHYs)
- Wi-Fi: on-board MT7976C Wi-Fi 6 (2.4 GHz 2x2 + 5 GHz 3x3)
- Expansion: M.2 Key M (PCIe NVMe), M.2 Key B (USB 3.0 + SIM), USB 2.0
- Other: PWM fan, boot switch, 5 LEDs, USB-C PD power
- UART: 115200 8n1

## Firmware variants

| `firmware` input | ImmortalWrt / kernel | Source tree | Upstream profile | Variant notes |
| --- | --- | --- | --- | --- |
| `chasey-25.12` | 25.12 / Linux 6.12 | `kingflag/immortalwrt` `mt798x-25.12` (rebased from `chasey-dev/immortalwrt-mt798x-rebase`) | `bananapi_bpi-r3-mini` | [chasey-25.12](variants/chasey-25.12/README.md) |
| `padavanonly-24.10` | 24.10 / Linux 6.6 | `padavanonly/immortalwrt-mt798x-mtwifi` | `bananapi_bpi-r3-mini` | [padavanonly-24.10](variants/padavanonly-24.10/README.md) |
| `official-24.10` | 24.10 / Linux 6.6 | `immortalwrt/immortalwrt` `openwrt-24.10` | `bananapi_bpi-r3-mini` | [official-24.10](variants/official-24.10/README.md) |
| `official-25.12` | 25.12 / Linux 6.12 | `immortalwrt/immortalwrt` `openwrt-25.12` | `bananapi_bpi-r3-mini` | [official-25.12](variants/official-25.12/README.md) |

All four upstream trees already define the `bananapi_bpi-r3-mini` profile, its
DTS and its in-tree `u-boot-mt7986_bananapi_bpi-r3-mini-*` packages, so none of
the variants needs a `support.patch`.

## Bootloader

This device does **not** use the optional Yuzhii
`bl-mt798x-dhcpd` U-Boot. `device.env` sets `UBOOT_ENABLED="false"`, which makes
the workflow skip the friendly U-Boot build even when `build_friendly_uboot` is
left enabled, and `build-info.txt` records `uboot_included=false`. The bundle
ships the upstream boot chain instead:

- eMMC: `*-emmc-gpt.bin`, `*-emmc-preloader.bin`, `*-emmc-bl31-uboot.fip`
- SPI-NAND: `*-snand-factory.bin` (and `*-snand-preloader.bin`,
  `*-snand-bl31-uboot.fip`)

Keep a recovery path (boot switch for SD-card boot) and do not mix these images
with AGS21 or S20P files.

The `chasey-25.12` and `padavanonly-24.10` builds use MediaTek proprietary
Wi-Fi packages from the selected downstream source; the `official-24.10` and
`official-25.12` variants use the upstream in-tree MT76 Wi-Fi packages instead.
All are personal-fork builds, not official ImmortalWrt or OpenWrt
device-support submissions. Review the upstream licenses before redistributing
a build.
