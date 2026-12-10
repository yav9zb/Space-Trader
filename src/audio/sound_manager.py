"""Loads and plays sound effects and music stingers, applying settings volumes."""

import os
import glob
import pygame

from ..paths import get_resource_path

SFX_DIR = get_resource_path(os.path.join("assets", "audio", "sfx"))
MUSIC_DIR = get_resource_path(os.path.join("assets", "audio", "music"))


# Background music loops, streamed from disk one at a time (the stingers beside them are loaded whole)
LOOP_TRACKS = ("station", "flight", "danger")
MUSIC_BED = 0.8             # the loops sit a little under the sound effects
FADE_OUT_SECONDS = 1.2      # a track fades out this fast before the next fades in
FADE_IN_SECONDS = 2.0
DUCK_LEVEL = 0.3            # the music drops to this while a jingle plays
DUCK_SECONDS = 3.0
DUCK_EASE_SECONDS = 0.5     # how long the music takes to sit back for a jingle, and to come up again


HEARD_FULL = 700.0          # a sound this close to the listener plays at full volume
HEARD_FAR = 2600.0          # and one this far is not heard at all


def loudness(distance: float) -> float:
    """How loud a sound is at this distance from the listener, 0 to 1."""
    if distance <= HEARD_FULL:
        return 1.0
    if distance >= HEARD_FAR:
        return 0.0
    return 1.0 - (distance - HEARD_FULL) / (HEARD_FAR - HEARD_FULL)


class SoundManager:
    """Central place for playing sfx/music. Safe to call even if audio init fails."""

    def __init__(self):
        self.enabled = False
        self.sfx = {}
        self.music = {}
        self.loop_channels = {}  # name -> pygame.mixer.Channel
        self.listener = None     # where the player is, so sounds made far away are quieter
        self.wanted_track = None  # the loop the music director wants
        self.current_track = None  # the loop that is actually playing
        self.track_level = 0.0   # 0 to 1: fades the current loop in and out
        self.duck_timer = 0.0    # while above zero, a jingle is playing and the loop sits back
        self.duck_level = 1.0    # eases down to DUCK_LEVEL while ducked, so the volume never jumps
        self._init_mixer()
        self._load_sounds()

    def _init_mixer(self):
        try:
            pygame.mixer.init()
            self.enabled = True
        except pygame.error as e:
            print(f"Audio disabled: {e}")
            self.enabled = False

    def _load_sounds(self):
        if not self.enabled:
            return

        for path in glob.glob(os.path.join(SFX_DIR, "*.ogg")):
            name = os.path.splitext(os.path.basename(path))[0]
            try:
                self.sfx[name] = pygame.mixer.Sound(path)
            except pygame.error as e:
                print(f"Failed to load sfx {path}: {e}")

        for path in glob.glob(os.path.join(MUSIC_DIR, "*.ogg")):
            name = os.path.splitext(os.path.basename(path))[0]
            if name in LOOP_TRACKS:
                continue
            try:
                self.music[name] = pygame.mixer.Sound(path)
            except pygame.error as e:
                print(f"Failed to load music {path}: {e}")

        self.apply_volumes()

    def apply_volumes(self):
        """Re-apply current settings volumes to all loaded sounds."""
        if not self.enabled:
            return

        try:
            from ..settings import game_settings
        except ImportError:
            from settings import game_settings

        master = game_settings.master_volume
        sfx_vol = master * game_settings.sfx_volume
        music_vol = master * game_settings.music_volume

        for sound in self.sfx.values():
            sound.set_volume(sfx_vol)
        for sound in self.music.values():
            sound.set_volume(music_vol)
        self._apply_track_volume()

    def play(self, name: str, position=None):
        """Play a one-shot sound effect by name (no-op if missing or disabled). With a world
        `position`, it is quieter the farther it is from the listener, and silent when far enough."""
        if not self.enabled:
            return
        sound = self.sfx.get(name)
        if not sound:
            return
        volume = 1.0
        if position is not None and self.listener is not None:
            volume = loudness((position - self.listener).length())
            if volume <= 0.02:
                return
        channel = sound.play()
        if channel is not None and volume < 1.0:
            channel.set_volume(volume)

    def play_music(self, name: str):
        """Play a one-shot music stinger by name; the background loop sits back while it plays."""
        if not self.enabled:
            return
        sound = self.music.get(name)
        if sound:
            sound.play()
            self.duck_timer = DUCK_SECONDS

    # --- background music loops ---------------------------------------------------------------------------

    def set_track(self, name):
        """Ask for a background loop (or None for silence). It fades over from the current one."""
        self.wanted_track = name if name in LOOP_TRACKS else None

    def update(self, dt: float):
        """Fade the background loop towards what is wanted. Called every frame."""
        if not self.enabled:
            return
        self.duck_timer = max(0.0, self.duck_timer - dt)
        goal = DUCK_LEVEL if self.duck_timer > 0 else 1.0
        step = dt / DUCK_EASE_SECONDS
        self.duck_level = min(goal, self.duck_level + step) if goal > self.duck_level else max(goal, self.duck_level - step)
        if self.current_track != self.wanted_track:
            self.track_level -= dt / FADE_OUT_SECONDS
            if self.track_level <= 0.0:
                self.track_level = 0.0
                self._stop_track()
                if self.wanted_track:
                    self._start_track(self.wanted_track)
        else:
            self.track_level = min(1.0, self.track_level + dt / FADE_IN_SECONDS)
        self._apply_track_volume()

    def _start_track(self, name):
        path = os.path.join(MUSIC_DIR, f"{name}.ogg")
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(0.0)
            pygame.mixer.music.play(loops=-1)
            self.current_track = name
        except pygame.error as e:
            print(f"Failed to play music {path}: {e}")
            self.current_track = None
            self.wanted_track = None

    def _stop_track(self):
        if self.current_track is not None:
            pygame.mixer.music.stop()
        self.current_track = None

    def _apply_track_volume(self):
        if not self.enabled or self.current_track is None:
            return
        try:
            from ..settings import game_settings
        except ImportError:
            from settings import game_settings
        volume = game_settings.master_volume * game_settings.music_volume * MUSIC_BED * self.track_level
        volume *= self.duck_level
        pygame.mixer.music.set_volume(max(0.0, min(1.0, volume)))

    def play_loop(self, name: str):
        """Start looping a sound effect if it isn't already looping."""
        if not self.enabled or name in self.loop_channels:
            return
        sound = self.sfx.get(name)
        if sound:
            channel = sound.play(loops=-1)
            if channel:
                self.loop_channels[name] = channel

    def stop_loop(self, name: str):
        """Stop a looping sound effect if it's playing."""
        channel = self.loop_channels.pop(name, None)
        if channel:
            channel.stop()


# Global sound manager instance
sound_manager = SoundManager()
