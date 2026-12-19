# CLX S20P

Router profile for the shared
[wrt_action build workflow](https://github.com/kingflag/wrt_action/blob/main/README.md).

## Hardware

- SoC: MediaTek MT7986A (Filogic 830), quad-core Cortex-A53
- RAM: 2 GB DDR4
- Flash: 128 GB eMMC (HS400)
- Ethernet: 5x 1GbE LAN, 1x 2.5GbE LAN, and 1x 2.5GbE WAN through an
  MT7531 switch and Realtek 2.5G PHYs
- Wi-Fi: MediaTek Filogic 830 dual-band Wi-Fi 6 through the open-source mt76
  driver (`kmod-mt7915e` and `kmod-mt7986-firmware`)
- Expansion: USB 3.0 and PCIe / M.2 NVMe
- LEDs: blue status, blue 2.4 GHz WLAN, and blue 5 GHz WLAN
- Button: Reset
- UART: 115200 8n1

## Build profile

| Item | Value |
| --- | --- |
| Router id / branch | `clx-s20p` |
| ImmortalWrt source | `kingflag/immortalwrt` branch `s20p-support` |
| Official base | `immortalwrt/immortalwrt` `master` at `78eb1c4aeb2` |
| Build config | [configs/clx_s20p.config](configs/clx_s20p.config) |
| Bootloader | OpenWrt U-Boot from the in-tree `uboot-mediatek` target `mt7986_clx_s20p` |

The image uses the OpenWrt U-Boot eMMC layout and includes LuCI. The S20P
board DTS, U-Boot board support, default environment, GPT, BL2 preloader, and
BL31+U-Boot FIP are all built from the same ImmortalWrt source branch. No
third-party bootloader such as `bl-mt798x` and no MediaTek closed-source Wi-Fi
driver is required.

This is a new port. It builds from the official ImmortalWrt `master` tree, but
it still needs validation on physical S20P hardware before being sent upstream.

## Building

In **Actions**, select **Build Router Firmware**, click **Run workflow**, and
use `clx-s20p` as the `router`. Leave `source_ref` empty to build
`s20p-support`, or fill it to test another ImmortalWrt branch or tag.

The artifact is named `immortalwrt-clx-s20p-<run_number>` and contains:

- `*clx_s20p-gpt.bin`: GPT partition table for the first installation
- `*clx_s20p-preloader.bin`: BL2 preloader written to eMMC boot0
- `*clx_s20p-bl31-uboot.fip`: OpenWrt U-Boot written to the FIP area
- `*clx_s20p-initramfs-recovery.itb`: TFTP recovery and first-boot image
- `*clx_s20p-squashfs-sysupgrade.itb`: normal sysupgrade image
- `build.config`, `build-info.txt`, router profile files, and `SHA256SUMS`

A successful build also creates a GitHub Release with the same files. Its tag
has the form `clx-s20p-<source-ref>-<YYYYMMDD-HHMM>-r<run_number>`.

## First installation

The stock eMMC layout and stock boot chain are not compatible with this image.
Installing the OpenWrt U-Boot layout is a one-time manual migration. Back up
the original eMMC contents first, including boot0, FIP, and factory data.
Never flash bootloaders from another router model, including AGS21 or
GL-X3000.

1. Copy the generated GPT, preloader, and FIP files to `/tmp` on the router.
2. From a root shell on the stock firmware, write the OpenWrt U-Boot layout:

   ```sh
   GPT=/tmp/immortalwrt-mediatek-filogic-clx_s20p-gpt.bin
   BL2=/tmp/immortalwrt-mediatek-filogic-clx_s20p-preloader.bin
   FIP=/tmp/immortalwrt-mediatek-filogic-clx_s20p-bl31-uboot.fip

   dd if="$GPT" of=/dev/mmcblk0 bs=512 seek=0 count=34 conv=fsync

   echo 0 > /sys/block/mmcblk0boot0/force_ro
   dd if=/dev/zero of=/dev/mmcblk0boot0 bs=512 count=8192 conv=fsync
   dd if="$BL2" of=/dev/mmcblk0boot0 bs=512 conv=fsync

   dd if=/dev/zero of=/dev/mmcblk0 bs=512 seek=13312 count=8192 conv=fsync
   dd if="$FIP" of=/dev/mmcblk0 bs=512 seek=13312 conv=fsync
   sync
   ```

   If the stock firmware does not provide a root shell, use UART recovery for
   this initial step. Writing the GPT destroys the stock partition table, so
   do not continue without a full backup and a recovery method.

3. Power off the router. On the PC, set a static address of `192.168.1.254/24`
   with gateway `192.168.1.1`, and serve
   `immortalwrt-mediatek-filogic-clx_s20p-initramfs-recovery.itb` from a TFTP
   server.
4. Power on the router. The U-Boot default environment uses `192.168.1.1` as
   the router address and `192.168.1.254` as the TFTP server address. If the
   recovery image is not fetched automatically, open the U-Boot bootmenu and
   choose **Boot system via TFTP**.
5. Once the initramfs system has booted, flash
   `immortalwrt-mediatek-filogic-clx_s20p-squashfs-sysupgrade.itb` with
   `sysupgrade` or LuCI.

## Upgrading

Later upgrades only need the new `*squashfs-sysupgrade.itb` image from the
same router profile. Normal `sysupgrade` writes the `production` partition and
does not rewrite the GPT, BL2 preloader, FIP/U-Boot, or `ubootenv`.

U-Boot is not write-once, but updating it is a separate manual operation. If a
future change requires a new bootloader, write the matching preloader and FIP
from that build explicitly; do not expect a regular firmware sysupgrade to
replace them.
