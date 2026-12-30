# Bananapi BPI-R3 Mini — padavanonly 24.10 (Linux 6.6)

Personal-fork `padavanonly/immortalwrt-mt798x-mtwifi@openwrt-24.10-6.6` variant for the Bananapi BPI-R3 Mini.

## Sources

- Firmware: `padavanonly/immortalwrt-mt798x-mtwifi`, branch
  `openwrt-24.10-6.6`, commit
  `c377f2a9263b499a6656a290481e19a9824629ea`, Linux 6.6.
- The 24.10 tree already defines the `bananapi_bpi-r3-mini` profile, its DTS
  `mt7986a-bananapi-bpi-r3-mini` and the `u-boot-mt7986_bananapi_bpi-r3-mini-*`
  packages. No source patch is required.
- The firmware configuration was derived from the S20P padavanonly config and
  switched to the `bananapi_bpi-r3-mini` profile. The profile's default
  `kmod-mt7915e`, `kmod-mt7986-firmware` and `mt7986-wo-firmware` packages do
  not exist in this vendor-Wi-Fi tree, so they are removed through
  `CONFIG_TARGET_DEVICE_PACKAGES_...` and replaced by `kmod-mt_wifi`,
  `kmod-warp` and `kmod-conninfra`.
- `airoha-en8811h-firmware` is enabled for the two 2.5GbE PHYs.
- Optional plugin modules are enabled by each module manifest `enable` flag.
- No Yuzhii `bl-mt798x-dhcpd` U-Boot is built (`UBOOT_ENABLED="false"`).

This is a personal-fork build using MediaTek proprietary Wi-Fi packages. It is
not an official ImmortalWrt or OpenWrt device-support submission.

## Expected outputs

- `immortalwrt-24.10-mediatek-filogic-bananapi_bpi-r3-mini-squashfs-sysupgrade.itb`
- `immortalwrt-24.10-mediatek-filogic-bananapi_bpi-r3-mini-initramfs-recovery.itb`
- `immortalwrt-24.10-mediatek-filogic-bananapi_bpi-r3-mini-emmc-gpt.bin`
- `immortalwrt-24.10-mediatek-filogic-bananapi_bpi-r3-mini-emmc-preloader.bin`
- `immortalwrt-24.10-mediatek-filogic-bananapi_bpi-r3-mini-emmc-bl31-uboot.fip`
- `immortalwrt-24.10-mediatek-filogic-bananapi_bpi-r3-mini-snand-factory.bin`
- `immortalwrt-24.10-mediatek-filogic-bananapi_bpi-r3-mini-snand-preloader.bin`
- `immortalwrt-24.10-mediatek-filogic-bananapi_bpi-r3-mini-snand-bl31-uboot.fip`

The build is recorded in `build-info.txt`, `firmware.env` and
`plugins-manifest.json`; `build_friendly_uboot` is ignored for this device.

## Installation warning

The 24.10 and 25.12 variants both use the upstream `bananapi_bpi-r3-mini`
profile, but they are built from different source trees and must be treated as
separate firmware. Before changing the bootloader or partition layout, back up
the eMMC and SPI-NAND, keep the SD-card boot switch recovery path available, and
never mix these images with AGS21 or S20P files. Wi-Fi uses the downstream
vendor driver and should be verified on hardware after flashing.