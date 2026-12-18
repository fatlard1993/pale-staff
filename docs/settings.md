# Settings

On the Pale Staff page of Pandorical's settings, for ops, and in `config/pale-staff.json`, which is written on first run. A change on the page is saved to the file at once and takes hold at once, except the two drop chances, which take hold at the next `/reload`. A change to the file needs a server restart.

| Setting | Field | Default | |
|---|---|---|---|
| Pale oak leaves drop a staff, one in | `leafChance` | 2500 (`0.0004`) | Per leaf that comes down in a pale garden, broken or decayed |
| Creakings drop a staff, percent | `creakingChance` | 5 (`0.05`) | Per creaking killed by a player |
| | `creakingLootingBonus` | `0.02` | Added per level of Looting; file only |
| Casts per ingredient | `chargesPerIngredient` | 4 | |
| Casts a staff holds | `baseCapacity` | 16 | Before Reservoir |
| A cast's share of its potion, percent | `castShareOfPotion` | 25 (`0.25`) | Of a potion's duration, per cast of its brewing ingredient. A staff keeps the share it was imbued with |
| Bloom turns a hostile mob, percent | `bloomConversionChance` | 25 (`0.25`) | Potency adds 15 per level |

Bloom reads three tags, so a datapack can change them: `#pale-staff-justfatlard:bloom_creatures` is what a hostile mob may become, `#pale-staff-justfatlard:bloom_immune` is what it never touches (bosses and wardens), and `#pale-staff-justfatlard:bloom_flowers` is what comes up where it meets the ground.
