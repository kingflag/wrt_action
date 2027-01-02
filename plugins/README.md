# Optional plugin modules

Every module is a self-contained opt-in feature declared by
`plugins/modules/<id>/module.json`. Inclusion is controlled only by the
module's own `"enable": true/false` field; there is no workflow plugin input,
no comma-separated selection and no per-target `plugins.yml` list.

At present only `istore-quickstart` has `"enable": true`; the other 20 modules
have `"enable": false`. Its required `aurora` theme is pulled in transitively.
Change the module manifest and commit it to turn a feature on or off for all
builds. A module with `enable: false` is still included when another enabled
module declares it in `requires`.

Enabling a third-party module fetches its declared sources at pinned full
commits. A module whose `compatibility` does not match the target is reported
with a warning and skipped without failing independent modules.

### Environment compatibility

An optional module can declare the minimum Go toolchain it needs, for example:

```json
{
  "minimum_go": "1.26.4"
}
```

The plan is made after the selected firmware feeds are installed. The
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

The current default-enabled `istore-quickstart` module declares compatibility
only with firmware versions `24.10` and `25.12` and selected target
subdirectories. OpenWrt `main` snapshots report `SNAPSHOT`, and the Spectrum
SBE1V1K uses `qualcommbe/ipq95xx`; both `istore-quickstart` and its required
`aurora` theme are therefore not included for that target. The skipped
`istore-quickstart` module and its reason are recorded in the plugin manifest.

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
| `istore-quickstart` | iStoreOS Quickstart dashboard, iStore and task services (default-enabled for 24.10 and 25.12 on mediatek/filogic; both builds verified) | `quickstart`, `luci-app-quickstart`, `luci-app-store`, `luci-lib-taskd`, `luci-lib-xterm`, `taskd`, `xz-utils` | pinned `linkease/*` sources |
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
- `enable: true/false` is required in every module manifest. It is the single
  global switch; there is no per-target override or runtime selection string.
- `compatibility` is optional and currently accepts `firmware_versions` and
  `target_subdirs`. The planner receives those facts from the resolved target.
  An incompatible explicitly selected module is warned about and skipped while
  independent modules continue.
- A source may set `subdir` to materialize only one package directory from a
  pinned multi-package Git repository. Symlinks inside a selected subdirectory
  are rejected.
- A module directory may contain an `overlay/` tree. Its regular files are
  copied below OpenWrt's `files/` only when the module is enabled. The
  `install-overlays` command records installed files in
  `.wrt-action-plugin-overlays.json`, rejects conflicting contents from two
  modules, and removes stale tool-managed overlays on a later build. The
  initial `istore-quickstart` integration deliberately ships no overlay: the
  old `istore_backend.lua` temperature patch from third-party actions must be
  revalidated against the currently pinned frontend before enabling it.

Run the local checks from the repository root:

```text
python3 -m unittest discover -s tests -v
python3 -m tools.plugin_builder.cli plan --output /tmp/plan.json
```

To change the build set, edit the relevant module manifest `enable` value;
no target files need editing. The unit tests assert that every manifest has an
explicit boolean `enable` and that the configured plan matches the enabled set.

```text
python3 -m tools.plugin_builder.cli plan --openwrt-root /path/to/openwrt \
  --firmware-version 25.12 --target-subdir mediatek/filogic \
  --output /tmp/plan.json
```
