# CLX S20P

Personal-fork `chasey-dev/immortalwrt-mt798x-rebase@25.12` target for the CLX S20P. Device identity is in
[device.json](../../../../device.json), the source pin is in
[repositories/chasey-dev/immortalwrt-mt798x-rebase.json](../../../../../../repositories/chasey-dev/immortalwrt-mt798x-rebase.json), and this
target's firmware configuration is in [firmware.config](firmware.config).

## Hardware

- SoC: MediaTek MT7986A (Filogic 830), quad-core Cortex-A53
- RAM: 2 GB DDR4
- Flash: eMMC (HS400); the common S20P configuration is 128 GB
- Ethernet: MT7531 switch and Realtek 2.5GbE PHYs
- Wi-Fi: MT7986 platform Wi-Fi 6 using the MediaTek vendor driver packages from
  the `chasey-dev/immortalwrt-mt798x-rebase` `25.12` source
- Expansion: USB 3.0, PCIe / M.2 NVMe
- LEDs: status LED and WLAN LEDs
- Button: Reset
- UART: 115200 8n1

## Sources

This profile is based on and modified for this personal fork from:

- Firmware: `chasey-dev/immortalwrt-mt798x-rebase`, branch `25.12`,
  tracked at the latest branch tip for each build. The recorded build SHA is
  resolved from the branch at run time (last known pin
  `0d8b624d6d33f7ba371086734201870839bef5de`). This upstream branch already
  rebases MTK OpenWrt Feeds onto ImmortalWrt `openwrt-25.12`.
  - Device profile: `clx_s20p` in `target/linux/mediatek/image/filogic-ext.mk`
  - DTS: `mt7986a-clx-s20p.dts`
  - The build config was derived from `defconfig/mt7986-ax6000.config` in the
    `25.12` tree (originally chasey-dev's) and trimmed to build only
    S20P. This same config produced a successful build with the upstream
    chasey-dev 25.12 source.
- `Yuzhii0718/bl-mt798x-dhcpd` (git submodule), commit
  `e4cf4dc72d451dc7a86c9508390ad5a2e50743c4`
  - U-Boot board id: `clx_s20`
  - SoC: `mt7986`
  - Version: `SP2`, variant: `default`, failsafe theme: `bootstrap`

This build uses MediaTek proprietary Wi-Fi packages from the
`chasey-dev/immortalwrt-mt798x-rebase` `25.12` downstream source. It is a personal-fork build, not an
official ImmortalWrt or OpenWrt device-support submission. See the upstream
license files before redistributing the result.

## Build outputs

The `25.12` S20P profile produces the downstream eMMC layout images:

- `immortalwrt-mediatek-filogic-clx_s20p-initramfs-kernel.bin`
- `immortalwrt-mediatek-filogic-clx_s20p-squashfs-sysupgrade.bin`

With `build_friendly_uboot` enabled, the bundle also contains:

- `fip-mt7986_clx_s20_SP2-Yuzhii-dhcpd_md5-<hash>.bin`
- `bl2-mt7986_clx_s20_SP2_md5-<hash>.img`

## Installation and upgrades

This is the legacy eMMC downstream layout (the `sysupgrade-tar` format), not
the OpenWrt U-Boot FIT layout. Keep the existing compatible partition layout
and bootloader when using these images.

You can update a working S20P installation using the generated
`*clx_s20p-squashfs-sysupgrade.bin` from the same layout through the existing
Web failsafe/sysupgrade interface. Cross-version updates may require a full
backup and should not preserve incompatible settings.

Back up the eMMC data, `mmcblk0boot0`, the existing FIP area and factory data
before changing a bootloader. The Yuzhii `clx_s20` FIP/BL2 is optional; use
the matching pair only and do not mix it with AGS21 or other models' files.
The normal firmware sysupgrade does not replace the bootloader.
