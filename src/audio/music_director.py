"""Chooses which background music loop fits what the player is doing, and tells the sound manager.

Menus and every docked screen get the calm station track, open space gets the flight track, and
the danger track takes over while a pirate is hunting the ship. Danger lingers a few seconds
after the threat is gone so the music does not flicker between tracks in a chase."""

from ..states.game_state import GameStates

STATION = "station"
FLIGHT = "flight"
DANGER = "danger"

KEEP = "keep"                    # leave whatever is playing alone (the pause menu)

THREAT_RANGE = 1500.0            # a pirate this close and after you means danger
SAFE_RANGE = 1900.0              # and it is only over once none is this close
DANGER_LINGER = 6.0              # seconds the danger track stays on after the last threat


def track_for_state(state, in_danger=False):
    """The track for a game state: a track name, None for silence, or KEEP."""
    if state == GameStates.PLAYING:
        return DANGER if in_danger else FLIGHT
    if state == GameStates.PAUSED:
        return KEEP
    if state == GameStates.GAME_OVER:
        return None
    return STATION


def is_threatened(ship_position, bandits, radius):
    """Whether any pirate that is hunting or attacking is within `radius` of the ship."""
    from ..entities.bandit import BanditState
    for bandit in bandits:
        if bandit.state in (BanditState.HUNTING, BanditState.ATTACKING):
            if (bandit.position - ship_position).length() <= radius:
                return True
    return False


class MusicDirector:
    def __init__(self):
        self.in_danger = False
        self.linger = 0.0

    def reset(self):
        self.in_danger = False
        self.linger = 0.0

    def update(self, dt, game):
        """Called every frame by the engine: pick the track and let the sound manager fade to it."""
        from .sound_manager import sound_manager
        if not sound_manager.enabled:
            return
        if game.current_state == GameStates.PLAYING:
            from ..combat.combat_manager import combat_manager
            radius = SAFE_RANGE if self.in_danger else THREAT_RANGE
            if is_threatened(game.ship.position, combat_manager.active_bandits, radius):
                self.in_danger = True
                self.linger = DANGER_LINGER
            elif self.in_danger:
                self.linger -= dt
                if self.linger <= 0:
                    self.in_danger = False
        elif game.current_state != GameStates.PAUSED:
            self.reset()

        wanted = track_for_state(game.current_state, self.in_danger)
        if wanted != KEEP:
            sound_manager.set_track(wanted)
        sound_manager.update(dt)


music_director = MusicDirector()
