"""Tests for the repository/branch/device target catalog and workflow contract."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import yaml

from tools.build_catalog.catalog import TargetCatalog
from tools.build_catalog.cli import main
from tools.build_catalog.model import CatalogError

ROOT = Path(__file__).resolve().parents[1]


class TargetCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = TargetCatalog.from_directory(ROOT)

    def test_expected_repository_branch_and_target_matrix(self) -> None:
        self.assertEqual(
            self.catalog.repository_options,
            (
                "chasey-dev/immortalwrt-mt798x-rebase",
                "immortalwrt/immortalwrt",
                "openwrt/openwrt",
                "padavanonly/immortalwrt-mt798x-mtwifi",
            ),
        )
        self.assertEqual(
            set(self.catalog.branch_options),
            {"25.12", "main", "openwrt-24.10", "openwrt-24.10-6.6", "openwrt-25.12"},
        )
        self.assertEqual(len(self.catalog.targets), 11)
        expected_branches = {
            "chasey-dev/immortalwrt-mt798x-rebase": "25.12",
            "padavanonly/immortalwrt-mt798x-mtwifi": "openwrt-24.10-6.6",
        }
        for device in ("aigo-ags21", "clx-s20p"):
            for repository, branch in expected_branches.items():
                self.assertEqual(self.catalog.resolve(repository, branch, device).device.id, device)
            with self.assertRaisesRegex(CatalogError, "not supported"):
                self.catalog.resolve("immortalwrt/immortalwrt", "openwrt-25.12", device)
        for branch in ("openwrt-24.10", "openwrt-25.12"):
            self.assertEqual(
                self.catalog.resolve("immortalwrt/immortalwrt", branch, "bananapi-r3-mini").device.id,
                "bananapi-r3-mini",
            )
            with self.assertRaisesRegex(CatalogError, "Supported devices: bananapi-r3-mini"):
                self.catalog.resolve("immortalwrt/immortalwrt", branch, "aigo-ags21")
            target = self.catalog.resolve("immortalwrt/immortalwrt", branch, "nanopi-r2s")
            self.assertEqual(target.device.name, "FriendlyARM NanoPi R2S")
            self.assertFalse(target.device.uboot.enabled)
            self.assertEqual(target.output_subdir, "rockchip/armv8")
        for repository, branch in expected_branches.items():
            with self.assertRaisesRegex(CatalogError, "not supported"):
                self.catalog.resolve(repository, branch, "nanopi-r2s")
        chasey = self.catalog.resolve(
            "chasey-dev/immortalwrt-mt798x-rebase", "25.12", "aigo-ags21"
        )
        self.assertTrue(chasey.branch.track_latest)
        self.assertEqual(chasey.branch.ref, "0d8b624d6d33f7ba371086734201870839bef5de")
        self.assertEqual(
            self.catalog.resolve("immortalwrt/immortalwrt", "openwrt-25.12", "bananapi-r3-mini").branch.ref,
            "8ad73ba681cad9344e94cd4ca2093d681fe28471",
        )
        self.assertEqual(
            self.catalog.resolve("immortalwrt/immortalwrt", "openwrt-24.10", "bananapi-r3-mini").branch.kernel_version,
            "6.6",
        )
        sbe = self.catalog.resolve("openwrt/openwrt", "main", "spectrum-sbe1v1k")
        self.assertEqual(sbe.device.name, "Spectrum SBE1V1K")
        self.assertEqual(sbe.branch.firmware_version, "SNAPSHOT")
        self.assertEqual(sbe.branch.kernel_version, "6.18")
        self.assertFalse(sbe.device.uboot.enabled)
        self.assertEqual(sbe.output_subdir, "qualcommbe/ipq95xx")
        with self.assertRaisesRegex(CatalogError, "Branch 'openwrt-25.12' is not defined for openwrt/openwrt"):
            self.catalog.resolve("openwrt/openwrt", "openwrt-25.12", "spectrum-sbe1v1k")

    def test_unknown_repository_reports_available_choices(self) -> None:
        with self.assertRaisesRegex(CatalogError, "Unknown repository.*openwrt/openwrt"):
            self.catalog.resolve("unknownvendor/unknownrepo", "main", "spectrum-sbe1v1k")

    def test_every_target_profile_has_required_files(self) -> None:
        for target in self.catalog.targets:
            for name in target.files:
                self.assertTrue((target.directory / name).is_file(), str(target.directory / name))
            self.assertTrue(target.directory.as_posix().endswith(f"{target.device.id}/targets/{target.repository}/{target.branch.name}"))
            expected_subdir = {
                "nanopi-r2s": "rockchip/armv8",
                "spectrum-sbe1v1k": "qualcommbe/ipq95xx",
            }.get(target.device.id, "mediatek/filogic")
            self.assertEqual(target.output_subdir, expected_subdir)

    def test_workflow_choices_and_defaults_match_catalog(self) -> None:
        workflow_text = (ROOT / ".github/workflows/build.yml").read_text(encoding="utf-8")
        workflow = yaml.safe_load(workflow_text)
        dispatch = workflow.get("on", workflow.get(True))["workflow_dispatch"]["inputs"]
        self.assertEqual(dispatch["repository"]["options"], list(self.catalog.repository_options))
        self.assertEqual(set(dispatch["branch"]["options"]), set(self.catalog.branch_options))
        self.assertEqual(set(dispatch["device"]["options"]), set(self.catalog.device_options))
        self.assertEqual(dispatch["runner"]["default"], "github-hosted")
        self.assertEqual(set(dispatch["runner"]["options"]), {"github-hosted", "self-hosted"})
        self.assertIn("inputs.runner == 'github-hosted' && 'ubuntu-24.04'", workflow["jobs"]["build"]["runs-on"])
        target = self.catalog.resolve(
            dispatch["repository"]["default"],
            dispatch["branch"]["default"],
            dispatch["device"]["default"],
        )
        self.assertEqual(target.id, "immortalwrt/immortalwrt@openwrt-25.12")
        self.assertNotIn("$GITHUB_WORKSPACE/$FIRMWARE_CONFIG", workflow_text)

    def test_cli_exports_canonical_target_and_skips_disabled_uboot(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            env_file = temp / "github-env"
            summary = temp / "summary.md"
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = main([
                    "resolve",
                    "--repository", "immortalwrt/immortalwrt",
                    "--branch", "openwrt-25.12",
                    "--device", "bananapi-r3-mini",
                    "--requested-uboot", "true",
                    "--cache-root", str(temp / "cache"),
                    "--root", str(ROOT),
                    "--github-env", str(env_file),
                    "--summary", str(summary),
                    "--runner-name", "test-runner",
                    "--runner-environment", "self-hosted",
                ])
            self.assertEqual(result, 0)
            values = dict(line.split("=", 1) for line in env_file.read_text(encoding="utf-8").splitlines())
            self.assertEqual(values["TARGET_ID"], "immortalwrt/immortalwrt@openwrt-25.12")
            self.assertEqual(values["FIRMWARE_REPO"], "immortalwrt/immortalwrt")
            self.assertEqual(values["FIRMWARE_BRANCH"], "openwrt-25.12")
            self.assertEqual(values["FIRMWARE_VERSION"], "25.12")
            self.assertEqual(values["KERNEL_VERSION"], "6.12")
            self.assertEqual(values["UBOOT_ENABLED"], "false")
            self.assertEqual(values["UBOOT_BUILD"], "false")
            self.assertEqual(values["TARGET_OUTPUT_SUBDIR"], "mediatek/filogic")
            self.assertTrue(values["FIRMWARE_CONFIG"].replace("\\", "/").endswith("openwrt-25.12/firmware.config"))
            self.assertTrue(values["OPENWRT_DIR"].replace("\\", "/").endswith("bananapi-r3-mini/immortalwrt/immortalwrt/openwrt-25.12/openwrt"))
            self.assertIn("Friendly U-Boot skipped", output.getvalue())
            self.assertIn("immortalwrt/immortalwrt", summary.read_text(encoding="utf-8"))

    def test_cli_exports_enabled_uboot_for_supported_device(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            env_file = temp / "github-env"
            with contextlib.redirect_stdout(io.StringIO()):
                result = main([
                    "resolve",
                    "--repository", "chasey-dev/immortalwrt-mt798x-rebase",
                    "--branch", "25.12",
                    "--device", "aigo-ags21",
                    "--requested-uboot", "true",
                    "--cache-root", str(temp / "cache"),
                    "--root", str(ROOT),
                    "--github-env", str(env_file),
                ])
            self.assertEqual(result, 0)
            values = dict(line.split("=", 1) for line in env_file.read_text(encoding="utf-8").splitlines())
            self.assertEqual(values["UBOOT_BUILD"], "true")
            self.assertEqual(values["FIRMWARE_TRACK_LATEST"], "true")
            self.assertEqual(values["UBOOT_BOARD"], "aigo_s21")
            self.assertEqual(values["UBOOT_FSTHEME"], "bootstrap")
            self.assertTrue(values["UBOOT_DIR"].replace("\\", "/").endswith("third_party/bl-mt798x-dhcpd"))

    def test_cli_rejects_invalid_branch_combo_without_half_writing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            env_file = Path(temporary) / "github-env"
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                result = main([
                    "resolve",
                    "--repository", "chasey-dev/immortalwrt-mt798x-rebase",
                    "--branch", "openwrt-25.12",
                    "--device", "bananapi-r3-mini",
                    "--cache-root", str(Path(temporary) / "cache"),
                    "--root", str(ROOT),
                    "--github-env", str(env_file),
                ])
            self.assertEqual(result, 1)
            self.assertFalse(env_file.exists())
            self.assertIn("Available branches: 25.12", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
