# AGS21 — padavanonly 24.10 (Linux 6.6)

Personal-fork `padavanonly/immortalwrt-mt798x-mtwifi@openwrt-24.10-6.6` variant for the Aigo AGS21.

## Sources

- Firmware: `padavanonly/immortalwrt-mt798x-mtwifi`, branch
  `openwrt-24.10-6.6`, commit
  `c377f2a9263b499a6656a290481e19a9824629ea`, Linux 6.6.133.
- The 24.10 tree does not define AGS21 itself. This variant applies
  [support.patch](support.patch) before building to add the AGS21 DTS,
  `aigo_ags21` image profile, board network map, eMMC upgrade handling and
  U-Boot environment handling.
- The device integration is adapted from the
  `kingflag/Actions-OpenWrt-MT798X` `24.10/aigo-ags21` recipe; its DTS credits
  dailook / `kiddin9/Kwrt`. The patch is reviewed and stored in this repository
  rather than running that repository's DIY scripts.
- The firmware configuration is derived from padavanonly's
  `defconfig/mt7981-ax3000_dae.config`, trimmed to the AGS21 target. Optional
  plugin modules are enabled by each module manifest `enable` flag.
- Friendly U-Boot/ATF: `Yuzhii0718/bl-mt798x-dhcpd` commit
  `e4cf4dc72d451dc7a86c9508390ad5a2e50743c4`, board `aigo_s21`, SoC
  `mt7981`, `SP2`, variant `default`, theme `bootstrap`.

This is a personal-fork build using MediaTek proprietary Wi-Fi packages. It
is not an official ImmortalWrt or OpenWrt device-support submission.

## Expected outputs

The `aigo_ags21` padavanonly profile produces the 24.10 sysupgrade-tar layout:

- `immortalwrt-mediatek-filogic-aigo_ags21-initramfs-kernel.bin`
- `immortalwrt-mediatek-filogic-aigo_ags21-squashfs-sysupgrade.bin`

With `build_friendly_uboot` enabled the bundle also contains the Yuzhii
`mt7981_aigo_s21_SP2` FIP and matching BL2. The build is recorded in
`build-info.txt`, `firmware.env` and `plugins-manifest.json`.

## Installation warning

This variant uses the padavanonly 24.10 image format and is **not
interchangeable** with the `chasey-dev/immortalwrt-mt798x-rebase@25.12` GPT/FIT layout. Before moving
between variants, confirm the installed bootloader and partition layout,
back up the eMMC and boot areas, and keep a recovery path. The optional
Yuzhii FIP/BL2 must match the board id and the intended boot layout; never
mix it with the 25.12 in-tree OpenWrt U-Boot artifacts.
