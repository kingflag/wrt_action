# wrt_action

A small personal GitHub Actions build repository for MediaTek MT798x, Rockchip
and Qualcomm IPQ routers.
Builds are selected as canonical source tuples:

```text
repository → branch → device → plugins → runner
```

The source catalog is authoritative. `official` is not used as a source name:
`immortalwrt/immortalwrt` is the official ImmortalWrt upstream, and
`openwrt/openwrt` is the upstream OpenWrt project.

## Supported targets

| Repository | Branch | Devices | Kernel |
| --- | --- | --- | --- |
| `openwrt/openwrt` | `main` | Spectrum SBE1V1K | Linux 6.18 |
| `immortalwrt/immortalwrt` | `openwrt-25.12` | BPI-R3 Mini, NanoPi R2S | Linux 6.12 |
| `immortalwrt/immortalwrt` | `openwrt-24.10` | BPI-R3 Mini, NanoPi R2S | Linux 6.6 |
| `chasey-dev/immortalwrt-mt798x-rebase` | `25.12` | AGS21, S20P, BPI-R3 Mini | Linux 6.12 |
| `padavanonly/immortalwrt-mt798x-mtwifi` | `openwrt-24.10-6.6` | AGS21, S20P, BPI-R3 Mini | Linux 6.6 |

`openwrt/openwrt@main` is a pinned OpenWrt snapshot and currently targets the
Spectrum SBE1V1K (Askey RTQ7300T) with the upstream `ath12k` Wi-Fi 7 stack.
Its target metadata and release tags use the literal firmware version
`SNAPSHOT`.

The two `immortalwrt/immortalwrt` branches use upstream Linux, device profiles
and boot-chain packages. BPI-R3 Mini uses the in-tree mainline MT76 Wi-Fi
stack; NanoPi R2S is a Rockchip RK3328 wired router. The `chasey-dev/immortalwrt-mt798x-rebase` and
`padavanonly` trees are downstream MediaTek vendor-Wi-Fi sources.

`python3 -m tools.build_catalog.cli list` prints the same catalog in
`repository → branch → devices` form.

## Repository layout

```text
repositories/<owner>/<repo>.json          Repository identity, branches and pinned commits
devices/<device>/
  device.json                             Shared device and U-Boot metadata
  README.md                               Hardware and supported-target index
  targets/<owner>/<repo>/<branch>/
    firmware.config                       Device config for this repository/branch
    required-config.txt                   Symbols verified after make defconfig
    required-artifacts.txt                Images required in this target's bundle
    output-subdir.txt                     Relative bin/targets output directory
    README.md                             Source, output and installation notes
    support.patch                         Optional device-source integration patch
plugins/modules/<id>/module.json          Declarative optional plugin modules
plugins/README.md                         Module catalog and compatibility contract
tools/build_catalog/                      Target catalog loader, validation and CLI
tools/plugin_builder/                     Planner, config overlay, pinned-source installer
tests/                                    Unit, layout and workflow-contract tests
third_party/bl-mt798x-dhcpd/              Pinned Git submodule (Yuzhii U-Boot/ATF)
```

A target exists only when its directory exists below
`devices/<device>/targets/<owner>/<repo>/<branch>/`. Branch definitions live in
the repository manifest, and every target is validated against those
definitions.

## Building

1. Open the repository's **Actions** tab and select **Build Firmware**.
2. Choose `repository`, then `branch`, then `device`. Repository and branch
   names are the actual GitHub coordinates. Branch names are not unique across
   repositories, so the validator always checks the full tuple.
3. Plugin inclusion is configured by each `plugins/modules/<id>/module.json`
   through `"enable": true/false`. The workflow has no plugin selection input.
4. Choose `runner`: `github-hosted` (default, GitHub-hosted Ubuntu 24.04) or
   `self-hosted` (dedicated WSL2 runner).
5. Keep `build_friendly_uboot` enabled if the device supports Yuzhii
   `bl-mt798x-dhcpd` U-Boot. BPI-R3 Mini and Spectrum SBE1V1K set
   `uboot.enabled=false` and always use their in-tree boot-chain images.
6. Wait for the run to finish, or use the firmware Release created at the end.

GitHub's `workflow_dispatch` form uses static choice lists and cannot refresh
one dropdown after another is selected. The form therefore displays all known
repositories, branches and devices, and a fast first step validates the
combination before any checkout or build work. For example,
`chasey-dev/immortalwrt-mt798x-rebase` plus `openwrt-25.12` fails immediately and reports the
branch's available choices. This keeps the event on GitHub-hosted or
self-hosted runners without a custom front end.

The old flat input names are mapped as follows:

| Legacy option | Canonical target |
| --- | --- |
| `official-24.10` | `immortalwrt/immortalwrt@openwrt-24.10` |
| `official-25.12` | `immortalwrt/immortalwrt@openwrt-25.12` |
| `chasey-25.12` | `chasey-dev/immortalwrt-mt798x-rebase@25.12` |
| `padavanonly-24.10` | `padavanonly/immortalwrt-mt798x-mtwifi@openwrt-24.10-6.6` |

## Runner selection and caches

The `runner` input selects the job's `runs-on` target:

| `runner` | Actual runner | Setup | Build jobs |
| --- | --- | --- | ---: |
| `github-hosted` (default) | GitHub-hosted `ubuntu-24.04` runner | Clean workspace and install dependencies automatically | 4 |
| `self-hosted` | Dedicated WSL2 Ubuntu 24.04 runner (`self-hosted` label) | Verify preinstalled tools; no sudo | 4 |

The self-hosted runner user does not need sudo. Its preinstalled tools include
the OpenWrt/ImmortalWrt build dependencies, `gcc-aarch64-linux-gnu`,
`qemu-aarch64-static`, `python3-yaml`, `gh`, `git` and `make`.
Both runner types use four parallel build jobs: the 23 GiB WSL VM reached
22.3 GiB peak memory with eight jobs during a full downstream-plugin link.
Reducing to four trades some compile time for avoiding memory-pressure kills.

The persistent cache is outside the checked-out repository and is keyed by the
canonical target coordinates:

```text
$RUNNER_WORKSPACE/wrt_action-build-cache/<device>/<owner>/<repo>/<branch>/
  openwrt/          source + dl/ + build_dir/ + staging_dir/
  uboot-dist/       freshly built Yuzhii FIP/BL2, if enabled
```

Same target and resolved commit reuses downloads, host tools and compiled
packages. If a pinned commit changes, or a `track_latest` branch moves, the
incompatible source/build tree is recreated for the new commit. Pinned branches
record their full commit SHA in the repository manifest. A `track_latest`
branch is resolved at build time and the actual commit is recorded in the
build metadata. A GitHub-hosted job starts with an empty ephemeral cache each
run.

Release publication uses the repository Actions secret `RELEASE_TOKEN` when
it authenticates successfully, falling back to the workflow `github.token`
otherwise. The dedicated token is needed because long self-hosted runs
occasionally received HTTP 403 from the Release API even though the job log
reported `Contents: write`. The secret is only passed to the final `Create
GitHub release` step. The current OAuth token is time-limited; refresh the
secret before it expires if the dedicated-token behavior is needed again.

## Optional plugins and compatibility

Each target has its own default module list. Optional third-party source trees
are pinned in `plugins/modules/<id>/module.json` and fetched only when selected.

After feeds are installed, the planner reads the Go toolchains offered by
`feeds/packages/lang/golang`. A module declaring `minimum_go` that cannot be
satisfied produces a warning and is omitted together with its dependents;
other compatible plugins still build. Currently `openlist2` contains OpenList
v4.2.10 and declares Go >= 1.26.4:

- `immortalwrt/immortalwrt@openwrt-25.12` offers a suitable Go and includes it
- `immortalwrt/immortalwrt@openwrt-24.10` offers only Go 1.23.12, so it warns,
  skips `openlist2`, and packs the remaining compatible plugins

Skipped modules are recorded in `plugins-manifest.json` and
`build-info.txt`. See [plugins/README.md](plugins/README.md) for the module
contract and full catalog.

## Output bundle

Artifacts are named `wrt_action-<device>-<run_number>`. Releases use
`<device>-<firmware_version>-<YYYYMMDD-HHMM>-r<run_number>`.

The bundle contains the required firmware images from the target's
`required-artifacts.txt`, optional Yuzhii FIP/BL2 when applicable, and:

- `build-info.txt`: target ID and source repository, device, pinned commits,
  U-Boot settings, included/skipped plugin IDs, build time, workflow run and
  release tag
- `firmware.env`: source version and pinned branch/commit metadata
- `repository.json` and `device.json`: source definitions used for the build
- `firmware.config`: exact configuration after `make defconfig`
- `plugins-manifest.json`: included modules, configuration, pinned source
  ownership and any skipped modules/reasons
- `device-plugin-defaults.yml`, `DEVICE_README.md`, `FIRMWARE_README.md`
- `firmware-profiles.json` and `firmware-upstream-sha256sums` when available
- `SHA256SUMS`: SHA-256 checksums for bundle members

Do not mix images from different targets or source lines even when their
upstream profile names match. Read the device and target notes before flashing.

## Upstream provenance

This configuration is based on and modified for this build from these projects:

1. **[immortalwrt/immortalwrt](https://github.com/immortalwrt/immortalwrt)** —
   branches `openwrt-25.12` (pinned at `8ad73ba681cad9344e94cd4ca2093d681fe28471`)
   and `openwrt-24.10` (pinned at `dddb32150f89291c0b68e58dfdf098bfee0691fa`).
   Used for the BPI-R3 Mini targets with upstream mainline MT76 Wi-Fi.
2. **[chasey-dev/immortalwrt-mt798x-rebase](https://github.com/chasey-dev/immortalwrt-mt798x-rebase)** —
   branch `25.12`. This is the upstream MT798x rebase of ImmortalWrt
   `openwrt-25.12` with MediaTek vendor Wi-Fi packages and device support.
   The `track_latest` catalog flag resolves the branch tip at build time; the
   last known pinned SHA is `0d8b624d6d33f7ba371086734201870839bef5de`, and each
   build records its actual resolved commit.
3. **[padavanonly/immortalwrt-mt798x-mtwifi](https://github.com/padavanonly/immortalwrt-mt798x-mtwifi)**
   — branch `openwrt-24.10-6.6` at `c377f2a9263b499a6656a290481e19a9824629ea`.
   The AGS21 target under this source carries its own `support.patch`, adapted
   from `kingflag/Actions-OpenWrt-MT798X` and credited to dailook / `kiddin9/Kwrt`.
4. **[Yuzhii0718/bl-mt798x-dhcpd](https://github.com/Yuzhii0718/bl-mt798x-dhcpd)**
   — submodule pinned at `e4cf4dc72d451dc7a86c9508390ad5a2e50743c4`.
   Used for optional friendly ATF/U-Boot FIP and BL2 on supported devices.
   It is a modified downstream of `hanwckf/bl-mt798x`.
5. **[openwrt/openwrt](https://github.com/openwrt/openwrt)** — branch `main`
   pinned at `32f1b8d1de08670685d1721e56918fa449bb53b4` with Linux 6.18. Used
   for the Spectrum SBE1V1K snapshot target and its upstream `ath12k` Wi-Fi
   stack.

The original projects retain their own copyrights and licenses. Downstream
vendor-Wi-Fi packages are proprietary/restricted and are not intended for an
upstream OpenWrt or ImmortalWrt submission. Review upstream licenses.

## Device and target notes

- [Aigo AGS21](devices/aigo-ags21/README.md)
  - [chasey-dev/immortalwrt-mt798x-rebase@25.12](devices/aigo-ags21/targets/chasey-dev/immortalwrt-mt798x-rebase/25.12/README.md)
  - [padavanonly/immortalwrt-mt798x-mtwifi@openwrt-24.10-6.6](devices/aigo-ags21/targets/padavanonly/immortalwrt-mt798x-mtwifi/openwrt-24.10-6.6/README.md)
- [CLX S20P](devices/clx-s20p/README.md)
  - [chasey-dev/immortalwrt-mt798x-rebase@25.12](devices/clx-s20p/targets/chasey-dev/immortalwrt-mt798x-rebase/25.12/README.md)
  - [padavanonly/immortalwrt-mt798x-mtwifi@openwrt-24.10-6.6](devices/clx-s20p/targets/padavanonly/immortalwrt-mt798x-mtwifi/openwrt-24.10-6.6/README.md)
- [Bananapi BPI-R3 Mini](devices/bananapi-r3-mini/README.md)
  - [immortalwrt/immortalwrt@openwrt-25.12](devices/bananapi-r3-mini/targets/immortalwrt/immortalwrt/openwrt-25.12/README.md)
  - [immortalwrt/immortalwrt@openwrt-24.10](devices/bananapi-r3-mini/targets/immortalwrt/immortalwrt/openwrt-24.10/README.md)
  - [chasey-dev/immortalwrt-mt798x-rebase@25.12](devices/bananapi-r3-mini/targets/chasey-dev/immortalwrt-mt798x-rebase/25.12/README.md)
  - [padavanonly/immortalwrt-mt798x-mtwifi@openwrt-24.10-6.6](devices/bananapi-r3-mini/targets/padavanonly/immortalwrt-mt798x-mtwifi/openwrt-24.10-6.6/README.md)
- [FriendlyARM NanoPi R2S](devices/nanopi-r2s/README.md)
  - [immortalwrt/immortalwrt@openwrt-25.12](devices/nanopi-r2s/targets/immortalwrt/immortalwrt/openwrt-25.12/README.md)
  - [immortalwrt/immortalwrt@openwrt-24.10](devices/nanopi-r2s/targets/immortalwrt/immortalwrt/openwrt-24.10/README.md)
- [Spectrum SBE1V1K](devices/spectrum-sbe1v1k/README.md)
  - [openwrt/openwrt@main](devices/spectrum-sbe1v1k/targets/openwrt/openwrt/main/README.md)

Read the target notes before switching boot layout or source line. Always keep
UART or other recovery available and back up the original flash contents.

## Updating pins and validating changes

- Source pin: edit the appropriate branch `ref` in
  `repositories/<owner>/<repo>.json`, then verify all device targets consuming
  that branch.
- Device/source configuration: edit only the matching target directory. Check
  `support.patch` against a new pinned commit if present.
- Yuzhii U-Boot: update the submodule commit and its recorded documentation.
- Plugin: update only that module's manifest; keep `minimum_go` accurate when
  changing a Go-based source. Third-party sources require full commit SHAs.

Run local checks from the repository root:

```text
python3 -m unittest discover -s tests -v
python3 -m tools.build_catalog.cli list
python3 -m tools.plugin_builder.cli plan --output /tmp/plan.json
```
