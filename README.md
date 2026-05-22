# windows-use-configurable

`windows-use-configurable` is a thin CLI shim for
[`CursorTouch/Windows-Use`](https://github.com/CursorTouch/Windows-Use). It
keeps the official interactive `windows-use` CLI behavior, but exposes more of
the underlying `Agent` configuration as command-line flags.

The wrapper parses its extra flags first, monkey-patches the `Agent` class used
by the official CLI, then calls the official Typer app unchanged. Official
flags such as `--provider`, `--model`, `--max-steps`, and `--debug` are passed
through to `windows-use`.

## Usage

```powershell
uv run windows-use-configurable --vision --no-accessibility
uv run windows-use-configurable --vision --no-accessibility --no-watchdog
uv run windows-use-configurable -a --browser chrome --mode flash
```

After activating the virtual environment, the generated launcher can be called
directly:

```powershell
windows-use-configurable --vision --no-accessibility
```

## Wrapper Flags

These flags map to upstream `Agent` configuration options where applicable. The
full upstream list is documented in the official Windows-Use README:
https://github.com/CursorTouch/Windows-Use#-agent-configuration

```text
--vision / --no-vision
-a, --accessibility / --no-accessibility
--annotation / --no-annotation
--browser edge|chrome|firefox
--mode normal|flash
--instruction "..."
--instruction-file path.txt
--secret KEY=VALUE
--max-consecutive-failures N
--auto-minimize / --no-auto-minimize
--log-to-file / --no-log-to-file
--log-to-console / --no-log-to-console
--experimental / --no-experimental
--disable-loop-detection / --enable-loop-detection
--watchdog / --no-watchdog
```

## Entry Point

The command is installed through `pyproject.toml`:

```toml
[project.scripts]
windows-use-configurable = "windows_use_configurable:main"
```

Run `uv sync` after changing packaging metadata to refresh the local launcher.
