# Aigo AGS21

Router profile for the shared
[wrt_action build workflow](https://github.com/kingflag/wrt_action/blob/main/README.md).

## Hardware

- SoC: MediaTek MT7981B, dual-core Cortex-A53 at 1.3 GHz
- RAM: 1 GB DDR4
- Flash: 64 GB eMMC
- Ethernet: 1x Gigabit WAN and 2x Gigabit LAN through an MT7531 switch
- Wi-Fi: MediaTek MT7976, dual-band Wi-Fi 6
- LEDs: red status, blue status, green Internet, white Wi-Fi
- Buttons: Reset and Mesh
- UART: 115200 8n1

## Build profile

| Item | Value |
| --- | --- |
| Router id / branch | `aigo-ags21` |
| ImmortalWrt source | `kingflag/immortalwrt` branch `ags21-support` |
| Build config | [configs/aigo_ags21.config](configs/aigo_ags21.config) |
| Bootloader | OpenWrt U-Boot from the in-tree `uboot-mediatek` target `mt7981_aigo_ags21` |

The image uses the OpenWrt U-Boot layout and includes LuCI. The U-Boot board
support, default environment, BL2 preloader, and FIP are built from the same
ImmortalWrt source branch. No third-party bootloader such as `bl-mt798x` is
required.

## Building

In **Actions**, select **Build Router Firmware**, click **Run workflow**, and
use `aigo-ags21` as the `router`. Leave `source_ref` empty to build
`ags21-support`, or fill it to test another ImmortalWrt branch or tag.

The artifact is named `immortalwrt-aigo-ags21-<run_number>` and contains:

- `*aigo_ags21-emmc-gpt.bin`: GPT partition table for the first installation
- `*aigo_ags21-emmc-preloader.bin`: BL2 preloader written to eMMC boot0
- `*aigo_ags21-emmc-bl31-uboot.fip`: OpenWrt U-Boot written to the FIP area
- `*aigo_ags21-initramfs-recovery.itb`: TFTP recovery and first-boot image
- `*aigo_ags21-squashfs-sysupgrade.itb`: normal sysupgrade image
- `build.config`, `build-info.txt`, router profile files, and `SHA256SUMS`

A successful build also creates a GitHub Release in this repository with the
same files. Its tag has the form
`aigo-ags21-<source-ref>-<YYYYMMDD-HHMM>-r<run_number>`. Releases can be
downloaded directly from the repository's **Releases** page without signing in
to GitHub.

## First installation

The stock eMMC layout and stock boot chain are not compatible with this image.
Installing the OpenWrt U-Boot layout is a one-time manual migration. Back up
the original eMMC contents first, including boot0, FIP, and factory data.
Never flash bootloaders from another router model.

1. Copy the generated GPT, preloader, and FIP files to `/tmp` on the router.
2. From a root shell on the stock firmware, write the OpenWrt U-Boot layout:

   ```sh
   GPT=/tmp/immortalwrt-mediatek-filogic-aigo_ags21-emmc-gpt.bin
   BL2=/tmp/immortalwrt-mediatek-filogic-aigo_ags21-emmc-preloader.bin
   FIP=/tmp/immortalwrt-mediatek-filogic-aigo_ags21-emmc-bl31-uboot.fip

   dd if="$GPT" of=/dev/mmcblk0 bs=512 seek=0 count=34 conv=fsync

   echo 0 > /sys/block/mmcblk0boot0/force_ro
   dd if=/dev/zero of=/dev/mmcblk0boot0 bs=512 count=8192 conv=fsync
   dd if="$BL2" of=/dev/mmcblk0boot0 bs=512 conv=fsync

   dd if=/dev/zero of=/dev/mmcblk0 bs=512 seek=13312 count=8192 conv=fsync
   dd if="$FIP" of=/dev/mmcblk0 bs=512 seek=13312 conv=fsync
   sync
   ```

   If the stock firmware does not provide a root shell, use UART recovery for
   this initial step.

3. Power off the router. On the PC, set a static address of `192.168.1.254/24`
   with gateway `192.168.1.1`, and serve
   `immortalwrt-mediatek-filogic-aigo_ags21-initramfs-recovery.itb` from a TFTP
   server.
4. Power on the router. The U-Boot default environment uses `192.168.1.1` as
   the router address and `192.168.1.254` as the TFTP server address, and boots
   the recovery image over TFTP.
5. Once the initramfs system has booted, flash
   `immortalwrt-mediatek-filogic-aigo_ags21-squashfs-sysupgrade.itb` with
   `sysupgrade` or LuCI.

## Upgrading

Later upgrades only need the new `*squashfs-sysupgrade.itb` image from the
same router profile. Normal `sysupgrade` writes the `production` partition and
does not rewrite the GPT, BL2 preloader, FIP/U-Boot, or `ubootenv`.

U-Boot is not write-once, but updating it is a separate manual operation. If a
future change requires a new bootloader, write the matching preloader and FIP
from that build explicitly; do not expect a regular firmware sysupgrade to
replace them.
