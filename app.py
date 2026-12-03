"""Standalone Pygame recreation of the UnderworldOS menu."""

from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
import threading


def ensure_requirements():
    requirements_file = Path(__file__).resolve().with_name("requirements.txt")
    command = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--disable-pip-version-check",
        "-r",
        str(requirements_file),
    ]

    try:
        import tkinter as tk
        from tkinter import messagebox, ttk
    except ImportError:
        print("Checking and installing required packages...")
        subprocess.run(command, check=True)
        return

    result_queue = Queue()
    try:
        window = tk.Tk()
    except tk.TclError:
        print("Checking and installing required packages...")
        subprocess.run(command, check=True)
        return

    window.title("UnderworldOS")
    window.geometry("380x130")
    window.resizable(False, False)
    window.protocol("WM_DELETE_WINDOW", lambda: None)

    status = ttk.Label(window, text="Checking and installing required packages...")
    status.pack(pady=(28, 12))
    progress = ttk.Progressbar(window, mode="indeterminate", length=300)
    progress.pack()
    progress.start(10)
    failure = []

    def install():
        try:
            result = subprocess.run(command, capture_output=True, text=True, check=False)
            result_queue.put((result.returncode, result.stdout, result.stderr))
        except OSError as error:
            result_queue.put((None, "", str(error)))

    def check_installation():
        try:
            return_code, stdout, stderr = result_queue.get_nowait()
        except Empty:
            window.after(100, check_installation)
            return

        progress.stop()
        window.destroy()
        if return_code != 0:
            details = (stderr or stdout or "No details were provided by pip.")[-2500:]
            messagebox.showerror(
                "Dependency installation failed",
                f"Could not install requirements.txt:\n\n{details}",
            )
            failure.append(details)

    threading.Thread(target=install, daemon=True).start()
    window.after(100, check_installation)
    window.mainloop()
    if failure:
        raise SystemExit(1)


ensure_requirements()

try:
    import pygame
    from PySide6.QtCore import QBuffer, QIODevice, QRectF, Qt
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
except ImportError as error:
    raise SystemExit("Pygame and PySide6 are required. Install them with: python -m pip install -r requirements.txt") from error

from io import BytesIO


WIDTH = 800
HEIGHT = 480
FPS = 60
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
ORANGE = (235, 131, 52)
FLAME_VIEWBOX_SIZE = 16
FLAME_ART_TOP = 3.1
FLAME_ART_BOTTOM = 12.9
GAMES_DIRECTORY = Path(__file__).resolve().parent / "games"
GAME_LAUNCHER = Path(__file__).resolve().with_name("exe_launcher.py")
MENU_ITEMS = (
    ("GBA", "gba", 16),
    ("library", "library", 16),
    ("settings", "settings", 12),
    ("Continue", "continue", 12),
    ("Veyra Store", "store", 12),
)


def interpolate_color(start, end, amount):
    return tuple(round(first + (last - first) * amount) for first, last in zip(start, end))


def is_windows_executable(path):
    try:
        with path.open("rb") as executable:
            header = executable.read(64)
            if len(header) < 64 or header[:2] != b"MZ":
                return False

            pe_offset = int.from_bytes(header[0x3C:0x40], "little")
            if pe_offset < 64:
                return False

            executable.seek(pe_offset)
            return executable.read(4) == b"PE\0\0"
    except OSError as error:
        print(f"Could not inspect executable candidate {path}: {error}", file=sys.stderr)
        return False


def discover_games():
    if not GAMES_DIRECTORY.is_dir():
        return []
    return sorted(
        (
            path.resolve()
            for path in GAMES_DIRECTORY.rglob("*")
            if path.is_file()
            and path.suffix.casefold() == ".exe"
            and path.stem.casefold().startswith("game_")
            and len(path.stem) > len("game_")
            and is_windows_executable(path)
        ),
        key=lambda path: str(path).casefold(),
    )


def create_game_buttons():
    buttons = []
    for index, game_path in enumerate(discover_games()):
        column = index % 5
        row = index // 5
        buttons.append(
            {
                "label": game_path.stem[len("game_"):],
                "screen": "game",
                "game_path": game_path,
                "rect": pygame.Rect(20 + column * 115, 80 + row * 175, 100, 160),
                "font": pygame.font.SysFont("Arial", 12, bold=True),
                "hover": 0.0,
            }
        )
    return buttons


def launch_game(game_path):
    return subprocess.Popen(
        [sys.executable, str(GAME_LAUNCHER), str(game_path)],
        cwd=game_path.parent,
    )


def library_max_scroll(buttons):
    if not buttons:
        return 0
    row_count = (len(buttons) + 4) // 5
    content_bottom = 80 + (row_count - 1) * 175 + 160
    return max(0, content_bottom - (HEIGHT - 12))


def fit_button_label(label, font, max_width=84):
    if font.size(label)[0] <= max_width:
        return label
    suffix = "..."
    while label and font.size(label + suffix)[0] > max_width:
        label = label[:-1]
    return label.rstrip() + suffix


SVG_CACHE = {}


def load_svg(filename, size, alpha=255):
    cache_key = (filename, size, alpha)
    if cache_key not in SVG_CACHE:
        renderer = QSvgRenderer(filename)
        if not renderer.isValid():
            raise ValueError(f"Unable to load SVG: {filename}")

        image = QImage(size[0], size[1], QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        try:
            renderer.render(painter, QRectF(0, 0, size[0], size[1]))
        finally:
            painter.end()

        buffer = QBuffer()
        if not buffer.open(QIODevice.OpenModeFlag.WriteOnly):
            raise RuntimeError("Unable to create an in-memory buffer for SVG rendering")
        if not image.save(buffer, "PNG"):
            buffer.close()
            raise RuntimeError(f"Unable to encode rendered SVG as PNG: {filename}")
        png_data = bytes(buffer.data())
        buffer.close()

        image = pygame.image.load(BytesIO(png_data), "PNG").convert_alpha()
        image.set_alpha(alpha)
        SVG_CACHE[cache_key] = image
    return SVG_CACHE[cache_key]


def draw_flame(surface, alpha=255):
    scale = HEIGHT / (FLAME_ART_BOTTOM - FLAME_ART_TOP)
    flame_size = round(FLAME_VIEWBOX_SIZE * scale)
    rect = pygame.Rect(
        (WIDTH - flame_size) // 2,
        -round(FLAME_ART_TOP * scale),
        flame_size,
        flame_size,
    )
    flame = load_svg("flame-no-frame.svg", rect.size, alpha)
    surface.blit(flame, rect.topleft)


def draw_brand_icon(surface):
    rect = pygame.Rect(WIDTH - 26, 10, 16, 16)
    icon = load_svg("flame.svg", rect.size)
    surface.blit(icon, rect.topleft)


def draw_buttons(surface, buttons, delta_ms, y_offset=0):
    mouse_position = pygame.mouse.get_pos()
    for button in buttons:
        rect = button["rect"].move(0, -y_offset)
        button["hover"] = min(1.0, button["hover"] + delta_ms / 1000) if rect.collidepoint(mouse_position) else max(0.0, button["hover"] - delta_ms / 1000)
        color = interpolate_color(WHITE, GRAY, button["hover"])
        pygame.draw.rect(surface, color, rect)
        pygame.draw.rect(surface, color, rect, width=2)
        label_text = fit_button_label(button["label"], button["font"])
        label = button["font"].render(label_text, True, BLACK)
        surface.blit(label, label.get_rect(center=rect.center))


def draw_menu(surface, buttons, delta_ms):
    surface.fill(BLACK)
    draw_flame(surface, alpha=102)
    draw_buttons(surface, buttons, delta_ms)

    draw_brand_icon(surface)


def draw_screen(surface, title, title_font, back_font):
    surface.fill(BLACK)
    title_image = title_font.render(title, True, WHITE)
    surface.blit(title_image, title_image.get_rect(midtop=(WIDTH // 2, 20)))

    back_rect = pygame.Rect(WIDTH - 20 - 32, 20, 32, 32)
    pygame.draw.rect(surface, WHITE, back_rect)
    cross_image = back_font.render("×", True, BLACK)
    surface.blit(cross_image, cross_image.get_rect(center=back_rect.center))
    draw_brand_icon(surface)
    return back_rect


def draw_library(surface, buttons, delta_ms, title_font, back_font, scroll):
    back_rect = draw_screen(surface, "Library", title_font, back_font)
    if not buttons:
        message = pygame.font.SysFont("Arial", 16).render(
            "No .exe games found in the games folder.", True, WHITE
        )
        surface.blit(message, message.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
        return back_rect

    previous_clip = surface.get_clip()
    surface.set_clip(pygame.Rect(0, 70, WIDTH, HEIGHT - 70))
    draw_buttons(surface, buttons, delta_ms, scroll)
    surface.set_clip(previous_clip)
    return back_rect


def create_menu_buttons():
    buttons = []
    for index, (label, screen, font_size) in enumerate(MENU_ITEMS):
        buttons.append(
            {
                "label": label,
                "screen": screen,
                "rect": pygame.Rect(20 + index * 115, (HEIGHT - 160) // 2, 100, 160),
                "font": pygame.font.SysFont("Arial", font_size, bold=True),
                "hover": 0.0,
            }
        )
    return buttons


def run():
    pygame.init()
    pygame.display.set_caption("UnderworldOS")
    surface = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    buttons = create_menu_buttons()
    title_font = pygame.font.SysFont("Arial", 32, bold=True)
    back_font = pygame.font.SysFont("Arial", 24)
    active_screen = None
    back_rect = pygame.Rect(WIDTH - 52, 20, 32, 32)
    fullscreen = False
    library_buttons = []
    library_scroll = 0
    game_launcher_process = None
    running = True

    while running:
        if game_launcher_process is not None:
            pygame.time.wait(1000)
        delta_ms = clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    active_screen = None
                elif event.key == pygame.K_F11:
                    fullscreen = not fullscreen
                    flags = pygame.FULLSCREEN | pygame.SCALED if fullscreen else 0
                    surface = pygame.display.set_mode((WIDTH, HEIGHT), flags)
            elif event.type == pygame.MOUSEWHEEL and active_screen == "library":
                library_scroll = max(
                    0,
                    min(
                        library_max_scroll(library_buttons),
                        library_scroll - event.y * 40,
                    ),
                )
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if active_screen is None:
                    for button in buttons:
                        if button["rect"].collidepoint(event.pos):
                            active_screen = button["screen"]
                            if active_screen == "library":
                                library_buttons = create_game_buttons()
                                library_scroll = 0
                            break
                elif active_screen == "library":
                    if back_rect.collidepoint(event.pos):
                        active_screen = None
                    elif pygame.Rect(0, 70, WIDTH, HEIGHT - 70).collidepoint(event.pos):
                        for button in library_buttons:
                            rect = button["rect"].move(0, -library_scroll)
                            if rect.collidepoint(event.pos):
                                try:
                                    game_launcher_process = launch_game(button["game_path"])
                                    pygame.display.iconify()
                                except OSError as error:
                                    print(
                                        f"Could not launch {button['game_path']}: {error}",
                                        file=sys.stderr,
                                    )
                                break
                elif back_rect.collidepoint(event.pos):
                    active_screen = None

        if game_launcher_process is not None and game_launcher_process.poll() is not None:
            game_launcher_process = None
            fullscreen = True
            surface = pygame.display.set_mode(
                (WIDTH, HEIGHT), pygame.FULLSCREEN | pygame.SCALED
            )

        if game_launcher_process is None:
            if active_screen is None:
                draw_menu(surface, buttons, delta_ms)
            elif active_screen == "library":
                back_rect = draw_library(
                    surface,
                    library_buttons,
                    delta_ms,
                    title_font,
                    back_font,
                    library_scroll,
                )
            else:
                back_rect = draw_screen(surface, active_screen_title(active_screen), title_font, back_font)

            pygame.display.flip()

    pygame.quit()


def active_screen_title(screen):
    return {
        "gba": "GBA",
        "library": "Library",
        "settings": "Settings",
        "continue": "Continue",
        "store": "Veyra Store",
    }[screen]


if __name__ == "__main__":
    run()
