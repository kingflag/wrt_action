# Optional plugin modules

Plugins are opt-in. The default `plugins` input is empty, so the normal build
uses only the device config plus the pinned Yuzhii U-Boot source. Selecting a
module adds its package options to the generated firmware image. Selecting a
third-party module also fetches only its declared source repository at a
pinned full commit.

## How to use it

In **Actions → Build Firmware → Run workflow**, fill `plugins` with one or more
comma- or whitespace-separated IDs:

```text
ttyd,diskman,aurora,lucky
```

Leave it empty for the pure firmware. There is no wildcard: every selected ID
must be listed in the catalog below. Unknown IDs, dependency cycles and
declared conflicts fail immediately in the cheap planning step.

Examples:

```text
openclash,docker,diskman,smartdns,ddns,wireguard,taskplan
samba4,cifs-mount,openlist2,lucky,aurora
```

`openclash` and `passwall` conflict with each other. `samba4` and `ksmbd`
conflict with each other; choose the userspace or kernel SMB server. Several
optional modules increase image size and build time substantially; a module
is never enabled unless named in the input.

## Module catalog

The first group uses packages already present in the pinned chasey-dev 25.12
feeds. The second group adds third-party repositories whose commits are pinned
in the module manifest.

| Module ID | What it adds | Top-level package(s) | Source |
| --- | --- | --- | --- |
| `openclash` | OpenClash proxy panel | `luci-app-openclash` | 25.12 feeds |
| `passwall` | PassWall proxy panel and Xray core | `luci-app-passwall` | 25.12 feeds |
| `docker` | Docker Engine + LuCI Docker Man | `luci-app-dockerman` | 25.12 feeds |
| `ttyd` | Web terminal | `luci-app-ttyd` | 25.12 feeds |
| `diskman` | Disk and filesystem manager | `luci-app-diskman` | 25.12 feeds |
| `samba4` | Samba 4 server and LuCI | `luci-app-samba4` | 25.12 feeds |
| `ksmbd` | KSMBD server and LuCI | `luci-app-ksmbd` | 25.12 feeds |
| `cifs-mount` | SMB/CIFS client mounts | `luci-app-cifs-mount` | 25.12 feeds |
| `smartdns` | SmartDNS server and LuCI | `luci-app-smartdns` | 25.12 feeds |
| `ddns` | Dynamic DNS scripts and LuCI | `luci-app-ddns` | 25.12 feeds |
| `wireguard` | WireGuard protocol, tools and kernel module | `luci-proto-wireguard` | 25.12 feeds |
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
  the ephemeral runner's `/workdir/openwrt/package/custom/` tree. They are not
  vendored into this repository.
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

Run the local checks from the repository root:

```text
python3 -m unittest discover -s tests -v
python3 -m tools.plugin_builder.cli plan --selection ttyd,aurora --output /tmp/plan.json
```
