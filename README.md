# hatch-xar

A [Hatch](https://hatch.pypa.io/) plugin for building [XAR](https://github.com/facebookincubator/xar) (eXecutable ARchive) binaries.

## What is XAR?

XAR is a packaging format developed by Facebook that creates self-contained executable archives. XAR files are SquashFS images that mount as regular directories, providing:

- **Better compression** - Often achieving 20% of original size
- **Faster startup** - No need to unpack archives to temp directories
- **Native library support** - Shared objects don't require extraction
- **Read-only integrity** - Guarantees from read-only file systems

## Requirements

- Linux or macOS
- Python >= 3.9
- `squashfs-tools` (for building)
- `squashfuse` >= 0.1.102 with `squashfuse_ll` (for running XAR files)

## Installation

```bash
pip install hatch-xar
```

## Usage

Add `hatch-xar` to your build dependencies and configure the XAR target in your `pyproject.toml`:

```toml
[build-system]
requires = ["hatchling", "hatch-xar"]
build-backend = "hatchling.build"

[project.scripts]
myapp = "mypackage.cli:main"

[tool.hatch.build.targets.xar]
# Optional: specify which scripts to build (defaults to all)
scripts = ["myapp"]

# Optional: compression settings
compression-algorithm = "zstd"  # Options: gzip (default), zstd, xz
zstd-level = 16  # Compression level for zstd (default: 16)
```

Then build with:

```bash
hatch build -t xar
```

## Configuration Options

### Global Options

These options apply to all XAR files built:

| Option | Type | Description |
|--------|------|-------------|
| `scripts` | list[str] | List of script names to build XAR files for |
| `compression-algorithm` | str | Compression algorithm: `gzip`, `zstd`, or `xz` |
| `block-size` | int | SquashFS block size in bytes (default: 256KB) |
| `zstd-level` | int | Compression level for zstd (default: 16) |
| `xar-exec` | str | Path to xarexec binary |
| `mount-root` | str | Directory where XAR mounts during execution |
| `xar-args` | list[str] | Additional arguments passed to make_xar |
| `suffix` | str | File extension (default: `.xar`) |

### Per-Script Options

You can customize individual scripts:

```toml
[tool.hatch.build.targets.xar.script.myapp]
compression-algorithm = "zstd"
zstd-level = 19
extra-xar-args = ["--some-flag"]
```

### Interactive XAR

To build an interactive XAR (Python REPL with your package):

```toml
[tool.hatch.build.targets.xar]
[tool.hatch.build.targets.xar.interactive]
name = "mypackage-repl"  # Optional, defaults to project name
```

## Example

```toml
[project]
name = "myproject"
version = "1.0.0"

[project.scripts]
mycli = "myproject.cli:main"
myserver = "myproject.server:run"

[tool.hatch.build.targets.xar]
scripts = ["mycli", "myserver"]
compression-algorithm = "zstd"
zstd-level = 16

[tool.hatch.build.targets.xar.script.myserver]
# Server gets maximum compression
zstd-level = 22
```

## License

MIT License - see [LICENSE](LICENSE) for details.

## Credits

This plugin is inspired by [hatch-pex](https://github.com/oh-ok/hatch-pex) by Kieran Geary.
