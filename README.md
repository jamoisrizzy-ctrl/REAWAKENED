# REAWAKENED

Performance-first Roblox action RPG inspired by hunter-and-dungeon fantasy.

## Art direction
- Realistic, weathered modern Seoul-inspired city environments and cinematic lighting
- R6 player characters; custom creature bosses and select R6 humanoid bosses
- Reusable modular architecture, efficient materials and scalable effects
- Mobile-first performance profiling without sacrificing PC visuals

## Asset library
- `assets/materials/city/` — 256×256 shared urban PBR materials
- [`assets/materials/props/`](assets/materials/props/) — 32 Seoul building-prop PBR materials and Roblox import settings
- `assets/models/city/` — modular buildings and props
- [Street Pack V1](assets/models/city/street-v1/) — 45 modular roads, sidewalks, markings and Seoul street props
- [Vehicle Pack V1](assets/models/city/vehicles-v1/) — 15 Seoul vehicles with two LODs, Blender sources and shared PBR maps
- [Dungeon gates](assets/models/dungeons/gates/) — blue and red gates, Blender sources, FBXs, Luau effects and motion previews
- `assets/models/bosses/` — creature and humanoid bosses
- `assets/models/equipment/` — weapons and hunter gear
- `assets/animations/` — R6 and boss animation sources
- `assets/vfx/` — combat and environmental effects
- `docs/` — standards and asset manifests

## Code
- [Camera framework](src/ReplicatedStorage/CameraFramework/) — third-person, combat, lock-on and cinematic camera, synced with Rojo (`default.project.json`)

See [city material specification](docs/city-materials.md). Use original or properly licensed assets.
