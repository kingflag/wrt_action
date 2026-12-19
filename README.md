# wrt_action

GitHub Actions build recipes for ImmortalWrt firmware on multiple routers.

The `main` branch contains only the shared workflow and general documentation.
Each supported router has its own branch, named after the router, with its
hardware description, build configuration, required-symbol checks, expected
artifacts, and installation instructions. This keeps router-specific changes
isolated while the build logic stays in one place.

## Supported routers

| Router | Branch | ImmortalWrt source | Notes |
| --- | --- | --- | --- |
| Aigo AGS21 | [`aigo-ags21`](https://github.com/kingflag/wrt_action/tree/aigo-ags21/routers/aigo-ags21) | `kingflag/immortalwrt` @ `ags21-support` | MT7981B, 1 GB DDR4, 64 GB eMMC, OpenWrt U-Boot |

Router-specific documentation is in the `README.md` on each router branch. For
the Aigo AGS21, see the [aigo-ags21 README](https://github.com/kingflag/wrt_action/blob/aigo-ags21/routers/aigo-ags21/README.md).

## How it works

The shared workflow is [.github/workflows/build-router.yml](.github/workflows/build-router.yml).
A manual run takes:

- **router**: the router branch name, for example `aigo-ags21`
- **source_ref**: optional override for the ImmortalWrt branch or tag; leave it
  empty to use the value from the router branch's `router.env`

The workflow then:

1. Checks out the selected router branch as the router profile.
2. Reads `router.env`, `required-config.txt`, and `required-artifacts.txt` from
   `routers/<router>/` on that branch.
3. Clones the configured ImmortalWrt source branch.
4. Installs feeds, applies the router's build config, and runs `make defconfig`.
5. Verifies every required config symbol is enabled.
6. Builds the firmware and its in-tree bootloader artifacts.
7. Verifies every expected artifact exists.
8. Uploads an Actions artifact named `immortalwrt-<router>-<run_number>`.
9. Creates a GitHub Release tagged
   `<router>-<source_ref>-<YYYYMMDD-HHMM>-r<run_number>` with the same files.

No repository secrets are required when the source repository is public.

## Running a build

1. Open the repository's **Actions** tab.
2. Select **Build Router Firmware**.
3. Click **Run workflow**.
4. Keep the default `router` (`aigo-ags21`) or enter another router branch name.
   Optionally fill `source_ref` to test another ImmortalWrt branch or tag.
5. Wait for the run to finish, then download the artifact from the run page.

Artifacts are kept for 30 days. Each artifact contains the router images, the
U-Boot artifacts when applicable, `build.config`, `build-info.txt`, the router
profile files, and a `SHA256SUMS` file. The same files are attached to the
GitHub Release created by the workflow.

## Optional friendly U-Boot

The separate **Build bl-mt798x U-Boot** workflow can build an optional U-Boot
with the enhanced Web failsafe UI from the `bl-mt798x` family. It is independent
of **Build Router Firmware** and never modifies the ImmortalWrt source branches
or their in-tree OpenWrt U-Boot artifacts.

Targets currently include Aigo AGS21 (`aigo-ags21`) and CLX S20P (`clx-s20p`).
The workflow pins the `Yuzhii0718/bl-mt798x-dhcpd` source to a commit, lets you
choose the ATF/U-Boot version and failsafe theme, uploads an Actions artifact,
and can publish a separate `uboot-<router>-...` GitHub Release without marking
it as the main/latest firmware release.

See [uboot/README.md](uboot/README.md) for targets, output files, source pinning,
and flashing precautions.

### Publishing an existing build

The **Publish Router Release** workflow can publish an already completed
artifact without rebuilding it. Provide:

- **router**: the router branch name, for example `aigo-ags21`
- **run_id**: the numeric ID of the workflow run that produced the artifact
- **tag**: a new release tag such as `aigo-ags21-ags21-support-20261219-1821-r2`
- **artifact_name**: optional exact artifact name; leave it empty to match
  `immortalwrt-<router>-*`

The workflow checks the artifact checksum before creating the release.

## Router branch layout

Each router branch is based on `main` and keeps its files under
`routers/<router>/`, so it can be merged back into `main` through a normal pull
request without touching the shared README or workflow. It should contain at
least:

```text
routers/<router>/
├── README.md                 Router-specific documentation and installation steps
├── router.env                Router metadata consumed by the shared workflow
├── required-config.txt       One enabled CONFIG_<symbol>=y symbol per line
├── required-artifacts.txt    One output glob per line, relative to bin/targets/mediatek/filogic
└── configs/<device>.config   ImmortalWrt build configuration for the router
```

An example `router.env`:

```bash
ROUTER_NAME="Aigo AGS21"
SOURCE_REPO="kingflag/immortalwrt"
SOURCE_REF="ags21-support"
CONFIG_FILE="configs/aigo_ags21.config"
ARTIFACT_GLOB="*aigo_ags21*"
```

The router branch does not need a workflow of its own. All supported routers
use the **Build Router Firmware** and **Publish Router Release** workflows on
`main`.

## Adding a router

1. Create a new branch from `main` with the lowercase, hyphenated router id, for
   example `vendor-model`.
2. Add `routers/<router>/router.env`, `required-config.txt`,
   `required-artifacts.txt`, the ImmortalWrt config under `configs/`, and a
   router-specific `README.md` with hardware details, outputs, and
   installation/upgrade instructions.
3. Add the router to the table above on `main`.
4. Open a pull request from the router branch to `main`. Merging it records the
   router profile in `main`; the branch remains the source of truth for that
   router's builds.
5. Run **Build Router Firmware** with the new branch name as `router`.

The shared workflow only needs to be changed when the build process itself
changes, not when a new router is added.
