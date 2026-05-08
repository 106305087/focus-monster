from __future__ import annotations

import os


class AudioPlayer:
    def __init__(self) -> None:
        self._ready = False
        try:
            import pygame
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self._pygame = pygame
            self._ready = True
        except Exception as e:
            print(f"[AudioPlayer] Failed to init pygame.mixer: {e}")

    def play(self, path: str, volume: float = 0.8) -> None:
        if not self._ready or not os.path.exists(path):
            return
        try:
            self._pygame.mixer.music.load(path)
            self._pygame.mixer.music.set_volume(max(0.0, min(1.0, volume)))
            self._pygame.mixer.music.play()
        except Exception as e:
            print(f"[AudioPlayer] Playback error: {e}")

    def stop(self) -> None:
        if not self._ready:
            return
        try:
            self._pygame.mixer.music.stop()
        except Exception:
            pass
