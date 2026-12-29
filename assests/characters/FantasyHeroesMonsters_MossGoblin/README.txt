Fantasy Heroes & Monsters - Moss Goblin - 2D animated character sprites  (v1.0.0)
============================================================
By SNTGames Studio (https://sntgames.com)

Characters:
  - Moss Goblin (monster, cell 1296x720 px)

VERSIONS (same animations, pick one per project; cell sizes above are for HD)
  HD/       12 fps, full 720p size (PC, console, trailers)
  Mobile/   8 fps, 50% size, about 1/4 of the texture memory (mobile)

Each character has 11 animations, side view, facing RIGHT (flip X to face left):
  Idle         16 frames   7.11 fps  loop
  Walk         16 frames   8.93 fps  loop
  Run           8 frames   12.8 fps  loop
  Jump         12 frames   12.0 fps  once
  Attack_01    12 frames   12.0 fps  once
  Attack_02    12 frames   12.0 fps  once
  Special      16 frames  10.667 fps  once
  Special_02   16 frames  10.667 fps  once
  Hurt          6 frames   12.0 fps  once
  Stun         16 frames   7.11 fps  loop
  Death        16 frames  10.667 fps  once
(frame counts above are for Moss Goblin in HD; each *_animations.json has the exact list)

FOLDERS (<Version>/Characters/<character>/)
  Frames/<Clip>/          loose PNG frames, all on the same cell, transparent background
  SpriteSheets/           trimmed sheets (pages up to 2048x2048) with
                            *.json   TexturePacker JSON-Hash (Phaser, PixiJS, Defold, GameMaker importers, Unreal Paper2D)
                            *.plist  TexturePacker plist (Cocos Creator 2.x/3.x Sprite Atlas, Cocos2d-x)
                            *_SpriteFrames.tres + *_Demo.tscn  Godot 4 SpriteFrames with all 11 animations
  SFX/                    one OGG sound per animation (cut from the source motion, peak aligned)
  Previews/               animated GIF of every clip (first version only)
  *_animations.json       engine-neutral manifest: cell size, pivot, fps, loop, sheet rects, sound offsets

PIVOT
  Every frame of a character shares one cell and one feet pivot ("pivot_px" / "pivot_uv_top_left" in the
  manifest), so switching animations never makes the sprite jump. The cell is symmetric around the pivot,
  so flipping horizontally keeps the feet in place.

QUICK START
  Godot 4:  copy the character folder into your project, open SpriteSheets/*_Demo.tscn or add an
            AnimatedSprite2D and load *_SpriteFrames.tres. Node origin = feet (offset already set in the demo).
  Cocos Creator: drag SpriteSheets/ into assets; each .plist becomes a Sprite Atlas. Build an AnimationClip
            from the frames "<Clip>_000".."<Clip>_NNN" at the fps above. Anchor = pivot_uv_bottom_left.
  Unity:    use the Unity package of this product (sprites sliced, clips, Animator, prefab, demo scene),
            or import the PNG sheets and slice with the .json rects.
  Others:   load the TexturePacker .json, or use the loose PNG frames.

FILE SIZES
  HD art is 720p-class (characters about 420-720 px tall). For mobile games use the
  lighter version: it needs about 1/4 of the texture memory. Enable texture compression in your engine.

AI DISCLOSURE
  Created with AI-assisted tools (character concept images and motion generated with AI video tools), then selected, cleaned, background-removed, pivot-aligned and packaged by hand.

LICENSE
  See LICENSE.txt.
