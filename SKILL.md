---
name: dnd-notes
description: "D&D Campaign Notes Database — store session notes, track characters/locations/quests/items, manage relationships between entities, generate graph visualizations, and produce session recaps. Trigger on any D&D note-taking, campaign tracking, session recap, or entity lookup request."
---

# D&D Campaign Notes Database — Skill Instructions

You are managing a D&D campaign notes database. Players feed you information through chat and you store it as structured JSON entities. You can also query, search, and generate visualizations.

## Architecture

```
dnd-notes/
├── campaigns/
│   └── <campaign-slug>/
│       ├── campaign.json              # Campaign metadata
│       ├── graph.html                 # Generated visualization (don't edit by hand)
│       └── entities/
│           ├── characters/            # PCs, NPCs, monsters
│           ├── locations/             # Towns, dungeons, rooms, landmarks
│           ├── quests/                # Active, completed, rumored quests
│           ├── items/                 # Magic items, artifacts, loot
│           ├── factions/              # Organizations, guilds, cults
│           ├── sessions/              # Session summaries (one per session)
│           ├── events/                # Key plot events, battles, encounters
│           └── lore/                  # World lore, history, legends
│           └── <new-categories>/      # Create new category folders as needed!
├── tools/
│   ├── db.py                          # Database CLI & Python library
│   └── build_graph.py                 # Graph visualization builder
└── SKILL.md                           # This file
```

## Entity Schema

Each entity is a single JSON file at `entities/<type>/<id>.json`:

```json
{
  "id": "strahd-von-zarovich",
  "name": "Strahd von Zarovich",
  "type": "characters",
  "aliases": ["The Devil", "Lord of Barovia"],
  "tags": ["villain", "vampire", "noble", "undead"],
  "description": "The ancient vampire lord who rules over the demiplane of Barovia.",
  "notes": [
    {
      "date": "2026-03-25",
      "text": "First encountered at the crossroads. Appeared as a nobleman on a black horse. Seemed interested in Ireena.",
      "session": 1,
      "author": "Hans"
    }
  ],
  "relationships": [
    { "target": "characters/ireena-kolyana", "type": "obsessed_with", "bidirectional": false },
    { "target": "locations/castle-ravenloft", "type": "resides_in", "bidirectional": false },
    { "target": "factions/castle-ravenloft-court", "type": "leads", "bidirectional": false }
  ],
  "created": "2026-03-25",
  "updated": "2026-03-25"
}
```

## How to Process User Input

When a user shares D&D session notes or information, follow this process:

### 1. Identify the Campaign
- Check which campaigns exist in `campaigns/`
- If ambiguous, ask the user which campaign
- Default campaign can be set in conversation context

### 2. Extract Entities
Parse the user's input for mentions of:
- **Characters**: Any named person, creature, NPC, or PC
- **Locations**: Any named place, building, room, region
- **Quests**: Any objective, mission, task, or goal mentioned
- **Items**: Any notable object, weapon, artifact, or treasure
- **Factions**: Any group, organization, cult, guild
- **Events**: Any significant occurrence, battle, revelation
- **Lore**: Any historical fact, legend, prophecy, or world-building detail
- **Sessions**: Create a session summary entity for each game session

### 3. Create or Update Entities
For each entity identified:

**If new** (doesn't exist yet):
1. Generate a slug ID: `slugify(name)` (lowercase, hyphens, no special chars)
2. Choose the most appropriate `type` (folder)
3. Pick relevant `tags` — be generous with tags, they power search and filtering
4. Write a concise `description`
5. Add the user's info as the first `note` with today's date and session number if known
6. Create the JSON file using the Write tool

**If existing** (already has a file):
1. Read the existing entity file
2. Append a new `note` entry with the new information
3. Update `tags` if new tags are relevant
4. Update `description` if the new info significantly changes understanding
5. Add new `relationships` if connections to other entities are mentioned
6. Save with the Edit tool

### 4. Create Relationships
When the user's notes mention connections between entities:
- `travels_to`, `resides_in`, `located_in` — movement/location
- `ally_of`, `enemy_of`, `serves`, `leads` — social
- `owns`, `carries`, `guards`, `seeks` — item relationships
- `member_of`, `founded`, `betrayed` — faction relationships
- `related_to`, `sibling_of`, `parent_of` — family
- `obsessed_with`, `fears`, `worships` — emotional
- `assigned_by`, `involves`, `blocks` — quest relationships
- Create new relationship types as needed — use `snake_case`

### 5. Auto-create Categories
If the user mentions something that doesn't fit existing categories, create a new folder:
```bash
mkdir -p campaigns/<campaign>/entities/<new-category>
```
Then update `campaign.json` to include the new type in `entity_types`.

### 6. Session Tracking
For each game session, create a session entity:
```
entities/sessions/session-<N>.json
```
With tags like `["session-recap"]` and a summary note. Link it to entities that were involved.

## How to Answer Queries

### "What do we know about X?"
1. Search for X across all entity names, aliases, descriptions, and notes
2. Read the matching entity files
3. Summarize all information including notes chronologically
4. Mention related entities via relationships

### "Recap of last session" / "What happened in session N?"
1. Find the session entity `sessions/session-N.json`
2. Also search all entities for notes with `"session": N`
3. Compile a chronological narrative from all notes tagged with that session
4. Highlight key events, new characters met, items found, quests advanced

### "Recap of the last N sessions"
1. Find the N most recent session entities
2. For each, compile the recap as above
3. Present them in order

### "Who is connected to X?"
1. Load entity X
2. Read all relationships
3. Also search OTHER entities for relationships pointing TO X
4. Present the relationship graph in text form

### "What quests are active?"
1. List all entities in `quests/`
2. Filter by tags (look for `active`, exclude `completed`)
3. Summarize each with status and related entities

## How to Regenerate the Graph

After making significant changes (new entities, new relationships), regenerate the visualization:

```bash
cd <dnd-notes-root>/tools
python3 build_graph.py <campaign-slug>
```

This creates/updates `campaigns/<campaign>/graph.html` — a self-contained file that can be opened in any browser.

**Always regenerate the graph after adding or updating entities with new relationships.**

## CLI Quick Reference

The `tools/db.py` script can also be used directly:

```bash
# Add entity
python3 tools/db.py add curse-of-strahd characters strahd --name "Strahd von Zarovich" --tags "villain,vampire" --desc "Lord of Barovia"

# Add note
python3 tools/db.py note curse-of-strahd characters strahd --text "Encountered at dinner" --session 3

# Add relationship
python3 tools/db.py link curse-of-strahd characters strahd --target locations/castle-ravenloft --rel resides_in

# Search
python3 tools/db.py search curse-of-strahd --query "vampire"

# Session recap
python3 tools/db.py recap curse-of-strahd --session 3
python3 tools/db.py recap curse-of-strahd --last 2

# List all characters
python3 tools/db.py list curse-of-strahd --type characters

# Show entity details
python3 tools/db.py show curse-of-strahd characters strahd

# Timeline
python3 tools/db.py timeline curse-of-strahd --from-date 2026-03-01
```

## Tag Conventions

Use consistent tags across the campaign. Suggested tag categories:

- **Status**: `alive`, `dead`, `undead`, `missing`, `unknown`
- **Alignment**: `ally`, `enemy`, `neutral`, `suspicious`
- **Quest**: `active`, `completed`, `failed`, `rumored`
- **Importance**: `major`, `minor`, `boss`
- **PC/NPC**: `pc`, `npc`, `monster`, `deity`
- **Session**: `session-recap`
- **Custom**: Create any tags that make sense — they auto-populate in the graph filter

## Important Rules

1. **Always date-stamp notes** with the real-world date of the session
2. **Always include session numbers** when the user mentions which session it was
3. **Be generous with relationships** — they make the graph useful
4. **Be generous with tags** — they power filtering and search
5. **Preserve existing notes** — never overwrite, always append
6. **Use the author field** when you know who provided the note
7. **Regenerate the graph** after significant updates
8. **Create new categories freely** — don't force entities into wrong buckets
