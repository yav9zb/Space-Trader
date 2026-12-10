# Space Trader

A 2D space trading and exploration game with a story. Haul cargo between stations, fight pirates, build a base that works while you fly, and follow a dead trader's coded ledger across a procedurally generated galaxy. Built with Python and pygame; runs on macOS, Windows and Linux.

**Status: beta.** The whole game is playable from first launch to the ending, and it is covered by over a thousand automated tests, but it is still being tuned. Expect rough edges and please [open an issue](https://github.com/yav9zb/Space-Trader/issues) for anything you hit.

| | |
|---|---|
| ![Flying](docs/screenshots/flight.png) | ![Trading](docs/screenshots/trading.png) |
| ![The story](docs/screenshots/story.png) | ![Your base](docs/screenshots/base.png) |

## Play it

Download the latest build for your system from the [Releases page](https://github.com/yav9zb/Space-Trader/releases), unzip it, and run it. No Python needed.

- **macOS:** open `Space Trader.app`. The builds are not code-signed, so if macOS refuses to open it, right-click the app and choose Open.
- **Windows:** run `Space Trader.exe` from the unzipped folder. If SmartScreen warns about an unknown publisher, choose More info, then Run anyway.
- **Linux:** run the `Space Trader` executable from the unzipped folder.

Only the macOS build has been played by hand on a real machine so far. The Windows and Linux builds pass the automated build and tests but have had far less real-world use, so reports from those systems are especially welcome.

## Your first ten minutes

(Keys shown are the default right-handed scheme; the Controls table below lists both.)

1. Start a new game. You begin in a safe starting area with a small ship, 1,000 credits and a station close by.
2. Fly up to a station and slow down. You dock automatically at a safe speed (or press the dock key).
3. Open Trading (T) and buy goods that are cheap here. Open the Mission Board (M) for easy early money: deliveries and exploration contracts.
4. Dock at another station and sell. Different stations pay different prices, so watch the margins.
5. Dock at the station with Dock Master Hale and press Talk (N). That starts the story campaign and your first missions.
6. Spend profits on upgrades (U) and, when you can afford 4,000 credits, found a base with B in open space.

Onboarding hints appear the first time you meet each system and can be dismissed.

## What is in the game

**Trading and exploration.** An endless procedurally generated universe of Trading, Military, Mining, Research and Shipyard stations, planets, asteroid fields, debris and black holes. More than 15 commodities with prices that differ by station and drift over time, plus regional events (pirate raids, shortages, embargoes) that move markets.

**A story campaign.** A prologue and four acts across 16 missions and six named contacts: the ledger, the Guild's secret, a border war, and the signal at the edge of the map. You choose between exposing the Guild, joining it, or staying independent, and the game has six different endings. Finish it and carry a legacy perk into New Game+. The Logbook in the pause menu tracks the story, the people you have met, and your standing with each faction.

**Missions.** Nine mission types: delivery, trading contracts, supply runs, emergency delivery, exploration, escort, bounty, smuggling and liberation (destroy a pirate stronghold to free a region). Reputation (Rookie to Legend) and separate standing with each faction decide what you are offered.

**Factions and consequences.** The Trade Guild, Independents and Pirate Territory control different sectors with different prices, patrols and dangers. Guild stations inspect for contraband; pirate markets pay a premium for it. Anger a faction far enough and its stations bar you and its patrols attack on sight. Borders can change permanently as you play.

**Combat.** Four pirate types (Scout, Fighter, Heavy, Boss) with their own AI, four weapons (Laser, Plasma, Missile, Railgun), destructible asteroids, radiation zones and black holes. Guild patrols hunt bandits and a Captain can call them in as backup.

**Your ship.** Five upgrade lines (Cargo, Engine, Hull, Scanner, Stealth) with four tiers each, an afterburner, a cloak, and repairs at stations.

**Your own base.** Found a base in open space and build power generators, storage, mining facilities, refineries, factories, turrets, a Service Bay and a Trade Hub. It mines, refines and manufactures on its own while you fly. Pirates raid it and turrets defend it; a Service Bay refuels and repairs your ship; a Trade Hub sells the base's goods for credits. Up to three bases, all saved with the game.

**Sound.** Sound effects for weapons, engines, docking and menus, which get quieter with distance, and three background music loops that change as you go from the menus to open space to a fight.

**Options.** Five difficulty levels from Peaceful to Extreme (Extreme is permadeath), two control schemes (right-handed WASD or left-handed arrows), adjustable docking (turn auto-docking off or set its speed limit), display modes and HUD scale, volume sliders, multiple save slots with autosave, and 19 achievements.

## Controls

Two control schemes are available (Settings > Controls) - the exact bindings for whichever scheme you're using are always visible there under "Show Controls". Defaults:

| Action | Right-Handed (WASD) | Left-Handed (Arrows) |
|---|---|---|
| Thrust / Rotate / Brake | W / A+D / S | Up / Left+Right / Down |
| Fire weapons | Space | Right Ctrl |
| Afterburner (hold) | Left Shift | Right Shift |
| Dock / Undock | X / Z | F / G |
| Trading / Upgrades / Missions / Talk (when docked) | T / U / M / N | X / C / V / Z |
| Cloak / Repair | C / R | E / Q |
| Call for backup (Captain rank) | H | H |
| Base (found, build, storage) | B | B |
| Toggle large map | Tab | Tab |
| Pause | Esc | Esc |

**F4** toggles the developer view overlay (FPS, ship position, docking/camera debug info) regardless of control scheme.

### Menus
- **UP/DOWN**: Navigate options
- **LEFT/RIGHT**: Adjust values (in settings)
- **ENTER**: Select/confirm
- **ESC**: Go back

## Run from source

### Prerequisites
- Python 3.13 (developed and tested against this version; earlier 3.x versions likely work but aren't verified)
- pip

### Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/yav9zb/Space-Trader.git
   cd Space-Trader
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Run the game:
   ```bash
   python launcher.py
   ```

### Building a standalone executable

```bash
pip install -r requirements-build.txt
pyinstaller spacetrader.spec
```

Produces a standalone build in `dist/` (`Space Trader.app` on macOS, an exe + folder on Windows/Linux). See `spacetrader.spec` for details.

## Architecture

### Core Systems
- **Game Engine** (`src/engine/game_engine.py`): Main game loop and state management
- **State Management** (`src/states/game_state.py`): Menu, playing, paused, trading, upgrades, missions states
- **Universe** (`src/universe.py`): Procedural generation and spatial partitioning
- **Camera** (`src/camera.py`): Multiple camera modes with smooth following
- **Settings** (`src/settings.py`): Configuration management with persistence

### Entity System
- **Ship** (`src/entities/ship.py`): Player-controlled vessel with physics and upgrade system
- **Station** (`src/entities/station.py`): Trading posts and service stations
- **Planet** (`src/entities/planet.py`): Procedural planets with unique features
- **Debris** (`src/entities/debris.py`): Space debris and obstacles
- **Bandit** (`src/entities/bandit.py`): Enemy ships with AI behaviors
- **Asteroid** (`src/entities/asteroid.py`): Hazardous space rocks with special types
- **Black Hole** (`src/entities/black_hole.py`): Gravitational hazards with event horizons

### Combat System
- **Combat Manager** (`src/combat/combat_manager.py`): Handles all combat interactions
- **Weapon System** (`src/combat/weapons.py`): Projectile weapons and firing mechanics
- **Respawn System** (`src/systems/respawn_system.py`): Ship destruction and revival

### Trading & Economy
- **Commodity System** (`src/trading/commodity.py`): Tradeable goods and categories
- **Market System** (`src/trading/market.py`): Dynamic pricing and station inventories
- **Cargo Hold** (`src/trading/cargo.py`): Inventory management with mission tracking

### Mission System
- **Mission Manager** (`src/missions/mission_manager.py`): Mission generation and tracking
- **Mission Types** (`src/missions/mission_types.py`): Base mission classes and structures
- **Specific Missions** (`src/missions/specific_missions.py`): Implementation of mission types

### Story and Factions
- **Factions** (`src/factions.py`): Deterministic faction control over the sector grid, plus price/spawn multipliers
- **Economy Events** (`src/economy_events.py`) and **Smuggling** (`src/smuggling.py`): Timed regional market effects, and Guild cargo inspections
- **Story State** (`src/story/story_state.py`): Saved campaign flags, chapter, contact placements, and event counts
- **Dialogue** (`src/story/dialogue.py`, `src/story/dialogue_data.py`): Choice/requirement/effect engine and the authored conversations
- **Story Missions** (`src/story/chapters.py`, `objectives.py`, `story_missions.py`): Authored missions as data (stages, waypoints, effects) run as normal missions
- **Contacts** (`src/story/npcs.py`, `src/story/director.py`): Named station contacts and where they are placed
- **Campaign content** (`src/story/chapters_acts.py`, `src/story/dialogue_acts.py`, `src/story/lore.py`): Acts 1-4 as data
- **Endings and New Game+** (`src/story/endings.py`, `src/states/victory_state.py`, `src/legacy.py`): The ending screen and legacy perks
- **Achievements** (`src/achievements.py`): Conditions over saved story state; unlocks persist in `legacy.json`
- **Logbook** (`src/story/logbook.py`): Content for the Logbook screen

### Player Bases
- **Base Entity** (`src/base_building/base_entity.py`): modules, power, production recipes, turrets, Service Bay and Trade Hub
- **Base Manager** (`src/base_building/base_manager.py`): founding, saving, raids and ship servicing
- **Trade Hub** (`src/base_building/trade.py`): selling a base's goods, with prices that sag as you sell
- **Base Screen** (`src/states/base_construction_state.py`): the Build, Storage, Production and Trade tabs

### Ship Systems
- **Upgrade System** (`src/upgrades/`): Ship improvement and enhancement systems
- **Cloaking System** (`src/systems/cloaking_system.py`): Stealth mechanics
- **Repair System** (`src/systems/repair_system.py`): Ship maintenance and healing

### User Interface
- **Enhanced HUD** (`src/ui/hud/enhanced_hud.py`): Multi-panel status display
- **Large Map** (`src/ui/large_map.py`): Universe overview interface
- **Minimap** (`src/ui/minimap.py`): Real-time local area display
- **Menu Style** (`src/ui/menu_style.py`): Shared starfield-background/panel styling used across every menu screen (main menu, trading, missions, upgrades, save/load, settings)

### Audio & Difficulty
- **Sound Manager** (`src/audio/sound_manager.py`): Loads and plays sfx/music, streams and fades the background loops, applies volume settings
- **Music Director** (`src/audio/music_director.py`): Picks the calm, flying or danger loop from the game state and nearby pirates
- **Difficulty Manager** (`src/difficulty/difficulty_manager.py`): The 5 difficulty levels and their gameplay multipliers

### Platform / Packaging
- **Paths** (`src/paths.py`): Resolves settings/saves/logs/assets correctly whether running from source or as a packaged build
- **Steam** (`src/steam/steam_manager.py`): Optional Steamworks scaffolding, safe no-op without the real SDK - see [STEAM_RELEASE_CHECKLIST.md](STEAM_RELEASE_CHECKLIST.md)

## Development

### Running Tests
```bash
source venv/bin/activate
pip install -r requirements-dev.txt  # pytest isn't in the base requirements.txt
python -m pytest -v
```

The tests never touch your own saves or New Game+ file; they are pointed at a temporary folder (see `tests/conftest.py`).

### Testing the late story

Reaching Acts 3 and 4 by hand takes a lot of play. To jump straight to an act, write a save positioned there and load it in the game:

```bash
./venv/bin/python scripts/make_debug_save.py --stage act4 --path join
```

Stages are `act1`, `act2`, `act3` (just before the choice), `act4` and `finale`; `--path` (`expose`, `join`, `independent`) matters from `act4` on. The save is written to your normal saves folder as `debug_<stage>_<path>`, then use Load Game.

### Project Structure
```
space_trader/
├── src/
│   ├── engine/          # Core game engine
│   ├── entities/        # Game objects (ship, stations, planets, enemies)
│   ├── states/          # Game state management
│   ├── ui/              # User interface components
│   ├── trading/         # Economy and commodity systems
│   ├── missions/        # Mission system
│   ├── combat/          # Combat mechanics
│   ├── upgrades/        # Ship upgrade system
│   ├── systems/         # Ship systems (cloak, repair, etc.)
│   ├── docking/         # Docking mechanics
│   ├── base_building/   # Player bases, raids and the trade hub
│   ├── story/           # Campaign, dialogue and contacts
│   ├── audio/           # Sound effects and music
│   ├── difficulty/      # Difficulty levels
│   ├── steam/           # Optional Steamworks scaffolding
│   ├── camera.py        # Camera system
│   ├── settings.py      # Configuration management
│   ├── paths.py         # Settings/saves/logs/assets path resolution
│   └── universe.py      # Universe generation
├── assets/              # Audio, fonts, icons (bundled into packaged builds)
├── docs/screenshots/    # Images used in this README
├── tests/               # Unit tests (pytest)
├── scripts/             # Dev tooling (icon generation, debug saves)
├── spacetrader.spec     # PyInstaller build spec
├── requirements.txt        # Runtime dependencies
├── requirements-dev.txt    # + test dependencies
└── requirements-build.txt  # + packaging dependencies (PyInstaller)
```

`saves/` and `settings.json` are created at runtime (gitignored - they're
per-player state, not project source; see `src/paths.py` for where they
land in a packaged build).

## Gameplay Guide

### Combat
- Enemy bandit ships (4 types: Scout, Fighter, Heavy, Boss) will attack on sight
- Fire weapons to fight back or clear hazardous asteroids
- Different weapon types have varying damage, range, and energy costs
- Avoid or destroy hazardous asteroids
- Stay away from black holes - they're extremely dangerous
- Purchase stealth systems to avoid detection
- Use repair systems to maintain your ship's hull

### Trading Strategy
- Buy low at production stations, sell high at consumption stations
- Mining stations often have cheap metals
- Research stations pay well for technology
- Monitor market prices and station inventories
- Mission commodities are tracked separately from regular cargo

### Ship Progression
- Earn credits through trading and missions
- Purchase upgrades in categories: Cargo, Engine, Hull, Scanner, Stealth
- Each category has 4 tiers of improvements
- Higher tier upgrades require previous tiers
- Specialized stations offer discounts on certain upgrade types

## Known Issues / Beta Notes

- **Balance is still being tuned.** Prices, raid frequency and base production rates are first estimates. If something feels far too slow, too easy or too punishing, that is exactly the feedback that helps.
- **The music is new and untested by ear on real machines.** Three generated loops (calm, flying, danger) follow what you are doing; if you find them too loud, too repetitive or just wrong, the Music Volume slider in Settings > Audio turns them down or off, and feedback on them is welcome.
- **Windows and Linux builds have had little real-world play** - see "Play it" above.
- **Steam integration is unverified scaffolding**, not a tested integration. See [STEAM_RELEASE_CHECKLIST.md](STEAM_RELEASE_CHECKLIST.md).
- Found something else? [Open an issue](https://github.com/yav9zb/Space-Trader/issues).

## License

All rights reserved. This is a commercial project in development; source code is not licensed for reuse or redistribution. Bug reports and feedback during the beta are welcome via GitHub Issues - this isn't an open-source contribution model (no PRs), just a request for testing help.

## Acknowledgments

- Built with [Pygame](https://www.pygame.org/)
- Inspired by classic space trading games like Elite and Escape Velocity
- Background music loops: generated by `scripts/generate_music.py`, original to this project
- Sound effects and jingles: [Kenney.nl](https://kenney.nl/) (CC0 / public domain) - Sci-Fi Sounds, Interface Sounds, and Music Jingles packs
- Font: Exo 2 by The Exo 2 Project Authors, under the SIL Open Font License 1.1 (`assets/fonts`; license in `assets/licenses/exo2_OFL.txt`)
