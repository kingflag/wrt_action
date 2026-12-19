# wrt_action

在 GitHub Actions 上编译 `kingflag/immortalwrt` 的 **Aigo AGS21**（MT7981B / 1GB DDR4 / 64GB eMMC）ImmortalWrt 固件。

工作流使用免费 Runner 和 ImmortalWrt 树内的 OpenWrt U-Boot 支持：

- 源码：`kingflag/immortalwrt`，默认分支 `ags21-support`
- 目标：`mediatek/filogic` → `aigo_ags21`
- 不使用 `bl-mt798x` 或其它第三方 U-Boot

## 触发编译

1. 打开仓库的 **Actions** 页面，选择 **Build ImmortalWrt Aigo AGS21**。
2. 点击 **Run workflow**，`source_ref` 默认是 `ags21-support`，也可以填 `kingflag/immortalwrt` 中的其它分支或标签。
3. 等待编译完成后，在该次运行页面底部下载 Artifact：`immortalwrt-ags21-<run_number>`。

向 `main` 推送对工作流或 [configs/aigo_ags21.config](configs/aigo_ags21.config) 的修改也会自动触发编译。

## 构建产物

Artifact 中会包含：

- `*aigo_ags21-emmc-gpt.bin`：首次安装写入的 GPT 分区表
- `*aigo_ags21-emmc-preloader.bin`：首次安装写入 eMMC boot0 的 BL2 preloader
- `*aigo_ags21-emmc-bl31-uboot.fip`：首次安装写入 FIP 的 OpenWrt U-Boot
- `*aigo_ags21-initramfs-recovery.itb`：TFTP 恢复/首次启动用的 initramfs
- `*aigo_ags21-squashfs-sysupgrade.itb`：日常 sysupgrade 固件
- `SHA256SUMS`、`build.config` 等校验和配置文件

首次安装需要按 `kingflag/immortalwrt` 仓库中 `ags21-support` 的 AGS21 提交说明写入 GPT、preloader 和 FIP；安装完成后，日常升级只需要在 LuCI 或系统中刷 `*squashfs-sysupgrade.itb`，不会自动改写 U-Boot。

## 修改编译内容

编辑 [configs/aigo_ags21.config](configs/aigo_ags21.config)，例如增加：

```text
CONFIG_PACKAGE_luci-i18n-base-zh-cn=y
```

工作流会用 `make defconfig` 补齐依赖并校验目标设备、initramfs、LuCI 和 `u-boot-mt7981_aigo_ags21` 均已启用。
