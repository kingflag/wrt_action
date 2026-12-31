"""Unit tests for the dependency-free plugin planning layer."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tools.plugin_builder.catalog import ModuleCatalog
from tools.plugin_builder.compatibility import detect_go_versions
from tools.plugin_builder.config import assignments, missing, render
from tools.plugin_builder.documents import parse_default_document
from tools.plugin_builder.model import EnvironmentFacts, PluginError, Source
from tools.plugin_builder.overlays import install_overlays
from tools.plugin_builder.report import env_values, manifest, markdown_summary
from tools.plugin_builder.resolver import parse_selection, resolve, resolve_enabled
from tools.plugin_builder.sources import validate_source_tree


def _definition(module_id: str, **overrides) -> dict:
    value = {
        "schema": 1,
        "id": module_id,
        "enable": True,
        "title": module_id.title(),
        "description": "test module",
        "requires": [],
        "conflicts": [],
        "packages": [f"package-{module_id}"],
        "config": [],
        "sources": [],
    }
    value.update(overrides)
    return value


def _catalog(*definitions: dict) -> ModuleCatalog:
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        for definition in definitions:
            module_dir = root / definition["id"]
            module_dir.mkdir()
            (module_dir / "module.json").write_text(json.dumps(definition))
        return ModuleCatalog.from_directory(root)


class SelectionTests(unittest.TestCase):
    def test_none_selection_is_pure(self) -> None:
        plan = resolve("none", _catalog(_definition("docker")), ("docker",))
        self.assertEqual(plan.ids, ())
        self.assertEqual(plan.mode, "none")
        self.assertEqual(assignments(plan), {})
        self.assertEqual(manifest(plan)["sources"], [])

    def test_default_and_empty_use_device_modules(self) -> None:
        catalog = _catalog(_definition("docker"), _definition("ttyd"))
        for raw in ("default", "", " DEFAULT "):
            with self.subTest(raw=raw):
                plan = resolve(raw, catalog, ("ttyd", "docker"))
                self.assertEqual(plan.mode, "default")
                self.assertEqual(plan.ids, ("docker", "ttyd"))

    def test_custom_selection_overrides_device_defaults(self) -> None:
        catalog = _catalog(_definition("docker"), _definition("ttyd"))
        plan = resolve("ttyd", catalog, ("docker",))
        self.assertEqual(plan.mode, "custom")
        self.assertEqual(plan.ids, ("ttyd",))

    def test_reserved_alias_cannot_be_combined_with_ids(self) -> None:
        catalog = _catalog(_definition("docker"))
        for raw in ("none,docker", "default docker"):
            with self.subTest(raw=raw), self.assertRaisesRegex(PluginError, "cannot be combined"):
                resolve(raw, catalog)

    def test_yaml_default_document_ignores_comments_and_orders_items(self) -> None:
        document = "# default modules\nschema: 1\nmodules:\n  - ttyd\n  - docker\n  - ttyd\n"
        self.assertEqual(parse_default_document(document), ("ttyd", "docker"))

    def test_yaml_default_document_rejects_bad_shapes(self) -> None:
        for document in (
            "modules: [ttyd]",  # missing schema
            "schema: 2\nmodules: [ttyd]",
            "schema: 1\nmodules: ttyd",
            "schema: 1\nmodules: [1]",
            "schema: 1\nmodules: [ttyd]\nextra: true",
            "schema: 1\nmodules: [\n",
        ):
            with self.subTest(document=document), self.assertRaises(PluginError):
                parse_default_document(document)

    def test_selection_accepts_commas_whitespace_case_and_duplicates(self) -> None:
        self.assertEqual(parse_selection(" Ttyd, docker  ttyd "), ("ttyd", "docker"))

    def test_invalid_or_unknown_id_is_rejected(self) -> None:
        catalog = _catalog(_definition("docker"))
        with self.assertRaisesRegex(PluginError, "Invalid module id"):
            resolve("../docker", catalog)
        with self.assertRaisesRegex(PluginError, "Unknown module"):
            resolve("missing", catalog)

    def test_dependencies_are_closed_and_sorted(self) -> None:
        catalog = _catalog(
            _definition("base"),
            _definition("middle", requires=["base"]),
            _definition("top", requires=["middle"]),
        )
        plan = resolve("top", catalog)
        self.assertEqual(plan.requested, ("top",))
        self.assertEqual(plan.ids, ("base", "middle", "top"))

    def test_dependency_cycle_is_rejected(self) -> None:
        catalog = _catalog(
            _definition("a", requires=["b"]),
            _definition("b", requires=["a"]),
        )
        with self.assertRaisesRegex(PluginError, "Dependency cycle"):
            resolve("a", catalog)

    def test_conflicts_are_rejected_in_both_directions(self) -> None:
        catalog = _catalog(
            _definition("left", conflicts=["right"]),
            _definition("right"),
        )
        with self.assertRaisesRegex(PluginError, "conflicts"):
            resolve("right,left", catalog)

    def test_source_names_and_destinations_must_be_unique(self) -> None:
        first = {
            "name": "repo",
            "url": "https://github.com/example/repo.git",
            "commit": "1" * 40,
            "dest": "package/custom/repo",
        }
        second = dict(first, name="repo2", dest="package/custom/repo")
        catalog = _catalog(
            _definition("a", sources=[first]),
            _definition("b", sources=[second]),
        )
        with self.assertRaisesRegex(PluginError, "same destination"):
            resolve("a,b", catalog)


class CatalogTests(unittest.TestCase):
    def test_enabled_module_manifests_define_the_build(self) -> None:
        root = Path(__file__).resolve().parents[1]
        catalog = ModuleCatalog.from_directory(root / "plugins" / "modules")
        expected = {module.id for module in catalog if module.enable}
        self.assertIn("istore-quickstart", catalog.ids)
        self.assertEqual(expected, {"istore-quickstart"})
        self.assertEqual(list((root / "devices").glob("*/targets/*/*/*/plugins.yml")), [])
        plan = resolve_enabled(catalog)
        self.assertEqual(plan.mode, "configured")
        self.assertEqual(plan.ids, ("aurora", "istore-quickstart"))
        for target_subdir in ("mediatek/filogic", "x86/64"):
            compatible = resolve_enabled(
                catalog,
                environment=EnvironmentFacts("25.12", target_subdir),
            )
            self.assertEqual(compatible.ids, ("aurora", "istore-quickstart"))

    def test_required_dependency_is_included_even_if_own_enable_is_false(self) -> None:
        catalog = _catalog(
            _definition("theme", enable=False),
            _definition("dashboard", enable=True, requires=["theme"]),
            _definition("other", enable=False),
        )
        plan = resolve_enabled(catalog)
        self.assertEqual(plan.ids, ("dashboard", "theme"))
        self.assertEqual(plan.requested, ("dashboard",))

    def test_catalog_rejects_unsafe_source_destination(self) -> None:
        source = {
            "name": "repo",
            "url": "https://github.com/example/repo.git",
            "commit": "1" * 40,
            "dest": "package/custom/../outside",
        }
        with self.assertRaisesRegex(PluginError, "normalized relative"):
            _catalog(_definition("unsafe", sources=[source]))

    def test_catalog_rejects_unknown_fields(self) -> None:
        with self.assertRaisesRegex(PluginError, "unknown fields"):
            _catalog(_definition("a", unexpected=True))

    def test_catalog_accepts_and_validates_minimum_go(self) -> None:
        catalog = _catalog(_definition("go-plugin", minimum_go="1.26.4"))
        self.assertEqual(catalog.get("go-plugin").minimum_go, "1.26.4")
        with self.assertRaisesRegex(PluginError, "Invalid Go version"):
            _catalog(_definition("broken-go", minimum_go="new-go"))


class CompatibilityTests(unittest.TestCase):
    def test_incompatible_plugin_is_skipped_without_failing_other_plugins(self) -> None:
        catalog = _catalog(
            _definition("needs-new-go", minimum_go="1.26.4"),
            _definition("works-old-go", minimum_go="1.23.4"),
            _definition("plain"),
        )
        plan = resolve(
            "works-old-go,needs-new-go,plain",
            catalog,
            go_versions=("1.23.12",),
        )
        self.assertEqual(plan.mode, "custom")
        self.assertEqual(plan.ids, ("plain", "works-old-go"))
        self.assertEqual(plan.requested, ("works-old-go", "needs-new-go", "plain"))
        self.assertEqual([item.id for item in plan.skipped], ["needs-new-go"])
        self.assertIn("Go >= 1.26.4", plan.skipped[0].reason)
        self.assertIn("Go 1.23.12", plan.skipped[0].reason)
        self.assertNotIn("needs-new-go", assignments(plan))

    def test_dependents_of_a_skipped_plugin_are_also_skipped(self) -> None:
        catalog = _catalog(
            _definition("incompatible-base", minimum_go="1.26.4"),
            _definition("dependent", requires=["incompatible-base"]),
            _definition("independent"),
        )
        plan = resolve(
            "dependent,independent",
            catalog,
            go_versions=("1.23.12",),
        )
        self.assertEqual(plan.ids, ("independent",))
        self.assertEqual(
            [item.id for item in plan.skipped],
            ["dependent", "incompatible-base"],
        )
        reasons = {item.id: item.reason for item in plan.skipped}
        self.assertIn("requires skipped module", reasons["dependent"])

    def test_new_go_keeps_plugin_and_environment_check_is_opt_in(self) -> None:
        catalog = _catalog(_definition("go-plugin", minimum_go="1.26.4"))
        with_go = resolve("go-plugin", catalog, go_versions=("1.23.12", "1.26.12"))
        self.assertEqual(with_go.ids, ("go-plugin",))
        self.assertEqual(with_go.skipped, ())
        without_probe = resolve("go-plugin", catalog)
        self.assertEqual(without_probe.ids, ("go-plugin",))

    def test_report_records_skipped_modules_without_their_sources(self) -> None:
        source = {
            "name": "repo",
            "url": "https://github.com/example/repo.git",
            "commit": "1" * 40,
            "dest": "package/custom/repo",
        }
        catalog = _catalog(
            _definition("go-plugin", minimum_go="1.26.4", sources=[source])
        )
        plan = resolve("go-plugin", catalog, go_versions=("1.23.12",))
        data = manifest(plan)
        self.assertEqual(data["modules"], [])
        self.assertEqual(data["sources"], [])
        self.assertEqual(data["config"], {})
        self.assertEqual(data["requested"], ["go-plugin"])
        self.assertEqual(data["skipped"][0]["id"], "go-plugin")
        self.assertIn("Go >= 1.26.4", data["skipped"][0]["reason"])
        summary = markdown_summary(plan)
        self.assertIn("Skipped optional modules (1)", summary)
        self.assertIn("no compatible optional modules", summary)
        values = env_values(plan, Path("/tmp/plan.json"))
        self.assertEqual(values["PLUGIN_MODULE_COUNT"], "0")
        self.assertEqual(values["PLUGIN_SKIPPED_COUNT"], "1")
        self.assertEqual(values["PLUGIN_SKIPPED_LABEL"], "go-plugin")

    def test_detects_versioned_go_feed_recipes_and_ignores_bootstrap(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            golang = root / "feeds/packages/lang/golang"
            recipes = {
                "golang": ("1.23", "12"),
                "golang1.26": ("1.26", "12"),
                "golang1.27": ("1.27", "5"),
                "golang-bootstrap": ("1.24", "13"),
            }
            for name, (major_minor, patch) in recipes.items():
                recipe = golang / name
                recipe.mkdir(parents=True)
                (recipe / "Makefile").write_text(
                    f"GO_VERSION_MAJOR_MINOR:={major_minor}\n"
                    f"GO_VERSION_PATCH:={patch}\n",
                    encoding="utf-8",
                )
            self.assertEqual(
                detect_go_versions(root),
                ("1.23.12", "1.26.12", "1.27.5"),
            )


class RepositoryLayoutTests(unittest.TestCase):
    def test_target_layout_and_legacy_names_are_removed(self) -> None:
        root = Path(__file__).resolve().parents[1]
        self.assertFalse((root / "firmwares").exists())
        self.assertEqual(list((root / "devices").glob("*/variants")), [])
        patch = root / "devices/aigo-ags21/targets/padavanonly/immortalwrt-mt798x-mtwifi/openwrt-24.10-6.6/support.patch"
        self.assertTrue(patch.is_file())
        self.assertTrue(
            (root / "devices/nanopi-r2s/targets/immortalwrt/immortalwrt/openwrt-24.10/support.patch").is_file()
        )
        self.assertFalse(
            (root / "devices/nanopi-r2s/targets/immortalwrt/immortalwrt/openwrt-25.12/support.patch").exists()
        )
        self.assertFalse(
            (root / "devices/clx-s20p/targets/padavanonly/immortalwrt-mt798x-mtwifi/openwrt-24.10-6.6/support.patch").exists()
        )
        for directory in (root / "devices/bananapi-r3-mini/targets").glob("*/*/*"):
            self.assertFalse((directory / "support.patch").exists(), str(directory))


class ConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.catalog = _catalog(
            _definition("a", packages=["luci-app-a"], config=["CONFIG_PACKAGE_a_INCLUDE_X=y"]),
            _definition("b", packages=["luci-app-b"]),
        )

    def test_render_empty_plan_is_byte_for_byte_unchanged(self) -> None:
        base = "# baseline\nCONFIG_PACKAGE_luci-app-a=y\n"
        plan = resolve("", self.catalog)
        self.assertEqual(render(base, assignments(plan), plan.ids), base)

    def test_render_removes_stale_values_and_is_idempotent(self) -> None:
        base = (
            "CONFIG_TARGET_FOO=y\n"
            "# CONFIG_PACKAGE_luci-app-a is not set\n"
            "CONFIG_PACKAGE_a_INCLUDE_X=y\n"
            "CONFIG_TARGET_BAR=y\n"
        )
        plan = resolve("a,b", self.catalog)
        once = render(base, assignments(plan), plan.ids)
        twice = render(once, assignments(plan), plan.ids)
        self.assertIn("CONFIG_TARGET_BAR=y", once)
        self.assertNotIn("CONFIG_PACKAGE_a_INCLUDE_X=y\nCONFIG_TARGET_BAR", twice)
        self.assertEqual(once.count("CONFIG_PACKAGE_luci-app-a=y"), 1)
        self.assertEqual(twice.count("CONFIG_PACKAGE_luci-app-a=y"), 1)
        self.assertEqual(twice.count("# --- wrt_action optional plugin modules: begin ---"), 1)
        self.assertEqual(missing(once, assignments(plan)), [])

    def test_missing_reports_an_option_that_defconfig_dropped(self) -> None:
        plan = resolve("a", self.catalog)
        self.assertEqual(
            missing("CONFIG_PACKAGE_luci-app-a=y\n", assignments(plan)),
            ["CONFIG_PACKAGE_a_INCLUDE_X=y"],
        )

    def test_manifest_records_module_packages_and_source_ownership(self) -> None:
        source = Source(
            name="repo",
            url="https://github.com/example/repo.git",
            commit="1" * 40,
            destination="package/custom/repo",
        )
        catalog = _catalog(_definition("with-source", sources=[{
            "name": source.name,
            "url": source.url,
            "commit": source.commit,
            "dest": source.destination,
        }]))
        data = manifest(resolve("with-source", catalog))
        self.assertEqual(data["schema"], "wrt_action.plugin-plan/v1")
        self.assertEqual(data["selection_mode"], "custom")
        self.assertEqual(data["modules"][0]["id"], "with-source")
        self.assertEqual(data["sources"][0]["modules"], ["with-source"])
        self.assertEqual(data["sources"][0]["commit"], "1" * 40)

    def test_istore_quickstart_module_is_optional_and_pinned(self) -> None:
        root = Path(__file__).resolve().parents[1]
        catalog = ModuleCatalog.from_directory(root / "plugins" / "modules")
        module = catalog.get("istore-quickstart")
        self.assertTrue(module.enable)
        self.assertTrue(all(isinstance(item.enable, bool) for item in catalog))
        self.assertIn("aurora", module.requires)
        self.assertEqual(module.compatibility.firmware_versions, ("24.10", "25.12"))
        self.assertTrue(all(source.subdir for source in module.sources))
        self.assertTrue(all(source.commit == "326d21c5a9246f7828db4314349fb2483faf10b0" for source in module.sources[2:]))
        self.assertIn("luci-app-quickstart", module.packages)
        self.assertIn("luci-app-store", module.packages)
        self.assertIn("xz-utils", module.packages)
        data = manifest(resolve("istore-quickstart", catalog))
        self.assertIn("istore-quickstart", {item["id"] for item in data["modules"]})
        owned = [item for item in data["sources"] if "istore-quickstart" in item["modules"]]
        self.assertEqual(len(owned), len(module.sources))
        self.assertTrue(all(item["subdir"] for item in owned))

    def test_environment_compatibility_skips_only_incompatible_module(self) -> None:
        catalog = _catalog(
            _definition(
                "ui",
                compatibility={
                    "firmware_versions": ["24.10"],
                    "target_subdirs": ["mediatek/filogic"],
                },
            ),
            _definition("ttyd"),
        )
        supported = resolve("ui,ttyd", catalog, environment=EnvironmentFacts("24.10", "mediatek/filogic"))
        self.assertEqual(supported.ids, ("ttyd", "ui"))
        version = resolve("ui,ttyd", catalog, environment=EnvironmentFacts("25.12", "mediatek/filogic"))
        self.assertEqual(version.ids, ("ttyd",))
        self.assertIn("supports firmware 24.10", version.skipped[0].reason)
        target = resolve("ui,ttyd", catalog, environment=EnvironmentFacts("24.10", "rockchip/armv8"))
        self.assertEqual(target.ids, ("ttyd",))
        self.assertIn("supports target mediatek/filogic", target.skipped[0].reason)

    def test_overlay_install_is_idempotent_conflict_safe_and_prunes_removed_module(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            modules = root / "modules"
            for module_id, content in (("a", "one\n"), ("b", "two\n")):
                module_dir = modules / module_id
                (module_dir / "overlay" / "etc").mkdir(parents=True)
                (module_dir / "overlay" / "etc" / "test.conf").write_text(content)
                (module_dir / "module.json").write_text(json.dumps(_definition(module_id)))
            catalog = ModuleCatalog.from_directory(modules)
            self.assertEqual(catalog.get("a").overlays, ("etc/test.conf",))
            openwrt = root / "openwrt"
            install_overlays(openwrt, modules, ["a"])
            target = openwrt / "files" / "etc" / "test.conf"
            self.assertEqual(target.read_text(), "one\n")
            install_overlays(openwrt, modules, ["a"])
            self.assertEqual(target.read_text(), "one\n")
            with self.assertRaisesRegex(PluginError, "Overlay conflict"):
                install_overlays(openwrt, modules, ["a", "b"])
            self.assertEqual(target.read_text(), "one\n")
            install_overlays(openwrt, modules, [])
            self.assertFalse(target.exists())

    def test_source_tree_allows_internal_relative_symlinks_only(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / "package"
            (package / "po" / "source").mkdir(parents=True)
            (package / "po" / "source" / "messages.po").write_text("translation")
            try:
                (package / "po" / "zh_Hans").symlink_to("source", target_is_directory=True)
            except OSError as error:
                self.skipTest(f"Cannot create symlink on this platform: {error}")
            validate_source_tree(package)
            outside = root / "outside.txt"
            outside.write_text("secret")
            (package / "escape").symlink_to("../outside.txt")
            with self.assertRaisesRegex(PluginError, "escaping"):
                validate_source_tree(package)


if __name__ == "__main__":
    unittest.main()
