# Generic x86-64

Personal-fork build profiles for the official ImmortalWrt `x86/64` target.
Shared device and bootloader metadata is in [device.json](device.json).

## Hardware

- Architecture: x86-64 (64-bit PC), built with the native x86-64 target
- Profiles: upstream `generic` profile, covering common wired and virtual NICs
- Boot: GRUB BIOS and GRUB EFI combined images
- Storage: ext4 and squashfs images on a standard PC disk
- Virtualization: boots as a virtual x86-64 machine and can be validated with QEMU

## Supported targets

| Repository | Branch | ImmortalWrt / kernel | Target notes |
| --- | --- | --- | --- |
| `immortalwrt/immortalwrt` | `openwrt-25.12` | 25.12 / Linux 6.12 | [target notes](targets/immortalwrt/immortalwrt/openwrt-25.12/README.md) |

The target uses the upstream `x86/64` generic profile without a source patch.
The regular plugin manifests decide which optional packages are included; the
default build enables the iStoreOS Quickstart module and its required Aurora
theme.

## Bootloader

This device does **not** use the optional Yuzhii `bl-mt798x-dhcpd` U-Boot.
`device.json` sets `uboot.enabled=false`, so the workflow skips that build and
records `uboot_included=false`. The firmware images contain the upstream GRUB
boot chain for BIOS or EFI systems.

These are personal-fork builds, not official ImmortalWrt releases. The
combined images overwrite the target disk when written directly. Use a spare
disk or virtual machine, and keep backups before testing either boot mode.
