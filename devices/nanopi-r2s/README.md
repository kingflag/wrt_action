# FriendlyARM NanoPi R2S

Personal-fork build profiles for the FriendlyARM NanoPi R2S. Shared hardware
and boot metadata is in [device.json](device.json).

## Hardware

- SoC: Rockchip RK3328, quad-core Cortex-A53
- RAM: 1 GB DDR4
- Storage: microSD card
- Ethernet: 2x Gigabit Ethernet; one port is provided by an RTL8153 USB 3.0 adapter
- USB: 1x USB 3.0 Type-A host, USB-C power input
- Wi-Fi: none
- UART: 1500000 8n1 at the board debug pads

## Supported targets

| Repository | Branch | ImmortalWrt / kernel | Target notes |
| --- | --- | --- | --- |
| `immortalwrt/immortalwrt` | `openwrt-25.12` | 25.12 / Linux 6.12 | [target notes](targets/immortalwrt/immortalwrt/openwrt-25.12/README.md) |
| `immortalwrt/immortalwrt` | `openwrt-24.10` | 24.10 / Linux 6.6 | [target notes](targets/immortalwrt/immortalwrt/openwrt-24.10/README.md) |

Both branches already define the upstream profile `friendlyarm_nanopi-r2s`, the
RK3328 DTS and its in-tree U-Boot/Rockchip boot-chain recipe. The R2S itself
needs no DTS or profile patch. The 24.10 target carries a small `support.patch`
that removes an unrelated RK3566 overclock recipe broken against the pinned
kernel's DTS; it does not modify the R2S device tree.

The R2S build uses a 512 MB squashfs rootfs partition. Ext4 rootfs generation
is disabled because the full optional-plugin set does not fit the upstream
default partition and a separate ext4 image is not part of this bundle.

## Boot and installation

The resulting `squashfs-sysupgrade.img.gz` is a complete microSD image for this
device. It contains the Rockchip miniloader, U-Boot and firmware. The optional
Yuzhii `bl-mt798x-dhcpd` U-Boot is MT798x-specific and is not used.

This profile is built from the official ImmortalWrt upstream source tree with
upstream Linux and drivers. It is a personal-fork build, not an official
ImmortalWrt or OpenWrt release. Write the image to microSD and verify hardware
operation before relying on it. Do not flash it to another FriendlyARM model,
an MT798x router, NOR/NAND flash or eMMC.
