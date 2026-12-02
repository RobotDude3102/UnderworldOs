"""Standalone Pygame recreation of the UnderworldOS menu."""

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
MENU_ITEMS = (
    ("GBA", "gba", 16),
    ("library", "library", 16),
    ("settings", "settings", 12),
    ("Continue", "continue", 12),
    ("Veyra Store", "store", 12),
)


def interpolate_color(start, end, amount):
    return tuple(round(first + (last - first) * amount) for first, last in zip(start, end))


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


def draw_menu(surface, buttons, delta_ms):
    surface.fill(BLACK)
    draw_flame(surface, alpha=102)

    mouse_position = pygame.mouse.get_pos()
    for button in buttons:
        button["hover"] = min(1.0, button["hover"] + delta_ms / 1000) if button["rect"].collidepoint(mouse_position) else max(0.0, button["hover"] - delta_ms / 1000)
        color = interpolate_color(WHITE, GRAY, button["hover"])
        pygame.draw.rect(surface, color, button["rect"])
        pygame.draw.rect(surface, color, button["rect"], width=2)
        label = button["font"].render(button["label"], True, BLACK)
        surface.blit(label, label.get_rect(center=button["rect"].center))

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
    running = True

    while running:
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
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if active_screen is None:
                    for button in buttons:
                        if button["rect"].collidepoint(event.pos):
                            active_screen = button["screen"]
                            break
                elif back_rect.collidepoint(event.pos):
                    active_screen = None

        if active_screen is None:
            draw_menu(surface, buttons, delta_ms)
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
