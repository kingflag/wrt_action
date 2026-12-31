# Generic x86-64 - ImmortalWrt upstream 25.12 (Linux 6.12)

Personal-fork `immortalwrt/immortalwrt@openwrt-25.12` variant for generic
x86-64 PCs and virtual machines, built from the official ImmortalWrt source
tree.

## Sources

- Firmware: `immortalwrt/immortalwrt`, branch `openwrt-25.12`, commit
  `8ad73ba681cad9344e94cd4ca2093d681fe28471`, Linux 6.12.
- The upstream tree already defines the `x86/64` target and `generic` profile.
  No `support.patch` is required.
- The image configuration enables GRUB BIOS and GRUB EFI combined images for
  both ext4 and squashfs, with gzip compression. Kernel partition: 32 MiB;
  root filesystem partition: 256 MiB.
- Optional plugin modules are enabled by each module manifest `enable` flag.
  The default configuration enables `istore-quickstart`; its required
  `aurora` theme is included transitively. Quickstart's pinned upstream
  Makefile explicitly supports `x86_64`.
- No Yuzhii `bl-mt798x-dhcpd` U-Boot is built (`UBOOT_ENABLED="false"`); it is
  not applicable to x86-64. The images use the upstream GRUB boot chain.

This is a personal-fork build from the ImmortalWrt upstream 25.12 source tree,
not an official ImmortalWrt release.

## Expected outputs

- `immortalwrt-x86-64-generic-squashfs-combined-efi.img.gz`
- `immortalwrt-x86-64-generic-ext4-combined-efi.img.gz`
- `immortalwrt-x86-64-generic-squashfs-combined.img.gz`
- `immortalwrt-x86-64-generic-ext4-combined.img.gz`
- `immortalwrt-x86-64-generic-kernel.bin`

The build is recorded in `build-info.txt`, `firmware.env` and
`plugins-manifest.json`. The `build_friendly_uboot` input is ignored for this
device. Outputs are under `bin/targets/x86/64` in the source tree.

## Installation and test notes

- Use the `combined-efi` image for an EFI/UEFI machine and the `combined`
  image for legacy BIOS boot.
- The combined images contain a disk layout and overwrite the target disk when
  written directly. Use a spare disk or virtual machine and keep backups.
- For QEMU, use a 64-bit x86 machine, the `generic` image and a serial console
  to inspect the complete boot flow. A virtual machine test checks kernel,
  image layout, networking drivers and userspace, but is not a substitute for
  testing the intended physical machine's firmware and peripherals.
