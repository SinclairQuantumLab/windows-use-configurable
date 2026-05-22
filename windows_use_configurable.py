import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class NoopWatchDog:
    def set_focus_callback(self, callback):
        return None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return None


@dataclass
class WrapperConfig:
    agent_kwargs: dict[str, Any]
    watchdog: bool | None


def add_bool_arg(
    parser: argparse.ArgumentParser,
    *,
    dest: str,
    positive: list[str],
    negative: list[str],
    positive_help: str,
    negative_help: str,
) -> None:
    group = parser.add_mutually_exclusive_group()
    group.add_argument(*positive, dest=dest, action="store_true", default=None, help=positive_help)
    group.add_argument(*negative, dest=dest, action="store_false", default=None, help=negative_help)


def build_wrapper_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        add_help=False,
        allow_abbrev=False,
        description="Extra Agent configuration for the official windows-use CLI.",
    )

    parser.add_argument("--mode", choices=["normal", "flash"], help="Agent mode.")
    parser.add_argument(
        "--browser",
        choices=["edge", "msedge", "chrome", "firefox"],
        help="Browser enum passed to Agent.",
    )
    parser.add_argument(
        "--instruction",
        "--instructions",
        dest="instructions",
        action="append",
        help="Additional Agent instruction. Can be passed multiple times.",
    )
    parser.add_argument(
        "--instruction-file",
        dest="instruction_files",
        action="append",
        help="Read one additional Agent instruction from a text file.",
    )
    parser.add_argument(
        "--secret",
        dest="secrets",
        action="append",
        metavar="KEY=VALUE",
        help="Secret passed to Agent.secrets. Can be passed multiple times.",
    )
    parser.add_argument(
        "--secrets-json",
        help='Secrets object as JSON, for example: {"TOKEN":"value"}.',
    )
    parser.add_argument(
        "--max-consecutive-failures",
        type=int,
        help="Maximum consecutive Agent failures before aborting.",
    )

    add_bool_arg(
        parser,
        dest="use_vision",
        positive=["--vision", "--use-vision"],
        negative=["--no-vision", "--no-use-vision"],
        positive_help="Send screenshots to the model.",
        negative_help="Do not send screenshots to the model.",
    )
    add_bool_arg(
        parser,
        dest="use_accessibility",
        positive=["-a", "--accessibility", "--use-accessibility"],
        negative=["--no-accessibility", "--no-use-accessibility"],
        positive_help="Use the UIA accessibility tree.",
        negative_help="Disable the UIA accessibility tree.",
    )
    add_bool_arg(
        parser,
        dest="use_annotation",
        positive=["--annotation", "--use-annotation"],
        negative=["--no-annotation", "--no-use-annotation"],
        positive_help="Overlay UI element annotations on screenshots.",
        negative_help="Disable screenshot annotations.",
    )
    add_bool_arg(
        parser,
        dest="auto_minimize",
        positive=["--auto-minimize"],
        negative=["--no-auto-minimize"],
        positive_help="Auto-minimize the current window before running Agent steps.",
        negative_help="Disable auto-minimize.",
    )
    add_bool_arg(
        parser,
        dest="log_to_file",
        positive=["--log-to-file"],
        negative=["--no-log-to-file"],
        positive_help="Enable Agent file logging.",
        negative_help="Disable Agent file logging.",
    )
    add_bool_arg(
        parser,
        dest="log_to_console",
        positive=["--log-to-console"],
        negative=["--no-log-to-console"],
        positive_help="Enable Agent console logging.",
        negative_help="Disable Agent console logging.",
    )
    add_bool_arg(
        parser,
        dest="experimental",
        positive=["--experimental"],
        negative=["--no-experimental"],
        positive_help="Enable experimental Agent tools.",
        negative_help="Disable experimental Agent tools.",
    )
    add_bool_arg(
        parser,
        dest="disable_loop_detection",
        positive=["--disable-loop-detection"],
        negative=["--enable-loop-detection"],
        positive_help="Disable Agent loop detection.",
        negative_help="Enable Agent loop detection.",
    )
    add_bool_arg(
        parser,
        dest="watchdog",
        positive=["--watchdog"],
        negative=["--no-watchdog"],
        positive_help="Keep the official UIA focus watchdog.",
        negative_help="Replace the UIA focus watchdog with a no-op watchdog.",
    )

    return parser


def parse_secrets(args: argparse.Namespace) -> dict[str, str] | None:
    secrets: dict[str, str] = {}

    if args.secrets_json:
        try:
            parsed = json.loads(args.secrets_json)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"Invalid --secrets-json: {exc}") from exc
        if not isinstance(parsed, dict):
            raise SystemExit("Invalid --secrets-json: expected a JSON object.")
        secrets.update({str(key): str(value) for key, value in parsed.items()})

    for item in args.secrets or []:
        key, separator, value = item.partition("=")
        if not separator or not key:
            raise SystemExit(f"Invalid --secret {item!r}: expected KEY=VALUE.")
        secrets[key] = value

    return secrets or None


def parse_instructions(args: argparse.Namespace) -> list[str] | None:
    instructions = list(args.instructions or [])
    for file_name in args.instruction_files or []:
        path = Path(file_name).expanduser()
        try:
            instructions.append(path.read_text(encoding="utf-8"))
        except OSError as exc:
            raise SystemExit(f"Could not read --instruction-file {file_name!r}: {exc}") from exc
    return instructions or None


def normalize_browser(value: str | None):
    if value is None:
        return None

    from windows_use.agent.desktop.views import Browser

    return {
        "edge": Browser.EDGE,
        "msedge": Browser.EDGE,
        "chrome": Browser.CHROME,
        "firefox": Browser.FIREFOX,
    }[value]


def build_config(args: argparse.Namespace) -> WrapperConfig:
    agent_kwargs: dict[str, Any] = {}

    for name in (
        "mode",
        "use_vision",
        "use_accessibility",
        "use_annotation",
        "auto_minimize",
        "log_to_file",
        "log_to_console",
        "experimental",
        "disable_loop_detection",
        "max_consecutive_failures",
    ):
        value = getattr(args, name)
        if value is not None:
            agent_kwargs[name] = value

    browser = normalize_browser(args.browser)
    if browser is not None:
        agent_kwargs["browser"] = browser

    instructions = parse_instructions(args)
    if instructions is not None:
        agent_kwargs["instructions"] = instructions

    secrets = parse_secrets(args)
    if secrets is not None:
        agent_kwargs["secrets"] = secrets

    return WrapperConfig(agent_kwargs=agent_kwargs, watchdog=args.watchdog)


def parse_wrapper_args(argv: list[str]) -> tuple[WrapperConfig, list[str], argparse.ArgumentParser]:
    parser = build_wrapper_parser()
    args, remaining_args = parser.parse_known_args(argv)
    return build_config(args), remaining_args, parser


def should_disable_watchdog(config: WrapperConfig) -> bool:
    if config.watchdog is not None:
        return not config.watchdog

    use_accessibility = config.agent_kwargs.get("use_accessibility")
    use_annotation = config.agent_kwargs.get("use_annotation")
    return use_accessibility is False and use_annotation is not True


def install_agent_patch(config: WrapperConfig) -> None:
    import windows_use
    import windows_use.agent as agent_module
    import windows_use.agent.service as service_module

    original_agent = service_module.Agent
    disable_watchdog = should_disable_watchdog(config)

    class ConfigurableAgent(original_agent):
        def __init__(self, *args, **kwargs):
            kwargs.update(config.agent_kwargs)
            super().__init__(*args, **kwargs)
            if disable_watchdog:
                self.watchdog = NoopWatchDog()

    service_module.Agent = ConfigurableAgent
    agent_module.Agent = ConfigurableAgent
    windows_use.Agent = ConfigurableAgent


def print_wrapper_help(parser: argparse.ArgumentParser) -> None:
    print("windows-use configurable wrapper options:")
    print(parser.format_help())
    print("official windows-use options:")


def main() -> None:
    config, remaining_args, parser = parse_wrapper_args(sys.argv[1:])

    if "-h" in remaining_args or "--help" in remaining_args:
        print_wrapper_help(parser)

    install_agent_patch(config)
    sys.argv = [sys.argv[0], *remaining_args]

    from windows_use.cli.__main__ import app

    app()


if __name__ == "__main__":
    main()
