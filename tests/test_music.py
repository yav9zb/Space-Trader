"""Background music: which loop plays when, how it fades, and that the shipped loops are real files."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import types

import pygame
import pytest
from pygame import Vector2

from src.audio import music_director as md
from src.audio import sound_manager as sm
from src.entities.bandit import BanditState
from src.states.game_state import GameStates


class Bandit:
    def __init__(self, x, state=BanditState.HUNTING):
        self.position = Vector2(x, 0)
        self.state = state


class FakeMusic:
    """Stands in for pygame.mixer.music and records what the manager asks of it."""

    def __init__(self):
        self.calls = []
        self.volume = None
        self.fail_load = False

    def load(self, path):
        if self.fail_load:
            raise pygame.error("no such file")
        self.calls.append(("load", os.path.basename(path)))

    def play(self, loops=0):
        self.calls.append(("play", loops))

    def stop(self):
        self.calls.append(("stop",))

    def set_volume(self, volume):
        self.volume = volume


@pytest.fixture
def manager(monkeypatch):
    fake = FakeMusic()
    monkeypatch.setattr(pygame.mixer, "music", fake)
    from src.settings import game_settings
    monkeypatch.setattr(game_settings, "master_volume", 1.0)
    monkeypatch.setattr(game_settings, "music_volume", 1.0)
    manager = sm.SoundManager()
    manager.enabled = True
    manager.fake = fake
    return manager


def run(manager, seconds, step=0.1):
    for _ in range(int(round(seconds / step))):
        manager.update(step)


# --- which track ----------------------------------------------------------------------------------------

def test_menus_and_docked_screens_get_the_station_track():
    for state in (GameStates.MAIN_MENU, GameStates.TRADING, GameStates.UPGRADES, GameStates.MISSIONS,
                  GameStates.DIALOGUE, GameStates.BASE_CONSTRUCTION, GameStates.SETTINGS, GameStates.LOGBOOK):
        assert md.track_for_state(state) == md.STATION


def test_open_space_gets_flight_and_danger_while_threatened():
    assert md.track_for_state(GameStates.PLAYING) == md.FLIGHT
    assert md.track_for_state(GameStates.PLAYING, in_danger=True) == md.DANGER


def test_pausing_keeps_the_music_and_game_over_goes_quiet():
    assert md.track_for_state(GameStates.PAUSED) == md.KEEP
    assert md.track_for_state(GameStates.GAME_OVER) is None


def test_only_pirates_that_are_after_you_and_close_count_as_a_threat():
    here = Vector2(0, 0)
    assert md.is_threatened(here, [Bandit(1000)], 1500)
    assert md.is_threatened(here, [Bandit(1000, BanditState.ATTACKING)], 1500)
    assert not md.is_threatened(here, [Bandit(1000, BanditState.PATROLLING)], 1500)
    assert not md.is_threatened(here, [Bandit(1000, BanditState.DISABLED)], 1500)
    assert not md.is_threatened(here, [Bandit(1000, BanditState.FLEEING)], 1500)
    assert not md.is_threatened(here, [Bandit(2000)], 1500)
    assert not md.is_threatened(here, [], 1500)


# --- the director -------------------------------------------------------------------------------------------

class FakeSound:
    enabled = True

    def __init__(self):
        self.tracks = []
        self.updates = 0

    def set_track(self, name):
        self.tracks.append(name)

    def update(self, dt):
        self.updates += 1


@pytest.fixture
def director(monkeypatch):
    fake = FakeSound()
    monkeypatch.setattr(sm, "sound_manager", fake)
    from src.combat.combat_manager import combat_manager
    saved = list(combat_manager.active_bandits)
    combat_manager.active_bandits[:] = []
    d = md.MusicDirector()
    d.fake = fake
    d.bandits = combat_manager.active_bandits
    yield d
    combat_manager.active_bandits[:] = saved


def game(state=GameStates.PLAYING):
    return types.SimpleNamespace(current_state=state, ship=types.SimpleNamespace(position=Vector2(0, 0)))


def test_the_director_asks_for_flight_in_quiet_space(director):
    director.update(0.1, game())
    assert director.fake.tracks[-1] == md.FLIGHT
    assert director.fake.updates == 1


def test_a_hunting_pirate_brings_the_danger_track_and_it_lingers(director):
    director.bandits.append(Bandit(800))
    director.update(0.1, game())
    assert director.fake.tracks[-1] == md.DANGER

    director.bandits[:] = []                       # the pirate is gone
    director.update(3.0, game())
    assert director.fake.tracks[-1] == md.DANGER   # still lingering
    director.update(4.0, game())
    assert director.fake.tracks[-1] == md.FLIGHT


def test_a_pirate_at_the_edge_does_not_flicker_the_track(director):
    director.bandits.append(Bandit(1400))
    director.update(0.1, game())
    assert director.in_danger
    director.bandits[0].position = Vector2(1700, 0)    # outside the start range but inside the safe range
    director.update(0.1, game())
    assert director.in_danger and director.linger == md.DANGER_LINGER


def test_pausing_does_not_change_the_track_or_end_danger(director):
    director.bandits.append(Bandit(500))
    director.update(0.1, game())
    count = len(director.fake.tracks)
    director.update(0.1, game(GameStates.PAUSED))
    assert len(director.fake.tracks) == count
    assert director.in_danger


def test_leaving_open_space_clears_danger(director):
    director.bandits.append(Bandit(500))
    director.update(0.1, game())
    director.update(0.1, game(GameStates.TRADING))
    assert director.fake.tracks[-1] == md.STATION
    assert not director.in_danger


# --- the sound manager's fades --------------------------------------------------------------------------------

def test_a_requested_loop_starts_looping_and_fades_in(manager):
    manager.set_track("flight")
    run(manager, 0.1)
    assert ("load", "flight.ogg") in manager.fake.calls
    assert ("play", -1) in manager.fake.calls
    assert manager.current_track == "flight"
    quiet = manager.fake.volume
    run(manager, 3.0)
    assert manager.fake.volume > quiet
    assert manager.fake.volume == pytest.approx(sm.MUSIC_BED)


def test_changing_loops_fades_out_before_the_next_starts(manager):
    manager.set_track("flight")
    run(manager, 3.0)
    manager.fake.calls.clear()
    manager.set_track("danger")
    run(manager, 0.5)
    assert manager.current_track == "flight"           # still fading out, not cut
    assert manager.fake.calls == []
    assert 0 < manager.fake.volume < sm.MUSIC_BED
    run(manager, 1.5)
    assert manager.current_track == "danger"
    assert manager.fake.calls == [("stop",), ("load", "danger.ogg"), ("play", -1)]


def test_asking_for_the_loop_already_playing_does_nothing(manager):
    manager.set_track("station")
    run(manager, 3.0)
    manager.fake.calls.clear()
    manager.set_track("station")
    run(manager, 2.0)
    assert manager.fake.calls == []


def test_silence_stops_the_loop(manager):
    manager.set_track("flight")
    run(manager, 3.0)
    manager.set_track(None)
    run(manager, 2.0)
    assert manager.current_track is None
    assert manager.fake.calls[-1] == ("stop",)


def test_a_jingle_ducks_the_loop_and_it_comes_back(manager):
    manager.set_track("flight")
    run(manager, 3.0)
    full = manager.fake.volume
    manager.music["mission_complete"] = types.SimpleNamespace(play=lambda: None, set_volume=lambda v: None)
    manager.play_music("mission_complete")
    run(manager, 1.0)
    assert manager.fake.volume == pytest.approx(full * sm.DUCK_LEVEL)
    run(manager, 4.0)
    assert manager.fake.volume == pytest.approx(full)


def test_the_music_volume_setting_and_zero_both_apply(manager, monkeypatch):
    from src.settings import game_settings
    manager.set_track("flight")
    run(manager, 3.0)
    monkeypatch.setattr(game_settings, "music_volume", 0.5)
    manager.apply_volumes()
    assert manager.fake.volume == pytest.approx(0.5 * sm.MUSIC_BED)
    monkeypatch.setattr(game_settings, "music_volume", 0.0)
    manager.apply_volumes()
    assert manager.fake.volume == 0.0


def test_a_missing_loop_is_given_up_quietly(manager):
    manager.fake.fail_load = True
    manager.set_track("flight")
    run(manager, 0.5)
    assert manager.current_track is None and manager.wanted_track is None
    run(manager, 1.0)                                  # and it does not keep retrying


def test_an_unknown_track_name_means_silence(manager):
    manager.set_track("nonsense")
    assert manager.wanted_track is None


def test_a_disabled_mixer_does_nothing(manager):
    manager.enabled = False
    manager.set_track("flight")
    run(manager, 1.0)
    assert manager.fake.calls == []


# --- the shipped files ------------------------------------------------------------------------------------------

def test_every_loop_ships_and_is_streamed_not_preloaded():
    for name in sm.LOOP_TRACKS:
        path = os.path.join(sm.MUSIC_DIR, f"{name}.ogg")
        assert os.path.getsize(path) > 100_000, f"{name}.ogg missing or tiny"
    fresh = sm.SoundManager()
    if fresh.enabled:
        assert not set(fresh.music) & set(sm.LOOP_TRACKS)
        assert {"mission_complete", "game_over"} <= set(fresh.music)


def test_the_real_mixer_can_open_every_loop():
    if not sm.sound_manager.enabled:
        pytest.skip("no audio device")
    for name in sm.LOOP_TRACKS:
        pygame.mixer.music.load(os.path.join(sm.MUSIC_DIR, f"{name}.ogg"))
    pygame.mixer.music.unload()


# --- through the real engine ---------------------------------------------------------------------------------------

class Clock:
    def get_time(self): return 100
    def tick(self, *a): return 16
    def get_fps(self): return 60.0


def test_the_real_game_follows_the_player_from_flight_to_danger_to_the_shops(tmp_path, monkeypatch):
    from src.engine.game_engine import GameEngine
    from src.combat.combat_manager import combat_manager
    from src.legacy import legacy

    monkeypatch.setattr(legacy, "path", str(tmp_path / "legacy.json"))
    monkeypatch.setattr(legacy, "loaded", False)
    game = GameEngine()
    game.clock = Clock()
    game.create_new_universe(seed=7)
    game.change_state(GameStates.PLAYING)
    for group in (combat_manager.active_bandits, combat_manager.active_patrols,
                  combat_manager.active_asteroids, combat_manager.active_black_holes):
        group[:] = []
    md.music_director.reset()

    def frame(count=1):
        for _ in range(count):
            game.update()

    try:
        frame(2)
        assert sm.sound_manager.wanted_track == md.FLIGHT

        from src.entities.bandit import BanditShip
        pirate = BanditShip(Vector2(game.ship.position) + Vector2(600, 0))
        pirate.state = BanditState.HUNTING
        combat_manager.active_bandits.append(pirate)
        frame(2)
        assert sm.sound_manager.wanted_track == md.DANGER

        combat_manager.active_bandits[:] = []
        frame(2)
        game.change_state(GameStates.TRADING, game.universe.stations[0])
        frame(2)
        assert sm.sound_manager.wanted_track == md.STATION
        assert not md.music_director.in_danger

        game.change_state(GameStates.MAIN_MENU)
        frame(2)
        assert sm.sound_manager.wanted_track == md.STATION
    finally:
        combat_manager.active_bandits[:] = []
        md.music_director.reset()
        sm.sound_manager.set_track(None)
        sm.sound_manager.update(5.0)
