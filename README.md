# VEC AI Skills

[![English](https://img.shields.io/badge/English-Click-yellow)](README.md)
[![中文文档](https://img.shields.io/badge/中文文档-点击查看-orange)](README-zh.md)

Agent Skills collection for VEC AI — packaging the platform's media AI capabilities into skills that Claude Code or any agent can call directly.

![icon](skills/visionengine/icon.png)

## Install

```bash
# Option 1: install via the skills CLI
npx skills add vecai-dev/skills
npx skills add vecai-dev/skills --skill visionengine --agent claude-code --copy -y  # non-interactive

# Option 2: copy the skill into your skills directory
cp -r skills/visionengine ~/.claude/skills/visionengine          # user-level
cp -r skills/visionengine <project>/.claude/skills/visionengine  # project-level

# Option 3: install as a plugin (all-in-one or grouped plugins)
# Claude Code
/plugin marketplace add vecai-dev/skills
/plugin install vecai@vecai                 # all 8 skills
/plugin install vecai-media@vecai           # group: visionengine, visionengine-bgm, visionengine-blender
/plugin install vecai-video-generate@vecai        # group: visionengine-video-generate, -pe, -clay-render
/plugin install vecai-system@vecai          # group: visionengine-system, visionengine-pricing
# or one-step install (Claude Code 2.1.275+)
/plugin install vecai --marketplace vecai-dev/skills

# Codex CLI (v0.117+)
codex plugin marketplace add vecai-dev/skills
codex plugin add vecai@vecai                # all 8 skills
codex plugin add vecai-media@vecai          # grouped plugin; vecai-video-generate / vecai-system also available
```

Grouped plugins: `vecai-media` (visionengine, visionengine-bgm, visionengine-blender), `vecai-video-generate` (visionengine-video-generate, visionengine-video-generate-pe, visionengine-video-generate-clay-render), `vecai-system` (visionengine-system, visionengine-pricing); `vecai` bundles all 8 skills.

Interactive install asks which agents and which skills to install. Add `-y` to skip the prompts, and
`--copy` to copy files instead of symlinking (recommended on Windows, where symlinks require
Developer Mode or administrator rights).

## Configuration

All skills share a single API key. Service endpoints have built-in defaults, so no extra configuration is needed:

```bash
export VEC_AI_API_KEY=<get yours at https://www.visionengine-tech.com/keys>
```

## Available skills

### /visionengine

A zero-dependency Python CLI (standard library only) covering image generation / editing / recognition / prompt reverse, image/video matting, image-to-editable-SVG vectorisation, text-to-speech and voice cloning, subtitle generation and forced alignment, video understanding, digital-human lip sync, the public asset library (fonts / stock images / stock videos / 3D models / sound effects / background music / Remotion templates), Remotion workspace file management and remote rendering, and LLM copywriting.

Example prompts:

- Generate a 9:16 vertical cover image with a cyberpunk city night scene
- Turn this logo image into an editable SVG
- Clone my voice from this talking-head video, then read a welcome message with it
- Upload ./bgm.mp3 to my Remotion workspace, then render the MyVideo composition
- Generate Chinese subtitles for this video and export a .srt file
- Find a bold Chinese font in the asset library and use it in my Remotion project
- Find a whoosh transition sound effect and a beat-driven background track for my short video

See [skills/visionengine/SKILL.md](skills/visionengine/SKILL.md) for details.

### /visionengine-bgm

Writes original BGM for a video with real sampled instruments: reads the picture and cuts, suggests a genre, composes a scored cue, renders it with the open-source music-skill engine (FluidSynth + about 4.5 GB of CC0 / freely licensed sound banks), and muxes the finished video. Rendering is fully local and needs no API key; the first use requires the one-time setup in [skills/visionengine-bgm/references/setup.md](skills/visionengine-bgm/references/setup.md). On the 4 GB cloud instance a single cue is capped at 5 min (3 min recommended); 10 min needs 8 GB+.

Example prompts:

- Write a Lo-fi BGM for this 9:16 video and hit every cut on the beat
- Read the mood of this travel clip and suggest two or three genres
- Duck the music under the talking-head voice
- Make a short epic orchestral cue for this product launch film

See [skills/visionengine-bgm/SKILL.md](skills/visionengine-bgm/SKILL.md) for details.

### /visionengine-blender

Build 3D scenes with a real headless Blender in the cloud, driven through a zero-dependency Python CLI (standard library only; no local Blender or Node.js needed). It keeps a stateful Blender session alive so you can run `bpy` code step by step, render quick Cycles previews (`look`) to inspect and iterate, checkpoint/restore the scene, save a `.blend`, and submit 1080p/4K Cycles GPU final renders (stills, up to 4 cameras, or animation frames) with transparent credit pricing and automatic refunds for unused session time and failed renders. Session affinity (`ve_studio_sid`) is derived server-side per user (independent of workspace).

Example prompts:

- Recreate a lakeside castle 3D scene in Blender and show me a preview first
- Make a 3D product still: a frosted glass perfume bottle on a round pedestal with soft studio lighting
- Change the roof of this low-poly house to red and add a warm sunset light
- Write a bpy script that generates a procedural city block and save it as a .blend file
- Render four camera angles of this scene at 4K — how many credits will it cost?

See [skills/visionengine-blender/SKILL.md](skills/visionengine-blender/SKILL.md) for details.

### /visionengine-video-generate

Unified video generation entry point: 全能视频生成 (main / pro / pro_fast tiers) through a zero-dependency Python CLI for text-to-video, first/last-frame, multi-reference (up to 50 images / 10 videos / 10 audios), video edit and extend, up to 45 seconds per task, plus standard video generation via MCP: `img2video` (image-to-video), `text2video` (text-to-video) and `style-transfer` (video style transfer). Commands cover `doctor`, `capabilities`, no-charge `estimate`, `submit`, `query`/`wait`, download, and the three MCP-backed video types. Precharge is an upper bound (`duration=-1` holds 45 seconds, any reference video holds up to 45 input seconds); successful tasks settle against actual usage and failures refund in full. Pairs with `visionengine-video-generate-pe` (prompt optimization) and `visionengine-video-generate-clay-render` (previz).

Example prompts:

- Generate a 10-second rainy rooftop cat chase with Omni Video Generation at 768P and tell me the credits first
- Use these three images and a camera-move clip to make a 15-second video; shot 2 follows the reference camera move
- Replace the office background in this video with a seaside glass room; keep the person and lip-sync unchanged

See [skills/visionengine-video-generate/SKILL.md](skills/visionengine-video-generate/SKILL.md) for details.

### /visionengine-video-generate-pe

Instruction-only 全能视频生成 prompt optimization skill (no network, no scripts): turns a brief, storyboard, or draft prompt into a structured 全能视频生成 prompt bound to `@图1` / `@视频1` / `@音频1` references, covering text, frames, multi-reference, clay previz, audio-driven, edit and extend.

Example prompts:

- Optimize this 全能视频生成 prompt: a cat runs on a rainy rooftop
- Turn this three-shot storyboard into a 全能视频生成 prompt, 15 seconds, 9:16

See [skills/visionengine-video-generate-pe/SKILL.md](skills/visionengine-video-generate-pe/SKILL.md) for details.

### /visionengine-video-generate-clay-render

White-model previz workflow: break a brief into layout, blocking, beats and camera; produce a cheap low-resolution previz clip; then feed it back as a reference to generate the final video. Defaults to 全能视频生成-generated clay previz; when `visionengine-blender` is installed, cloud Blender can build simple models and render key blocking frames. Bundles the 全能视频生成 CLI.

Example prompts:

- Make an 8-second clay previz: the red puppet walks from the door to the table while the blue puppet sits across
- The previz is approved; use its blocking and camera as reference to generate the final video

See [skills/visionengine-video-generate-clay-render/SKILL.md](skills/visionengine-video-generate-clay-render/SKILL.md) for details.

### /visionengine-system

Interact with VisionEngine platform system features. Currently it uploads a local skill package (folder, `.zip` or `.skill`) to **My Skills** in VEC AI Skills as an unpublished private package, using only `VEC_AI_API_KEY`. Same-name packages can be overwritten in place with `--replace`, keeping the package ID, price, visibility and publish status. Missing taxonomy labels are filled in automatically by the platform (this uses classification credits). It does not publish or run packages.

Example prompts:

- Upload ./my-skill to My Skills
- Import this .skill package into VEC AI Skills as a private skill
- Re-upload ./my-skill with --replace to update the existing package
- Add my new skill folder to My Skills without publishing it

See [skills/visionengine-system/SKILL.md](skills/visionengine-system/SKILL.md) for details.

### /visionengine-pricing

Look up the public price list: granular per-service usage rates (including per-token breakdowns for agent models and peak/off-peak windows), plus monthly/annual plans and credit packs. Zero-dependency Python CLI backed by public read-only RPCs; no API key required.

Example prompts:

- How is Opus 5.6 billed? What are the input and output rates?
- Roughly how many credits does one image / a 10-second 768P video cost?
- What are the current plan and credit pack prices?
- List the unit prices of all video generation services

See [skills/visionengine-pricing/SKILL.md](skills/visionengine-pricing/SKILL.md) for details.

## Repository layout

```
skills/                       # repo root (GitHub: vecai-dev/skills)
├── README.md                 # this file
├── README-zh.md              # Chinese documentation
├── LICENSE                   # MIT
├── .claude-plugin/
│   └── marketplace.json      # plugin marketplace (shared by Claude Code / Codex; all-in-one vecai + 3 groups)
├── skills/visionengine/      # the media AI CLI skill
│   ├── SKILL.md              # triggers, command map, core workflows
│   ├── README.md             # skill-level docs (install, config, commands)
│   ├── CHANGELOG.md          # changelog
│   ├── icon.png              # icon
│   ├── scripts/              # ve.py (entry) + _ve_client.py / _ve_commands.py
│   ├── references/           # per-domain reference docs
│   └── assets/               # bundled offline voice catalog
└── skills/visionengine-bgm/  # the video-to-BGM skill
    ├── SKILL.md              # workflow and hard rules
    ├── README.md             # install, runtime, examples
    ├── CREDITS.md            # engine and sound-bank licenses
    ├── genres/               # 11 genre recipes
    ├── examples/             # validated compose.py per genre
    ├── scripts/              # doctor, analyze, pipeline, mux, voice tools
    └── references/           # setup, cloud runtime, writing scores
└── skills/visionengine-blender/  # cloud Blender 3D modelling & rendering skill
    ├── SKILL.md              # triggers, hard rules, workflow, error map
    ├── README.md             # install, config, commands, examples
    ├── CHANGELOG.md          # changelog
    ├── icon.png              # icon
    ├── scripts/              # ve_blender.py (entry) + client/context/cmd modules
    ├── references/           # workflow, bpy cookbook, camera/lighting, look QA, troubleshooting, pricing
    ├── templates/            # ready-to-exec scene starters (product studio, building, landscape)
    └── examples/             # verified lakeside-castle step scripts, runner, preview & render
├── skills/visionengine-video-generate/            # 全能视频生成 all-in-one video CLI skill
│   ├── SKILL.md / README.md / CHANGELOG.md
│   ├── scripts/ve_video_generate.py               # zero-dependency CLI
│   └── references/                          # modes, media specs, pricing & precharge
├── skills/visionengine-video-generate-pe/         # instruction-only prompt optimization skill
│   ├── SKILL.md / README.md / CHANGELOG.md
│   └── references/                          # camera language, sound notation, examples
└── skills/visionengine-video-generate-clay-render/ # clay previz workflow (bundled CLI copy)
    ├── SKILL.md / README.md / CHANGELOG.md
    ├── scripts/ve_video_generate.py
    └── references/clay-prompts.md
├── skills/visionengine-system/              # platform system actions (upload to My Skills)
│   ├── SKILL.md / CHANGELOG.md
│   ├── scripts/ve_system.py                 # zero-dependency CLI (only uses VEC_AI_API_KEY)
│   └── references/skill-upload.md           # package rules, taxonomy and error codes
└── skills/visionengine-pricing/             # public pricing lookup (usage rates / plans / packs)
    ├── SKILL.md / README.md / CHANGELOG.md
    └── scripts/ve_pricing.py                # zero-dependency CLI (public read-only RPC, no API key)
```

## License

[MIT](LICENSE)
