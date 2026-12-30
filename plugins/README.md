# Optional plugin modules

Each resolved build target has its own default module list in
`devices/<device>/targets/<owner>/<repo>/<branch>/plugins.yml`. All ten
current target lists contain the 20 default-enabled modules.
`istore-quickstart` is an explicit opt-in module until its third-party UI is
hardware-validated. The workflow's `plugins` input
defaults to `default`, which reads the selected target's file; `none` produces
firmware with no optional modules. Selecting a third-party module fetches its
declared source repository at a pinned full commit.

A device default file is a small YAML document (`schema: 1`, `modules:` list):

```yaml
schema: 1
modules:
  - aurora
  - ttyd
```

## How to use it

In **Actions → Build Firmware → Run workflow**, the `plugins` input accepts:

| Value | Result |
| --- | --- |
| `default` (or empty) | Use all IDs from the selected target's `plugins.yml` |
| `none` | Pure firmware; no optional module, no plugin source fetch |
| `ttyd,diskman,aurora` | Use exactly these modules instead of the default list |

Explicit selections accept comma- or whitespace-separated IDs:

```text
ttyd,diskman,aurora,lucky
```

There is no wildcard: every selected ID must be listed in the catalog below.
Unknown IDs, dependency cycles and declared conflicts fail immediately in the
cheap planning step.

Examples:

```text
openclash,docker,diskman,smartdns,ddns,wireguard,taskplan
samba4,cifs-mount,openlist2,lucky,aurora
```

The default full build compiles both proxy panels (`openclash` and `passwall`)
and both SMB servers (`samba4` and `ksmbd`). They are not declared as hard
build conflicts, but enable only one service from each pair at runtime. The
generic `conflicts` mechanism remains available for future modules that
cannot even be built together.

The default build is large: Docker, both proxy stacks and Go/Rust components
substantially increase image size, download volume and compile time. Use
`plugins: none` when a small pure image is needed.

### Environment compatibility

An optional module can declare the minimum Go toolchain it needs, for example:

```json
{
  "minimum_go": "1.26.4"
}
```

The plan is made after the selected ImmortalWrt feeds are installed. The
planner reads the Go versions offered by `feeds/packages/lang/golang` and
checks each selected module that declares `minimum_go`.

- A compatible module is kept.
- An incompatible module is omitted with a GitHub Actions `::warning` and a
  row in the skipped-modules summary table.
- Modules that depend on a skipped module are also skipped, with their reason
  recorded.
- Independent compatible modules continue; the skipped module contributes no
  packages, config options or sources to the build.

For example, `openlist2` currently contains OpenList v4.2.10 and requires Go
1.26.4. ImmortalWrt upstream `openwrt-25.12` offers a suitable newer Go toolchain and
keeps it. The pinned `openwrt-24.10` feed offers only Go 1.23.12, so that build
warns, omits `openlist2`, and packs the other compatible plugins. The shipped
`plugins-manifest.json` and `build-info.txt` record the included and skipped
modules.

This check covers the declared Go requirement (the current environment
constraint). It is not a general "ignore every compiler error" mechanism:
unexpected build errors in a plugin that was declared compatible still fail
the build.

## Module catalog

The first group uses packages present in the base feeds of both downstream
source targets (chasey-dev 25.12 and padavanonly 24.10). The second group adds
third-party repositories whose commits are pinned in the module manifest.

| Module ID | What it adds | Top-level package(s) | Source |
| --- | --- | --- | --- |
| `openclash` | OpenClash proxy panel | `luci-app-openclash` | ImmortalWrt feeds |
| `passwall` | PassWall proxy panel and Xray core | `luci-app-passwall` | ImmortalWrt feeds |
| `docker` | Docker Engine + LuCI Docker Man | `luci-app-dockerman` | ImmortalWrt feeds |
| `https-dns-proxy` | DNS-over-HTTPS proxy service and LuCI | `https-dns-proxy`, `luci-app-https-dns-proxy` | ImmortalWrt feeds |
| `istore-quickstart` | iStoreOS Quickstart dashboard, iStore and task services (opt-in for 24.10 and 25.12 on mediatek/filogic; 24.10 build-verified, 25.12 pending validation) | `quickstart`, `luci-app-quickstart`, `luci-app-store`, `luci-lib-taskd`, `luci-lib-xterm`, `taskd`, `xz-utils` | pinned `linkease/*` sources |
| `ttyd` | Web terminal | `luci-app-ttyd` | ImmortalWrt feeds |
| `diskman` | Disk and filesystem manager | `luci-app-diskman` | ImmortalWrt feeds |
| `samba4` | Samba 4 server and LuCI | `luci-app-samba4` | ImmortalWrt feeds |
| `ksmbd` | KSMBD server and LuCI | `luci-app-ksmbd` | ImmortalWrt feeds |
| `cifs-mount` | SMB/CIFS client mounts | `luci-app-cifs-mount` | ImmortalWrt feeds |
| `smartdns` | SmartDNS server and LuCI | `luci-app-smartdns` | ImmortalWrt feeds |
| `ddns` | Dynamic DNS scripts and LuCI | `luci-app-ddns` | ImmortalWrt feeds |
| `wireguard` | WireGuard protocol, tools and kernel module | `luci-proto-wireguard` | ImmortalWrt feeds |
| `aurora` | Aurora theme + configuration UI | `luci-theme-aurora`, `luci-app-aurora-config` | `eamonxg/*` |
| `lucky` | Lucky panel + helper binary | `luci-app-lucky` | `gdy666/luci-app-lucky` |
| `openlist2` | OpenList2 panel and service | `luci-app-openlist2` | `sbwml/luci-app-openlist2` |
| `poweroffdevice` | Power-off UI | `luci-app-poweroffdevice` | `sirpdboy/*` |
| `watchdog` | Route-security watchdog | `luci-app-watchdog` | `sirpdboy/*` |
| `taskplan` | Scheduled/startup task plan | `luci-app-taskplan` | `sirpdboy/*` |
| `authshield` | nftables login-intrusion shield | `luci-app-authshield` | `iv7777/luci-app-authshield` |
| `owq-wol` | Visual Wake-on-LAN UI | `luci-app-owq-wol` | `isalikai/luci-app-owq-wol` |

The manifests are the source of truth for exact package names, Kconfig
overrides, repository URLs and full commit SHAs. `plugins-manifest.json` in
each Release records what the run actually enabled.

### Third-party notes

- Sources are fetched from GitHub at the exact commit in the manifest into
  the build tree's `package/custom/` directory. They are not vendored into
  this repository.
- Each third-party project keeps its own license and copyright. Review those
  terms before redistributing a resulting image. `lucky`'s upstream binary
  recipe currently uses `PKG_HASH:=skip`; the source-tree commit is pinned,
  but the upstream release asset is not checksum-verified by this repository.
- No optional plugin source URL is contacted during a pure build. Their
  packages are not present in `plugins-manifest.json` unless selected.

## How it works

```text
workflow `plugins` input
        │
        ▼
tools/plugin_builder/catalog.py     validated Module / Source objects
        ▼
tools/plugin_builder/resolver.py    dependencies + conflicts → Plan
        ├──► config.py              render/verify optional .config overlay
        └──► sources.py             fetch only pinned third-party sources
                    │
                    ▼
             make defconfig / make
                    │
                    ▼
             plugins-manifest.json + SHA256SUMS + Release
```

The repository follows a small SOLID split:

- **Single responsibility:** `catalog.py` only loads/validates definitions;
  `resolver.py` is pure dependency/conflict planning; `config.py` only renders
  and checks Kconfig; `sources.py` only does Git I/O; `report.py` formats the
  contract; `cli.py` is the workflow boundary.
- **Open/closed:** adding a plugin means adding
  `plugins/modules/<id>/module.json`; no workflow edit and no central switch
  statement are needed.
- **Substitutability:** every module directory implements the same manifest
  contract and can be selected in the same way.
- **Interface segregation:** simple modules only declare `packages`; optional
  `config`, `sources`, `requires` and `conflicts` are included only when
  needed.
- **Dependency inversion:** the planner accepts any validated catalog and does
  not know any concrete plugin names. Git and config-file I/O are adapters at
  the CLI boundary.

## Add or update a module

Create `plugins/modules/<id>/module.json` using this contract:

```json
{
  "schema": 1,
  "id": "my-plugin",
  "title": "My Plugin",
  "description": "Short description shown in the run summary.",
  "requires": [],
  "conflicts": [],
  "packages": ["luci-app-my-plugin"],
  "config": ["CONFIG_PACKAGE_my-plugin_INCLUDE_EXTRA=y"],
  "sources": [
    {
      "name": "luci-app-my-plugin",
      "url": "https://github.com/owner/luci-app-my-plugin.git",
      "commit": "0123456789abcdef0123456789abcdef01234567",
      "dest": "package/custom/my-plugin",
      "remove": []
    }
  ]
}
```

Rules enforced by the loader:

- The directory name must equal `id` and use lowercase kebab-case.
- `packages` entries become `CONFIG_PACKAGE_<name>=y`.
- `config` entries must be `CONFIG_<symbol>=y`; requested options are verified
  again after `make defconfig`, so a dropped dependency fails the build early.
- A source URL must be a GitHub HTTPS `.git` URL, `commit` must be a full
  40-character SHA, and `dest` must be below `package/custom/`.
- `remove` lists optional obsolete feed/package paths (for example a duplicate
  package) and is restricted to `feeds/` or `package/`.
- `requires` and `conflicts` must name existing modules. Modern features can
  reuse this dependency resolver without editing the workflow.
- `minimum_go` is an optional numeric minimum such as `"1.26.4"`. After feeds
  are installed, a module that cannot be satisfied is warned about and skipped
  together with its dependents; the independent remaining modules still build.
- `default_enabled: false` keeps an experimental or device-specific module out
  of the target default lists; it remains selectable by explicit module ID.
- `compatibility` is optional and currently accepts `firmware_versions` and
  `target_subdirs`. The planner receives those facts from the resolved target.
  An incompatible explicitly selected module is warned about and skipped while
  independent modules continue.
- A source may set `subdir` to materialize only one package directory from a
  pinned multi-package Git repository. Symlinks inside a selected subdirectory
  are rejected.
- A module directory may contain an `overlay/` tree. Its regular files are
  copied below OpenWrt's `files/` only when the module is selected. The
  `install-overlays` command records installed files in
  `.wrt-action-plugin-overlays.json`, rejects conflicting contents from two
  modules, and removes stale tool-managed overlays on a later build. The
  initial `istore-quickstart` integration deliberately ships no overlay: the
  old `istore_backend.lua` temperature patch from third-party actions must be
  revalidated against the currently pinned frontend before enabling it.

Run the local checks from the repository root:

```text
python3 -m unittest discover -s tests -v
python3 -m tools.plugin_builder.cli plan --selection ttyd,aurora --output /tmp/plan.json
```

Because every target currently defaults to the full catalog, also add the new
`id` to each `devices/<device>/targets/<owner>/<repo>/<branch>/plugins.yml` if
it should be part of the default build. The unit tests check that all ten
target lists match the catalog. To verify the default plan explicitly:

```text
python3 -m tools.plugin_builder.cli plan --selection default \
--default-selection devices/aigo-ags21/targets/chasey-dev/immortalwrt-mt798x-rebase/25.12/plugins.yml \
  --output /tmp/full-plan.json
python3 -m tools.plugin_builder.cli plan --selection none --output /tmp/pure-plan.json
```
