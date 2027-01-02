# Spectrum SBE1V1K

Personal-fork build profiles for the Spectrum SBE1V1K (also sold as the Askey
RTQ7300T). Shared hardware and boot metadata is in [device.json](device.json).

## Hardware

- SoC: Qualcomm IPQ9570 (the upstream DTS uses the `qcom,ipq9574` compatible)
- RAM: 2 GB
- Flash: 8 GB eMMC
- Ethernet: 1x 10GbE WAN (RTL8261BE), 1x 2.5GbE LAN (QCA8081), 2x 1GbE LAN (QCA8075)
- Wi-Fi: three 4x4 Wi-Fi 7 radios (2.4/5/6 GHz), exposed through the upstream
  `ath12k` driver
- Other: RGB status LED, reset button, PWM fan
- USB: none
- UART: 115200 8n1

## Supported targets

| Repository | Branch | OpenWrt / kernel | Wi-Fi stack | Target notes |
| --- | --- | --- | --- | --- |
| `openwrt/openwrt` | `main` | SNAPSHOT / Linux 6.18 | upstream `ath12k` | [target notes](targets/openwrt/openwrt/main/README.md) |

The upstream `askey_sbe1v1k` profile and its `qualcommbe/ipq95xx` target provide
the DTS, board data and driver packages. The firmware also covers the Askey
SBE1V1K and Spectrum/Askey EBE1V1K aliases, which use the same hardware design.
No `support.patch` is required.

## Boot and installation

This is **not** a web-UI-only installation. Upstream's first-install procedure
requires opening the case, a serial console, shorting the eMMC clock to enter
U-Boot, booting the initramfs over TFTP and then installing a sysupgrade image.
The procedure can brick the device; keep a complete eMMC backup and follow the
upstream instructions exactly. The factory and sysupgrade images in this build
bundle do not remove that initial-install requirement.

This device does **not** use the optional Yuzhii `bl-mt798x-dhcpd` U-Boot.
`device.json` sets `uboot.enabled=false`, so the workflow always skips that
build even when `build_friendly_uboot` is enabled.

Current OpenWrt snapshots have an open multi-radio numbering bug for this
platform (OpenWrt issue #24370). After flashing, verify that `radio0`, `radio1`
and `radio2` still map to the intended 2.4 GHz, 5 GHz and 6 GHz bands and check
`/etc/config/wireless` after reboots. 6 GHz availability also depends on the
regulatory domain.

This is a personal-fork build from OpenWrt main, not an official OpenWrt
release or upstream device-support submission. Review upstream licenses before
redistributing.
