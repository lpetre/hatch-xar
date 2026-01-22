from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from typing import Any, Callable, Optional

from hatchling.builders.config import BuilderConfig
from hatchling.builders.plugin.interface import BuilderInterface
from hatchling.builders.wheel import WheelBuilder

from .util import XExecutable, check_type, check_list_type


class XarBuilderConfig(BuilderConfig):
    CFG_PATH = "tool.hatch.target.xar"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__scripts = None
        self.__xar_template = None
        self.__interactive = None

    @property
    def xar_config_template(self):
        if self.__xar_template is not None:
            return self.__xar_template
        config = self.target_config.copy()
        valid = {
            "entry-point",
            "compression-algorithm",
            "block-size",
            "zstd-level",
            "xar-exec",
            "mount-root",
            "xar-args",
            "suffix",
        }
        template = {k: config[k] for k in valid if k in config}

        # type check configuration
        if "entry-point" in template:
            check_type(template["entry-point"], str)
        if "compression-algorithm" in template:
            check_type(template["compression-algorithm"], str)
        if "block-size" in template:
            check_type(template["block-size"], int)
        if "zstd-level" in template:
            check_type(template["zstd-level"], int)
        if "xar-exec" in template:
            check_type(template["xar-exec"], str)
        if "mount-root" in template:
            check_type(template["mount-root"], str)
        if "xar-args" in template:
            check_list_type(template["xar-args"], str)
        if "suffix" in template:
            check_type(template["suffix"], str)

        self.__xar_template = template
        return template

    @property
    def xars(self) -> dict[str, XExecutable]:
        if self.__scripts is not None:
            return self.__scripts

        # Get known scripts from project metadata
        known = set(self.builder.metadata.core.scripts)
        known.update(check_type(self.target_config.get("script", {}), dict))
        scripts = self.target_config.get("scripts")
        if scripts is None or scripts is True:
            scripts = list(known)

        check_list_type(scripts, str)
        # Return an interactive xar if there are no scripts.
        if not scripts:
            xars = {self.builder.metadata.core.name: self.interactive}
            self.__scripts = xars
            return xars

        # Check that any script names are valid.
        for script in scripts:
            check_type(script, str)
            if script not in known:
                raise ValueError("Unknown script: {!r}".format(script))

        xars = {k: XExecutable.from_config(self.xar_config(k)) for k in scripts}

        # Add an interactive xar if the config specifies one.
        if "interactive" in self.target_config:
            i_config = check_type(self.target_config["interactive"], dict)
            if i_config.get("name"):
                name = check_type(i_config["name"], str)
            else:
                name = self.builder.metadata.core.name
            xars[name] = self.interactive

        self.__scripts = xars
        return xars

    @property
    def interactive(self) -> Optional[XExecutable]:
        if self.__interactive is not None:
            return self.__interactive

        config = self.xar_config_template.copy()
        config["entry-point"] = None
        config.update(check_type(self.target_config.get("interactive", {}), dict))
        xar = XExecutable.from_config(config)
        self.__interactive = xar
        return xar

    def xar_config(self, name, template=None):
        if template is None:
            template = self.xar_config_template
        config = dict(template)
        local_config = self.target_config.get("script", {})

        # Get the entry point from project scripts if not specified
        if "entry-point" not in config:
            scripts = self.builder.metadata.core.scripts
            if name in scripts:
                # Format: "module:function" or "module.submodule:function"
                config["entry-point"] = scripts[name]

        if name in local_config:
            local_config = check_type(local_config[name], dict)
            valid = {
                "entry-point",
                "compression-algorithm",
                "block-size",
                "zstd-level",
                "xar-exec",
                "mount-root",
                "xar-args",
                "extra-xar-args",
                "suffix",
            }
            config.update({k: local_config[k] for k in valid if k in local_config})

        # Format string templates
        for k in config:
            value = config[k]
            if isinstance(value, str):
                config[k] = value.format(script=name)
            elif isinstance(value, list):
                config[k] = [v.format(script=name) for v in value]
        return config


class XarBuilder(BuilderInterface):
    PLUGIN_NAME = "xar"

    @classmethod
    def get_config_class(cls) -> type[BuilderConfig]:
        return XarBuilderConfig

    @classmethod
    def get_default_versions(cls):
        return ["xarfile"]

    def clean(self, directory: str, versions: list[str]):
        directory = os.path.join(directory, self.PLUGIN_NAME)
        if os.path.isdir(directory):
            shutil.rmtree(directory)

    def get_version_api(self) -> dict[str, Callable]:
        return {"xarfile": self.build_xarfile}

    def build_xarfile(self, directory: str, **build_data: Any) -> str:
        config: XarBuilderConfig = self.config

        subdir = os.path.join(directory, self.PLUGIN_NAME)
        if not os.path.exists(subdir):
            os.makedirs(subdir)

        # Build a wheel first
        wheel_dir = tempfile.mkdtemp(prefix="hatch_xar_wheel_")
        try:
            wheel_path = self._build_wheel(wheel_dir)

            # Unpack the wheel to a temporary directory
            unpack_dir = tempfile.mkdtemp(prefix="hatch_xar_unpack_")
            try:
                self._unpack_wheel(wheel_path, unpack_dir)

                # Build XAR files for each script
                xars = config.xars
                results = []
                for exe, spec in xars.items():
                    file = os.path.join(subdir, exe + spec.suffix)
                    files = self.build_executable(file, unpack_dir, spec)
                    results += files
                return "\n".join(results)
            finally:
                shutil.rmtree(unpack_dir, ignore_errors=True)
        finally:
            shutil.rmtree(wheel_dir, ignore_errors=True)

    def _build_wheel(self, directory: str) -> str:
        """Build a wheel for the project."""
        wheel_builder = WheelBuilder(
            self.root,
            plugin_manager=self.plugin_manager,
            config=self.raw_config,
            metadata=self.metadata,
            app=self.app,
        )
        return wheel_builder.build_standard(directory)

    def _unpack_wheel(self, wheel_path: str, target_dir: str):
        """Unpack a wheel to a target directory."""
        with zipfile.ZipFile(wheel_path, "r") as whl:
            whl.extractall(target_dir)

    def build_executable(
        self, filename: str, source_dir: str, spec: XExecutable
    ) -> list[str]:
        args = ["--python", source_dir]
        args += spec.as_arguments()
        args += ["--output", filename]

        if self.app.verbosity < 0:
            kwargs = dict(
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
        else:
            kwargs = {}

        kwargs["check"] = True

        # Run make_xar
        subprocess.run(
            [sys.executable, "-m", "xar.make_xar"] + args,
            **kwargs,
        )

        results = []
        if os.path.exists(filename):
            results.append(filename)
        return results
