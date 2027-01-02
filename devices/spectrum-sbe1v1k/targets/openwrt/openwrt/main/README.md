# Spectrum SBE1V1K - OpenWrt main (Linux 6.18)

Personal-fork OpenWrt snapshot target for the Spectrum SBE1V1K, built from the
OpenWrt upstream main branch without vendor Wi-Fi packages.

## Sources

- Firmware: `openwrt/openwrt`, branch `main`, pinned commit
  `32f1b8d1de08670685d1721e56918fa449bb53b4`, Linux 6.18.
- The upstream tree already defines the `askey_sbe1v1k` profile on
  `qualcommbe/ipq95xx`, its `ipq9570-sbe1v1k.dts`, MAC/calibration extraction,
  board data and the `ath12k`-based Wi-Fi packages. No `support.patch` is
  required.
- This is a snapshot branch, not a stable OpenWrt release. The target metadata
  records `SNAPSHOT` as its firmware version, and the release tag uses that
  value.
- The upstream device profile provides `kmod-ath12k`,
  `ath12k-firmware-qcn9274`, `ipq-wifi-askey_sbe1v1k`,
  `kmod-phy-realtek`, `rtl826x-firmware`, `kmod-hwmon-pwmfan`,
  `kmod-leds-pwm`, `f2fsck` and `mkf2fs`.
- LuCI, the Simplified Chinese base translation, `openssh-sftp-server` and
  `nano` are added. The current default-enabled iStore Quickstart module does
  not declare OpenWrt `SNAPSHOT` or `qualcommbe/ipq95xx` compatibility, so the
  plugin planner skips it; its required `aurora` theme is then not pulled in.
  Inspect `plugins-manifest.json` for the recorded reason.
- No Yuzhii `bl-mt798x-dhcpd` U-Boot is built (`UBOOT_ENABLED="false"`). The
  device keeps its stock U-Boot and uses the in-tree eMMC images.

This is a personal-fork build from the OpenWrt main source tree, not an
official OpenWrt release or upstream device-support submission.

## Expected outputs

- `openwrt-qualcommbe-ipq95xx-askey_sbe1v1k-squashfs-factory.bin`
- `openwrt-qualcommbe-ipq95xx-askey_sbe1v1k-squashfs-sysupgrade.bin`
- `openwrt-qualcommbe-ipq95xx-askey_sbe1v1k-initramfs-uImage.itb`

The build is recorded in `build-info.txt`, `firmware.env` and
`plugins-manifest.json`; `build_friendly_uboot` is ignored for this device.
Outputs are under `bin/targets/qualcommbe/ipq95xx` in the source tree.

## Installation and test notes

- The first OpenWrt installation is not a stock web-UI flash. Upstream's
  instructions require opening the chassis, a 3.3V serial console, shorting the
  eMMC clock during boot to enter U-Boot, booting the initramfs over TFTP and
  then installing the sysupgrade image. That procedure can damage the
  bootloader; keep a complete eMMC backup and follow the upstream references.
- The factory and sysupgrade images in this bundle do not eliminate the
  initial-install requirement. The initramfs is the image used for the
  bootstrap boot in the upstream procedure.
- Wi-Fi uses the upstream `ath12k` stack. The platform has a known open
  multi-radio numbering bug (OpenWrt issue #24370): radio indices can change
  between boots and may need to be checked or corrected in
  `/etc/config/wireless`. 6 GHz operation depends on the regulatory domain.
- OpenWrt's current target uses three 4x4 radios on the physical device; the
  upstream profile covers the Spectrum SBE1V1K, Askey RTQ7300T, and the
  Spectrum/Askey EBE1V1K aliases. Do not flash an image built for another
  Qualcomm target.

Upstream references:

- [OpenWrt support PR #21586](https://github.com/openwrt/openwrt/pull/21586)
- [Multi-radio ordering issue #24370](https://github.com/openwrt/openwrt/issues/24370)
- [OpenWrt target Makefile](https://github.com/openwrt/openwrt/blob/main/target/linux/qualcommbe/Makefile)
