# Aigo AGS21

Personal-fork `kingflag/immortalwrt@mt798x-25.12` variant for the Aigo AGS21. Device identity is in
[device.json](../../../../device.json), the source pin is in
[repositories/kingflag/immortalwrt.json](../../../../../../repositories/kingflag/immortalwrt.json), and this
variant's firmware configuration is in [firmware.config](firmware.config).

## Hardware

- SoC: MediaTek MT7981B, dual-core Cortex-A53
- RAM: 1 GB DDR4
- Flash: 64 GB eMMC
- Ethernet: 1x Gigabit WAN, 2x Gigabit LAN through MT7531
- Wi-Fi: dual-band Wi-Fi 6 using the MediaTek vendor driver packages from the
  `kingflag/immortalwrt` `mt798x-25.12` source (rebased from chasey-dev)
- LEDs: red status, blue status, green Internet, white Wi-Fi
- Buttons: Reset and Mesh
- UART: 115200 8n1

## Sources

This profile is based on and modified for this personal fork from:

- `kingflag/immortalwrt` branch `mt798x-25.12`, commit
  `f5fe62b9cfb5c42205524b5e3f7708d4be6ce19c` — a rebase of
  `chasey-dev/immortalwrt-mt798x-rebase` branch `25.12`, commit
  `475b0929907b2fbc85420efc7ad4fcf588c8fc57`, onto
  `immortalwrt/immortalwrt` `openwrt-25.12`, commit
  `8ad73ba681cad9344e94cd4ca2093d681fe28471` (provenance and purpose are recorded
  in that branch's root `README.md`)
  - Device profile: `aigo_ags21`
  - DTS: `mt7981b-aigo-ags21`
  - The build config was derived from `defconfig/mt7981-ax3000.config` in the
    `mt798x-25.12` tree (originally chasey-dev's) and trimmed to build only AGS21.
- `Yuzhii0718/bl-mt798x-dhcpd` (git submodule), commit
  `e4cf4dc72d451dc7a86c9508390ad5a2e50743c4`
  - U-Boot board id: `aigo_s21`
  - SoC: `mt7981`
  - Version: `SP2`, variant: `default`, failsafe theme: `bootstrap`

This build uses MediaTek proprietary Wi-Fi packages from the
`kingflag/immortalwrt` `mt798x-25.12` downstream source (rebased from
`chasey-dev/immortalwrt-mt798x-rebase`). It is a personal-fork build, not an
official ImmortalWrt or OpenWrt device-support submission. See the upstream
license files before redistributing the result.

## Build outputs

The `mt798x-25.12` AGS21 profile produces FIT images using the OpenWrt U-Boot
eMMC layout. The build recipe collects:

- `immortalwrt-mediatek-filogic-aigo_ags21-emmc-gpt.bin`
- `immortalwrt-mediatek-filogic-aigo_ags21-initramfs-recovery.itb`
- `immortalwrt-mediatek-filogic-aigo_ags21-squashfs-sysupgrade.itb`

With `build_friendly_uboot` enabled, the bundle also contains the Yuzhii FIP
and BL2, named:

- `fip-mt7981_aigo_s21_SP2-Yuzhii-dhcpd_md5-<hash>.bin`
- `bl2-mt7981_aigo_s21_SP2_md5-<hash>.img`

The in-tree OpenWrt U-Boot files from the `mt798x-25.12` source tree are not
included in this personal bundle; the optional friendly U-Boot is built
separately from the pinned Yuzhii submodule.

## Installation and upgrades

Keep the bootloader and the partition layout matched. Back up the full eMMC
contents, `mmcblk0boot0`, the existing FIP data and factory data before any
bootloader or GPT change.

- If the AGS21 already runs a compatible `bl-mt798x` U-Boot with the matching
  OpenWrt layout, use the generated `*squashfs-sysupgrade.itb` for normal
  system upgrades.
- The first move to the OpenWrt U-Boot layout uses the generated GPT and an
  initramfs recovery boot, then writes the sysupgrade image.
- The Yuzhii FIP is optional and is for users who want its enhanced Web
  failsafe UI. Write FIP and BL2 only to their matching boot areas; never mix
  them with the AGS21 in-tree OpenWrt U-Boot files or another model's files.
- Do not flash these files to a GL-X3000, CLX S20P, or any other model.

After the initial installation, a normal sysupgrade writes the production
system and does not update the bootloader.
