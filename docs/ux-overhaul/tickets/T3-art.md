# T3: Colored ASCII scene art

Read `CLAUDE.md` and `docs/ux-overhaul/UI_CONTRACT.md` first. Contract section 8 defines the format.

**Goal:** create original, colored ASCII art for every scene in the game. It's shown in the right half of the screen above the status box, with menus often drawn over its middle.

**You own:** `collab-version/art/__init__.py`, `art/scenes.py`, `collab-version/tools/preview_art.py`, and `collab-version/tests/test_art.py`.

## Requirements

1. **Scenes:** `SCENES` with the 9 keys from the contract:
   - `beach`: wide sand, sea, horizon, a few palms at the edge
   - `forest`: dense trees, light through the canopy
   - `mysterious_forest`: black, gnarled trees, mist, cold colors
   - `tribe_camp`: wooden pole, central bonfire, huts
   - `village`: huts, people's paths, smoke; welcoming
   - `cave`: dark rock opening with faint wall markings
   - `volcano`: tall cone, lava glow, smoke
   - `unknown_beach`: a different-looking shore with logs and vines
   - `ocean`: open water with a small raft
2. **Size and composition:** at most 72 wide × 22 tall. Keep the important shapes near the edges and top, because the middle ~40% is often covered by a menu box. It should still read well when cropped evenly to 60×18.
3. **Color:** use the palette (24-bit RGB) for real color: sea blues, sand, greens, lava orange, and so on. The background is black. Keep it readable rather than noisy.
4. **Original work only.** No famous characters, logos or recognizable existing artwork. No people. The village and camp are shown through huts, fires and paths.
5. **Plain data:** `scenes.py` imports nothing from `ui/` or `game/`.
6. **Preview tool:** `python3 tools/preview_art.py [name]` prints one scene, or all of them with their names, using 24-bit ANSI escapes directly. It's standalone.
7. **Tests:** every scene has `rows` and `colors` of the same shape, within the size limit; every color key exists in the palette or is a space; all 9 keys are present.

## Done when

- The tests pass.
- The preview looks good on a black terminal.
- Commit as `T3: scene art`.
