import os
import math
import pygame
from sprite_animation import resolve_assets_root


class ForestEnvironment:
    """Loads and draws backgrounds for every UI screen and all 5 combat realms."""

    def __init__(self, width, height):
        self.width = width
        self.height = height

        base_dir = os.path.dirname(os.path.abspath(__file__))
        assets_root = resolve_assets_root(base_dir)
        environment_dir = os.path.join(assets_root, "environment")

        bg_candidates = {
            "realm_1": ("background.png.png", "background.png", "bg_realm_1.png", "bg_realm_1.jpg"),
            "realm_2": ("bg_realm_2.png", "bg_realm_2.png.png", "bg_realm_2.jpg", "bg_realm_2.webp"),
            "realm_3": ("bg_realm_3.png", "bg_realm_3.png.png", "bg_realm_3.jpg", "bg_realm_3.webp"),
            "realm_4": ("bg_realm_4.png", "bg_realm_4.png.png", "bg_realm_4.jpg", "bg_realm_4.webp"),
            "realm_5": ("bg_realm_5.png", "bg_realm_5.png.png", "bg_realm_5.jpg", "bg_realm_5.webp"),
            "menu": ("bg_menu.png", "bg_menu.png.png", "bg_menu.jpg", "bg_menu.webp"),
            "levels": ("bg_levels.png", "bg_levels.png.png", "bg_levels.jpg", "bg_levels.webp"),
            "armory": ("bg_armory.png", "bg_armory.png.png", "bg_armory.jpg", "bg_armory.webp"),
            "profile": ("bg_profile.png", "bg_profile.png.png", "bg_profile.jpg", "bg_profile.webp"),
        }

        self.backgrounds = {}
        for key, names in bg_candidates.items():
            for filename in names:
                path = os.path.join(environment_dir, filename)
                if os.path.isfile(path):
                    try:
                        loaded = pygame.image.load(path).convert()
                        self.backgrounds[key] = pygame.transform.smoothscale(
                            loaded, (self.width, self.height)
                        )
                        print(f"Background [{key}] loaded: {filename}")
                        break
                    except pygame.error as error:
                        print(f"Could not load background {path}: {error}")

        self.background = self.backgrounds.get("realm_1")
        if not self.backgrounds:
            print("No backgrounds found. Checked:", environment_dir)

    def draw(self, screen, offset_x=0, offset_y=0, ticks=0, key="realm_1"):
        bg = self.backgrounds.get(key) or self.background
        if bg is not None:
            screen.blit(bg, (offset_x, offset_y))
        else:
            screen.fill((15, 20, 35))

        if key == "realm_1":
            glow_radius = int(38 + 6 * math.sin(ticks * 0.004))
            glow_surf = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (255, 185, 70, 32), (glow_radius, glow_radius), glow_radius)
            screen.blit(glow_surf, (132 - glow_radius + offset_x, 214 - glow_radius + offset_y))