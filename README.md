# VisionEngine Skills

[![English](https://img.shields.io/badge/English-Click-yellow)](README.md)
[![中文文档](https://img.shields.io/badge/中文文档-点击查看-orange)](README-zh.md)

Agent Skills collection for VisionEngine — packaging the platform's media AI capabilities into skills that Claude Code or any agent can call directly.

![icon](skills/visionengine/icon.png)

## Install

```bash
# Option 1: install via the skills CLI
npx skills add vecai-dev/skills
npx skills add vecai-dev/skills --skill visionengine --agent claude-code --copy -y  # non-interactive

# Option 2: copy the skill into your skills directory
cp -r skills/visionengine ~/.claude/skills/visionengine          # user-level
cp -r skills/visionengine <project>/.claude/skills/visionengine  # project-level
```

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

A zero-dependency Python CLI (standard library only) covering image generation / editing / recognition / prompt reverse, image/video matting, image-to-editable-SVG vectorisation, text-to-speech and voice cloning, subtitle generation and forced alignment, image-to-video / text-to-video / style transfer / video understanding, digital-human lip sync, the public asset library (fonts / stock images / stock videos / 3D models / sound effects / background music / Remotion templates), Remotion workspace file management and remote rendering, and LLM copywriting.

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

## Repository layout

```
skills/                       # repo root (GitHub: vecai-dev/skills)
├── README.md                 # this file
├── README-zh.md              # Chinese documentation
├── LICENSE                   # MIT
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
```

## License

[MIT](LICENSE)
