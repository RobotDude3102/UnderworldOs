"""Launch a game executable with its configured background processes."""

import argparse
import subprocess
import sys
from pathlib import Path


# Map game executable names (case-insensitive) to background process commands.
GAME_SERVICES: dict[str, tuple[tuple[str, ...], ...]] = {}


def stop_services(processes: list[subprocess.Popen[bytes]]) -> None:
    for process in reversed(processes):
        if process.poll() is None:
            process.terminate()

    for process in reversed(processes):
        if process.poll() is None:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def run_game(game_path: Path) -> int:
    service_commands = GAME_SERVICES.get(game_path.name.casefold(), ())
    service_processes: list[subprocess.Popen[bytes]] = []

    try:
        for command in service_commands:
            service_processes.append(subprocess.Popen(command, cwd=game_path.parent))

        game = subprocess.Popen([str(game_path)], cwd=game_path.parent)
        return game.wait()
    finally:
        stop_services(service_processes)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Launch a game with its configured background processes."
    )
    parser.add_argument("game", type=Path, help="path to the game's .exe file")
    args = parser.parse_args()

    game_path = args.game.expanduser()
    if game_path.suffix.casefold() != ".exe" or not game_path.is_file():
        parser.error(f"{game_path} is not an existing .exe file")

    try:
        return run_game(game_path.resolve())
    except OSError as error:
        print(f"Could not start the game or a configured service: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
