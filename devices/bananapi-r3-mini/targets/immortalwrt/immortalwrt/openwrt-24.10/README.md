# Bananapi BPI-R3 Mini — ImmortalWrt upstream 24.10 (Linux 6.6)

Personal-fork `immortalwrt/immortalwrt@openwrt-24.10` variant for the Bananapi BPI-R3 Mini, built from
the ImmortalWrt upstream source tree without the MediaTek vendor Wi-Fi stack.

## Sources

- Firmware: `immortalwrt/immortalwrt`, branch `openwrt-24.10`, commit
  `dddb32150f89291c0b68e58dfdf098bfee0691fa`, Linux 6.6.
- The ImmortalWrt upstream tree already defines the `bananapi_bpi-r3-mini` profile, its
  DTS `mt7986a-bananapi-bpi-r3-mini` and the
  `u-boot-mt7986_bananapi_bpi-r3-mini-*` packages. No source patch is required.
- Wi-Fi uses the official in-tree MT76 stack (`kmod-mt7915e`,
  `kmod-mt7986-firmware`, `mt7986-wo-firmware` and the target's `wpad-openssl`),
  not `kmod-mt_wifi`, `kmod-warp`, `kmod-conninfra`, `wifi-dats` or
  `mtwifi-cfg`.
- The profile's other packages are kept: `kmod-hwmon-pwmfan`,
  `kmod-phy-airoha-en8811h`, `kmod-usb3`, `f2fsck`, `mkf2fs`, `automount`, plus
  `airoha-en8811h-firmware` for the two 2.5GbE PHYs.
- Optional plugin modules are controlled by [plugins.yml](plugins.yml) and
  default to the full catalog.
- No Yuzhii `bl-mt798x-dhcpd` U-Boot is built (`UBOOT_ENABLED="false"`); the
  official in-tree preloader/FIP images are bundled instead.

This is a personal-fork build from the ImmortalWrt upstream 24.10 source tree,
not an official ImmortalWrt release or upstream device-support submission.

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

This target and the other BPI-R3 Mini targets share the
upstream `bananapi_bpi-r3-mini` profile and image names, but they are built from
different source trees and have different Wi-Fi stacks. Treat them as separate
firmware and do not mix them with AGS21 or S20P files. Before changing the
bootloader or partition layout, back up the eMMC and SPI-NAND and keep the
SD-card boot switch recovery path available. Verify Wi-Fi behavior on hardware
after flashing.