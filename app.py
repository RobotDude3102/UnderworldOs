"""Standalone Pygame recreation of the UnderworldOS menu."""

try:
    import pygame
except ImportError as error:
    raise SystemExit("Pygame is required. Install it with: python -m pip install -r requirements.txt") from error


WIDTH = 800
HEIGHT = 480
FPS = 60
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
ORANGE = (235, 131, 52)
MENU_ITEMS = (
    ("GBA", "gba", 16),
    ("library", "library", 16),
    ("settings", "settings", 12),
    ("Continue", "continue", 12),
    ("Veyra Store", "store", 12),
)


def interpolate_color(start, end, amount):
    return tuple(round(first + (last - first) * amount) for first, last in zip(start, end))


def flame_points(rect):
    """Return a polygon approximation of the flame mark, scaled to a rectangle."""
    shape = (
        (8.4, 3.1), (8.5, 5.1), (10.8, 5.9), (10.8, 8.7),
        (10.8, 10.9), (9.5, 12.9), (7.8, 12.9), (6.1, 12.9),
        (4.8, 11.5), (4.8, 9.7), (4.8, 7.5), (6.3, 6.6),
        (6.7, 5.1), (7.5, 6.1), (7.8, 6.9), (7.8, 7.8),
        (8.7, 7.1), (9.1, 5.9),
    )
    return [
        (round(rect.x + x / 16 * rect.width), round(rect.y + y / 16 * rect.height))
        for x, y in shape
    ]


def draw_flame(surface, rect, alpha=255):
    flame = pygame.Surface(rect.size, pygame.SRCALPHA)
    local_rect = pygame.Rect(0, 0, *rect.size)
    pygame.draw.polygon(flame, (*ORANGE, alpha), flame_points(local_rect))
    surface.blit(flame, rect.topleft)


def draw_brand_icon(surface):
    rect = pygame.Rect(WIDTH - 26, 10, 16, 16)
    center_x, center_y = rect.center
    border = (
        (center_x, rect.top + 1),
        (rect.right - 1, rect.top + 5),
        (rect.right - 1, rect.bottom - 5),
        (center_x, rect.bottom - 1),
        (rect.left + 1, rect.bottom - 5),
        (rect.left + 1, rect.top + 5),
    )
    pygame.draw.polygon(surface, WHITE, border, width=1)
    draw_flame(surface, rect, alpha=255)


def draw_menu(surface, buttons, delta_ms):
    surface.fill(BLACK)
    draw_flame(surface, pygame.Rect((WIDTH - HEIGHT) // 2, 0, HEIGHT, HEIGHT), alpha=102)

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
    running = True

    while running:
        delta_ms = clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                active_screen = None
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
