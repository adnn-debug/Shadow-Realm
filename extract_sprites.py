import os
import pygame


class SpriteAnimation:
    """Reusable delta-time sprite animation player."""

    def __init__(self, frames, fps=36.0, loop=False):
        self.frames = frames or []
        self.fps = max(1.0, float(fps))
        self.loop = loop
        self.current_index = 0
        self.timer = 0.0
        self.playing = False

    def start(self):
        self.current_index = 0
        self.timer = 0.0
        self.playing = True

    def stop(self):
        self.current_index = 0
        self.timer = 0.0
        self.playing = False

    def update(self, dt):
        if not self.playing or len(self.frames) <= 1:
            return

        self.timer += dt
        frame_duration = 1.0 / self.fps

        while self.timer >= frame_duration:
            self.timer -= frame_duration
            self.current_index += 1
            if self.current_index >= len(self.frames):
                if self.loop:
                    self.current_index = 0
                else:
                    self.current_index = 0
                    self.playing = False
                    break

    def get_frame(self, facing=1):
        if not self.frames:
            return None
        frame = self.frames[self.current_index]
        if facing < 0:
            return pygame.transform.flip(frame, True, False)
        return frame


def load_strip_frames(path, frame_w=128, frame_h=128, num_frames=19, scale_to=(140, 140)):
    """Load a horizontal sprite strip into a list of scaled Surfaces."""
    if not os.path.isfile(path):
        return []
    try:
        strip = pygame.image.load(path).convert_alpha()
    except pygame.error as error:
        print(f"Could not load strip {path}: {error}")
        return []

    frames = []
    sheet_w, sheet_h = strip.get_size()
    actual_frames = min(num_frames, sheet_w // frame_w)

    for i in range(actual_frames):
        rect = pygame.Rect(i * frame_w, 0, frame_w, min(frame_h, sheet_h))
        frame = pygame.Surface((frame_w, frame_h), pygame.SRCALPHA)
        frame.blit(strip, (0, 0), rect)
        if scale_to:
            frame = pygame.transform.smoothscale(frame, scale_to)
        frames.append(frame)

    return frames


def load_row_from_sheet(sheet_path, row_index, frame_w=128, frame_h=128, num_frames=19, scale_to=(140, 140)):
    """Slice a single row directly from the 6-row sprite sheet."""
    if not os.path.isfile(sheet_path):
        return []
    try:
        sheet = pygame.image.load(sheet_path).convert_alpha()
    except pygame.error as error:
        print(f"Could not load sheet {sheet_path}: {error}")
        return []

    sheet_w, sheet_h = sheet.get_size()
    y = row_index * frame_h
    if y + frame_h > sheet_h:
        return []

    frames = []
    actual_frames = min(num_frames, sheet_w // frame_w)

    for i in range(actual_frames):
        rect = pygame.Rect(i * frame_w, y, frame_w, frame_h)
        frame = pygame.Surface((frame_w, frame_h), pygame.SRCALPHA)
        frame.blit(sheet, (0, 0), rect)
        if scale_to:
            frame = pygame.transform.smoothscale(frame, scale_to)
        frames.append(frame)

    return frames