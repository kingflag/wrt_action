# Bananapi BPI-R3 Mini — chasey 25.12 (Linux 6.12)

Personal-fork `kingflag/immortalwrt@mt798x-25.12` variant for the Bananapi BPI-R3 Mini. Device
identity is in [device.json](../../../../device.json), the source pin is in
[repositories/kingflag/immortalwrt.json](../../../../../../repositories/kingflag/immortalwrt.json), and this
variant's firmware configuration is in [firmware.config](firmware.config).

## Sources

- Firmware: `kingflag/immortalwrt`, branch `mt798x-25.12`, commit
  `f5fe62b9cfb5c42205524b5e3f7708d4be6ce19c` (Linux 6.12) — a rebase of
  `chasey-dev/immortalwrt-mt798x-rebase` branch `25.12`, commit
  `475b0929907b2fbc85420efc7ad4fcf588c8fc57`, onto
  `immortalwrt/immortalwrt` `openwrt-25.12`, commit
  `8ad73ba681cad9344e94cd4ca2093d681fe28471` (provenance and purpose are recorded
  in that branch's root `README.md`).
- Device profile: `bananapi_bpi-r3-mini` in
  `target/linux/mediatek/image/filogic.mk`, DTS
  `mt7986a-bananapi-bpi-r3-mini`. No source patch is required.
- The build config was derived from the S20P config in `mt798x-25.12` (itself
  based on `defconfig/mt7986-ax6000.config`, originally from chasey-dev) and
  switched to the `bananapi_bpi-r3-mini` profile. It keeps the MediaTek vendor
  Wi-Fi packages (`kmod-mt_wifi`, `kmod-warp`, `kmod-conninfra`) used by this
  source tree.
- In-tree U-Boot packages are enabled so the profile's preloader/FIP/GPT
  artifacts can be produced:
  `u-boot-mt7986_bananapi_bpi-r3-mini-emmc` and
  `u-boot-mt7986_bananapi_bpi-r3-mini-snand`.
- `airoha-en8811h-firmware` is enabled for the two 2.5GbE PHYs.
- No Yuzhii `bl-mt798x-dhcpd` U-Boot is built (`UBOOT_ENABLED="false"`).

## Expected outputs

The `bananapi_bpi-r3-mini` `mt798x-25.12` profile produces:

- `immortalwrt-25.12-mediatek-filogic-bananapi_bpi-r3-mini-squashfs-sysupgrade.itb`
- `immortalwrt-25.12-mediatek-filogic-bananapi_bpi-r3-mini-initramfs-recovery.itb`
- `immortalwrt-25.12-mediatek-filogic-bananapi_bpi-r3-mini-emmc-gpt.bin`
- `immortalwrt-25.12-mediatek-filogic-bananapi_bpi-r3-mini-emmc-preloader.bin`
- `immortalwrt-25.12-mediatek-filogic-bananapi_bpi-r3-mini-emmc-bl31-uboot.fip`
- `immortalwrt-25.12-mediatek-filogic-bananapi_bpi-r3-mini-snand-factory.bin`
- `immortalwrt-25.12-mediatek-filogic-bananapi_bpi-r3-mini-snand-preloader.bin`
- `immortalwrt-25.12-mediatek-filogic-bananapi_bpi-r3-mini-snand-bl31-uboot.fip`

`build_friendly_uboot` has no effect for this device; the run log notes that the
Yuzhii U-Boot was skipped.

## Installation and upgrades

The BPI-R3 Mini boots from eMMC, SPI-NAND or SD card (boot switch). The
`squashfs-sysupgrade.itb` is the normal sysupgrade image for an installed
OpenWrt/ImmortalWrt layout on eMMC or SPI-NAND; `snand-factory.bin` is the
initial SPI-NAND factory image. The `emmc-*` and `snand-*` preloader/FIP files
are the upstream boot chain and must match the variant selected here.

Wi-Fi, the 2.5GbE PHYs and the fan/LEDs should be checked on hardware after the
first flash; the vendor Wi-Fi driver stack comes from the downstream source and
has not been validated on this board in this repository. Back up the existing
eMMC/SPI-NAND contents before changing the bootloader or partition layout.