from __future__ import annotations

from typing import Optional


class XExecutable:
    """Configuration for a XAR executable."""

    def __init__(
        self,
        entry_point: Optional[str] = None,
        compression_algorithm: Optional[str] = None,
        block_size: Optional[int] = None,
        zstd_level: Optional[int] = None,
        xar_exec: Optional[str] = None,
        mount_root: Optional[str] = None,
        xar_args: Optional[list[str]] = None,
        extra_xar_args: Optional[list[str]] = None,
        suffix: str | bool = ".xar",
    ):
        if suffix in {None, True}:
            suffix = ".xar"
        elif suffix is False:
            suffix = ""

        if xar_args is None:
            xar_args = []

        if extra_xar_args is None:
            extra_xar_args = []

        self.entry_point = entry_point
        self.compression_algorithm = compression_algorithm
        self.block_size = block_size
        self.zstd_level = zstd_level
        self.xar_exec = xar_exec
        self.mount_root = mount_root
        self.xar_args = xar_args + extra_xar_args
        self.suffix = suffix

    @classmethod
    def from_config(cls, config: dict) -> XExecutable:
        return cls(
            entry_point=config.get("entry-point"),
            compression_algorithm=config.get("compression-algorithm"),
            block_size=config.get("block-size"),
            zstd_level=config.get("zstd-level"),
            xar_exec=config.get("xar-exec"),
            mount_root=config.get("mount-root"),
            xar_args=config.get("xar-args"),
            extra_xar_args=config.get("extra-xar-args"),
            suffix=config.get("suffix", ".xar"),
        )

    def as_arguments(self) -> list[str]:
        args = []
        if self.entry_point is not None:
            args += ["--python-entry-point", self.entry_point]
        if self.compression_algorithm is not None:
            args += ["--xar-compression-algorithm", self.compression_algorithm]
        if self.block_size is not None:
            args += ["--xar-block-size", str(self.block_size)]
        if self.zstd_level is not None:
            args += ["--xar-zstd-level", str(self.zstd_level)]
        if self.xar_exec is not None:
            args += ["--xar-exec", self.xar_exec]
        if self.mount_root is not None:
            args += ["--xar-mount-root", self.mount_root]
        return args + self.xar_args


def check_type(obj, t, fmt=None, **k):
    if fmt is None:
        fmt = "Expected {type}; got {objtype} ({obj!r})"
    if not isinstance(obj, t):
        raise TypeError(fmt.format(obj=obj, objtype=type(obj), type=t, **k))
    return obj


def check_list_type(obj, t, fmt=None, **k):
    if fmt is None:
        fmt = "Expected {type}; got {objtype} ({obj!r})"
    if not isinstance(obj, list):
        raise TypeError(fmt.format(obj=obj, objtype=type(obj), type=t, **k))
    if not all(isinstance(x, t) for x in obj):
        raise TypeError(fmt.format(obj=obj, objtype=type(obj), type=t, **k))
    return obj
