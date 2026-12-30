# CLX S20P — padavanonly 24.10 (Linux 6.6)

Personal-fork `padavanonly/immortalwrt-mt798x-mtwifi@openwrt-24.10-6.6` variant for the CLX S20P.

## Sources

- Firmware: `padavanonly/immortalwrt-mt798x-mtwifi`, branch
  `openwrt-24.10-6.6`, commit
  `c377f2a9263b499a6656a290481e19a9824629ea`, Linux 6.6.133.
- The 24.10 tree identifies this hardware as the existing `supergateway_s20p`
  profile (vendor `Super Gateway`, model `S20P`). No source patch is required.
- The firmware configuration is derived from padavanonly's
  `defconfig/mt7975-ipailna-high-power_dae.config`, trimmed to the
  `supergateway_s20p` target. Optional plugin modules are enabled by each
  module manifest `enable` flag.
- Friendly U-Boot/ATF: `Yuzhii0718/bl-mt798x-dhcpd` commit
  `e4cf4dc72d451dc7a86c9508390ad5a2e50743c4`, board `clx_s20`, SoC
  `mt7986`, `SP2`, variant `default`, theme `bootstrap`.

This is a personal-fork build using MediaTek proprietary Wi-Fi packages. It
is not an official ImmortalWrt or OpenWrt device-support submission.

## Expected outputs

The `supergateway_s20p` padavanonly profile produces the 24.10
sysupgrade-tar layout:

- `immortalwrt-mediatek-filogic-supergateway_s20p-initramfs-kernel.bin`
- `immortalwrt-mediatek-filogic-supergateway_s20p-squashfs-sysupgrade.bin`

With `build_friendly_uboot` enabled the bundle also contains the Yuzhii
`mt7986_clx_s20_SP2` FIP and matching BL2. The build is recorded in
`build-info.txt`, `firmware.env` and `plugins-manifest.json`.

## Installation warning

The 24.10 source calls this profile `supergateway_s20p`; the 25.12 variant
calls it `clx_s20p`. They are **not interchangeable image layouts**. Before
moving between variants, confirm the installed bootloader and partition
layout, back up the eMMC and boot areas, and keep a recovery path. The
optional Yuzhii FIP/BL2 must match board id `clx_s20` and the intended boot
layout; never mix it with another model's files.
