# Camera framework

Client-side third-person, first-person, combat, lock-on and cinematic camera for R6 characters. It layers on top of Roblox's
default camera scripts: they still read mouse, touch and gamepad look input, and `Director` is the only script that writes the result.

`CameraClient` starts it once per session, so it survives respawns. To switch it off, disable `CameraClient`; the default camera returns.
While any script sets `CameraType` to something other than Custom, Follow or Track, the framework lets go, and it takes over again afterwards.

## Controls

| Action | Keyboard and mouse | Gamepad | Touch |
|---|---|---|---|
| Mouse lock (camera-facing movement) | Left Ctrl | | |
| Lock on / release | Middle mouse, T | R3 | Lock |
| Previous / next target | Z / X | D-pad left / right | |
| Swap shoulder (when not locked on) | X | D-pad right | Side |
| First person | V, or zoom all the way in | D-pad up | Pinch in |
| Zoom | Wheel, I / O | | Pinch |
| Camera settings | K or the Camera button | D-pad down | Camera button |
| Skip a cinematic | Enter | Y | |
| Test bench (Studio only) | ] | | |

## Settings

Effect level (Low, Medium, High, Cinematic), sensitivity, invert Y, distance, shake, head bob, inertia, cinematic effects, combat assistance,
dynamic field of view, first person and reduced motion. Reduced motion follows the player's Roblox accessibility setting by default.

Settings last for the session. To keep them, save `Settings.serialize()` and pass the result to `Settings.load()` on join.

## API

```lua
local Camera = require(game.ReplicatedStorage.CameraFramework.Director)

Camera.combat("HeavyHit", { Intensity = 1 })        -- any name in Config.Events
Camera.bindTrack(track, { Hit = "HeavyAttack" })    -- fire events from animation markers; returns an unbind function
Camera.setCombat(true)                              -- hold combat framing; events also hold it for a few seconds
Camera.shake("Explosion", { Position = position })  -- any name in Config.Shakes, or your own preset table
Camera.lockOn(model)   Camera.releaseLock()   Camera.switchTarget(1)
Camera.setBoss(model)  Camera.setBoss(nil)          -- frame a giant without locking on
Camera.look(yaw, pitch)                             -- after a spawn, teleport or door
Camera.setMouseLock(on)   Camera.setFirstPerson(on)   Camera.setShoulder(-1)
```

Signals: `ModeChanged`, `TargetChanged`, `CinematicStarted`, `CinematicEnded`, `GateStateChanged`, `Hitstop`.
`Hitstop` only asks: animation code decides whether to pause its tracks.

Losing health plays `DamageTaken` by itself unless combat code has just sent that event.

### Tags

| Tag | Put it on | Effect |
|---|---|---|
| `CameraTarget` | Enemy model or part | Can be locked on to |
| `DungeonGate` | Gate part with a `State` attribute (`Stable` or `Unstable`) and optional `Radius` | Widens the view nearby; an unstable gate also vibrates |
| `CameraIgnore` | Solid part | The camera passes through it |

Anything else with `CanCollide` blocks the camera, including invisible parts, because the city's walls are invisible colliders.
Tag invisible gameplay barriers `CameraIgnore` if the camera should not stop at them.

## Cinematics

The seven story hooks are empty until game code registers a shot, so nothing plays by accident:

```lua
Camera.registerCinematic("BossIntroduction", function(boss)
	return {
		Name = "Gatekeeper", Priority = "Boss", Anchor = boss, LookAt = boss, Letterbox = true,
		Keys = {
			{ Time = 0, Position = Vector3.new(-8, 2, -30), FieldOfView = 55 },
			{ Time = 3, Position = Vector3.new(6, 6, -24), FieldOfView = 68 },
		},
		Events = { { Time = 1, Shake = "BossFootstep" } },
	}
end)
Camera.trigger("BossIntroduction", bossModel)
```

Hooks: `PlayerAwakening`, `FirstGateActivation`, `DungeonEntrance`, `BossIntroduction`, `MajorSkill`, `BossDefeat`, `QuestDiscovery`.
`Camera.play(sequence)` plays a shot without a hook, and `stopCinematic()` and `skipCinematic()` end one. `Cinematics.luau` documents every field.

Example shots named `TEST …` are in the test bench: press `]` in a Studio playtest.

## Files

| Module | Job |
|---|---|
| `Config` | Every tunable number |
| `Director` | Frame loop, modes and public API |
| `Movement` | Bob, bank, jumps and landings, timed from the animations that are playing |
| `Collision`, `World` | Walls and posts; rooms, streets and gates |
| `Combat`, `Kicks`, `Shake`, `Spring` | Combat events and the motion behind them |
| `LockOn`, `Targets` | Target choice and boss framing |
| `Cinematics` | Scripted shots |
| `Effects` | Lens and colour effects, speed lines, letterbox |
| `Controls`, `Settings`, `SettingsMenu` | Input, preferences and the menu |
| `TestBench` | Studio-only test panel |

## Working on it

`rojo serve` from the repository root syncs only this folder and `CameraClient`. Before committing, run `selene src` and `lune run tests/camera`.
