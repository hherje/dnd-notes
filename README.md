# D&D Notes — AI-Powered Campaign Tracker

A git-friendly, Claude-powered D&D campaign notes system. Feed your session notes to Claude through chat, and it stores everything as structured data — characters, locations, quests, items, factions and more. Visualize your campaign as an interactive graph.

## Features

- **Natural language input** — just tell Claude what happened, it handles the structure
- **One file per entity** — characters, locations, quests etc. each get their own JSON file, keeping git merges clean for multi-player use
- **Interactive graph** — force-directed D3.js visualization with filtering by type and tag, search, and click-through detail panels
- **Session recaps** — ask Claude to recap any session or the last N sessions
- **Auto-categories** — new entity types are created on the fly as your campaign evolves

## Setup

1. Clone this repo
2. Copy `SKILL.md` into your Claude skills directory
3. Create a new campaign: `cp -r campaigns/.example campaigns/your-campaign-name`
4. Edit `campaigns/your-campaign-name/campaign.json` with your campaign details
5. Start a Claude session and tell it about your first session!

## Taking Notes

Just talk naturally to Claude:

> "We arrived at the ruined keep. Met a shady merchant named Aldric who offered to sell us a mysterious map. Brom thinks he's lying."

Claude will create entities for the keep, Aldric, and Brom — tagging relationships and dating everything automatically.

## Querying

- *"What do we know about Aldric?"*
- *"Recap last session"*
- *"What quests are active?"*
- *"Who is connected to the merchant guild?"*
- *"Show me everything that happened in session 3"*

## Graph Visualization

```bash
cd tools
python3 build_graph.py your-campaign-name
```

Opens `campaigns/your-campaign-name/graph.html` in any browser — no server needed. Filter by entity type, tags, search, click nodes for details, drag and zoom.

## Multi-Player Collaboration

1. Each player forks or clones this repo
2. Create a branch per session: `git checkout -b session-5`
3. Everyone feeds their notes to Claude
4. PR and merge — one file per entity means minimal conflicts

## Directory Structure

```
dnd-notes/
├── campaigns/
│   └── your-campaign/
│       ├── campaign.json       ← campaign metadata
│       ├── graph.html          ← generated visualization
│       └── entities/
│           ├── characters/
│           ├── locations/
│           ├── quests/
│           ├── items/
│           ├── factions/
│           ├── sessions/
│           ├── events/
│           └── lore/
├── tools/
│   ├── db.py                   ← CLI & Python library
│   └── build_graph.py          ← graph generator
├── SKILL.md                    ← install this in Claude
└── README.md
```

## CLI Reference

```bash
python3 tools/db.py list my-campaign --type characters
python3 tools/db.py search my-campaign --query "dragon"
python3 tools/db.py recap my-campaign --last 2
python3 tools/db.py timeline my-campaign
```
