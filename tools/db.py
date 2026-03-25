#!/usr/bin/env python3
"""
DND Notes Database Toolkit
===========================
CLI and library for managing D&D campaign notes stored as individual JSON files.
Designed for git-friendly collaboration — one file per entity, minimal merge conflicts.

Usage:
    python db.py add <campaign> <type> <id> --name "Name" --tags tag1,tag2 --desc "Description"
    python db.py note <campaign> <type> <id> --text "Note text" [--date 2026-03-25] [--session 5]
    python db.py link <campaign> <type> <id> --target <target_type>/<target_id> --rel "relationship"
    python db.py search <campaign> --query "text" [--type characters] [--tag villain]
    python db.py recap <campaign> [--session 5] [--last N]
    python db.py graph <campaign> [--output graph.html]
    python db.py list <campaign> [--type characters] [--tag villain]
    python db.py show <campaign> <type> <id>
    python db.py timeline <campaign> [--from 2026-01-01] [--to 2026-12-31]
"""

import json
import os
import sys
import re
import argparse
from datetime import datetime, date
from pathlib import Path
from typing import Optional


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

def get_root() -> Path:
    """Return the dnd-notes root directory."""
    return Path(__file__).resolve().parent.parent


def get_campaign_dir(campaign: str) -> Path:
    return get_root() / "campaigns" / campaign


def get_entities_dir(campaign: str) -> Path:
    return get_campaign_dir(campaign) / "entities"


def get_entity_path(campaign: str, entity_type: str, entity_id: str) -> Path:
    return get_entities_dir(campaign) / entity_type / f"{entity_id}.json"


# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def make_entity(entity_id: str, name: str, entity_type: str,
                tags: list[str] = None, description: str = "",
                aliases: list[str] = None) -> dict:
    """Create a new entity dict with the canonical schema."""
    now = date.today().isoformat()
    return {
        "id": entity_id,
        "name": name,
        "type": entity_type,
        "aliases": aliases or [],
        "tags": tags or [],
        "description": description,
        "notes": [],
        "relationships": [],
        "created": now,
        "updated": now,
    }


def make_note(text: str, note_date: str = None, session: int = None,
              author: str = None) -> dict:
    """Create a note entry."""
    return {
        "date": note_date or date.today().isoformat(),
        "text": text,
        "session": session,
        "author": author,
    }


def make_relationship(target_type: str, target_id: str,
                      rel: str, bidirectional: bool = False) -> dict:
    """Create a relationship entry."""
    return {
        "target": f"{target_type}/{target_id}",
        "type": rel,
        "bidirectional": bidirectional,
    }


def slugify(text: str) -> str:
    """Convert text to a filesystem-safe slug."""
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[\s_]+', '-', text)
    text = re.sub(r'-+', '-', text)
    return text.strip('-')


# ---------------------------------------------------------------------------
# CRUD operations
# ---------------------------------------------------------------------------

def load_entity(campaign: str, entity_type: str, entity_id: str) -> Optional[dict]:
    """Load an entity from disk. Returns None if not found."""
    path = get_entity_path(campaign, entity_type, entity_id)
    if not path.exists():
        return None
    with open(path, 'r') as f:
        return json.load(f)


def save_entity(campaign: str, entity: dict) -> Path:
    """Save an entity to disk. Creates directories as needed."""
    path = get_entity_path(campaign, entity["type"], entity["id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    entity["updated"] = date.today().isoformat()
    with open(path, 'w') as f:
        json.dump(entity, f, indent=2, ensure_ascii=False)
    return path


def add_entity(campaign: str, entity_id: str, name: str, entity_type: str,
               tags: list[str] = None, description: str = "",
               aliases: list[str] = None) -> dict:
    """Create and save a new entity. Raises if it already exists."""
    existing = load_entity(campaign, entity_type, entity_id)
    if existing:
        raise ValueError(f"Entity {entity_type}/{entity_id} already exists")
    entity = make_entity(entity_id, name, entity_type, tags, description, aliases)
    save_entity(campaign, entity)
    return entity


def add_note(campaign: str, entity_type: str, entity_id: str,
             text: str, note_date: str = None, session: int = None,
             author: str = None) -> dict:
    """Append a note to an existing entity."""
    entity = load_entity(campaign, entity_type, entity_id)
    if not entity:
        raise ValueError(f"Entity {entity_type}/{entity_id} not found")
    note = make_note(text, note_date, session, author)
    entity["notes"].append(note)
    save_entity(campaign, entity)
    return entity


def add_relationship(campaign: str, entity_type: str, entity_id: str,
                     target_type: str, target_id: str, rel: str,
                     bidirectional: bool = False) -> dict:
    """Add a relationship from one entity to another."""
    entity = load_entity(campaign, entity_type, entity_id)
    if not entity:
        raise ValueError(f"Entity {entity_type}/{entity_id} not found")

    # Avoid duplicates
    target_ref = f"{target_type}/{target_id}"
    for existing in entity["relationships"]:
        if existing["target"] == target_ref and existing["type"] == rel:
            return entity  # Already exists

    relationship = make_relationship(target_type, target_id, rel, bidirectional)
    entity["relationships"].append(relationship)
    save_entity(campaign, entity)

    # If bidirectional, add the reverse relationship too
    if bidirectional:
        target = load_entity(campaign, target_type, target_id)
        if target:
            reverse_ref = f"{entity_type}/{entity_id}"
            already = any(r["target"] == reverse_ref and r["type"] == rel
                          for r in target["relationships"])
            if not already:
                target["relationships"].append(
                    make_relationship(entity_type, entity_id, rel, True)
                )
                save_entity(campaign, target)

    return entity


# ---------------------------------------------------------------------------
# Query operations
# ---------------------------------------------------------------------------

def list_all_entities(campaign: str, entity_type: str = None,
                      tag: str = None) -> list[dict]:
    """List all entities, optionally filtered by type and/or tag."""
    entities_dir = get_entities_dir(campaign)
    results = []

    if not entities_dir.exists():
        return results

    type_dirs = [entities_dir / entity_type] if entity_type else entities_dir.iterdir()

    for type_dir in type_dirs:
        if not type_dir.is_dir():
            continue
        for json_file in type_dir.glob("*.json"):
            with open(json_file, 'r') as f:
                entity = json.load(f)
            if tag and tag not in entity.get("tags", []):
                continue
            results.append(entity)

    return sorted(results, key=lambda e: e.get("name", ""))


def search_entities(campaign: str, query: str, entity_type: str = None,
                    tag: str = None) -> list[dict]:
    """Full-text search across entity names, descriptions, notes, and aliases."""
    query_lower = query.lower()
    results = []

    for entity in list_all_entities(campaign, entity_type, tag):
        searchable = " ".join([
            entity.get("name", ""),
            entity.get("description", ""),
            " ".join(entity.get("aliases", [])),
            " ".join(n.get("text", "") for n in entity.get("notes", [])),
        ]).lower()

        if query_lower in searchable:
            results.append(entity)

    return results


def get_session_notes(campaign: str, session_num: int = None,
                      last_n: int = None) -> list[dict]:
    """Get notes from specific session(s). Returns chronologically sorted entries."""
    all_entities = list_all_entities(campaign)
    session_entries = []

    # Also grab session entities directly
    for entity in all_entities:
        for note in entity.get("notes", []):
            s = note.get("session")
            if session_num is not None and s == session_num:
                session_entries.append({
                    "entity": entity["name"],
                    "entity_type": entity["type"],
                    "entity_id": entity["id"],
                    **note,
                })
            elif session_num is None and s is not None:
                session_entries.append({
                    "entity": entity["name"],
                    "entity_type": entity["type"],
                    "entity_id": entity["id"],
                    **note,
                })

    # Sort by session number then date
    session_entries.sort(key=lambda x: (x.get("session") or 0, x.get("date", "")))

    if last_n is not None:
        # Get only the last N sessions
        all_sessions = sorted(set(e.get("session") for e in session_entries if e.get("session")))
        if all_sessions:
            cutoff = all_sessions[-last_n] if last_n <= len(all_sessions) else all_sessions[0]
            session_entries = [e for e in session_entries if (e.get("session") or 0) >= cutoff]

    return session_entries


def get_timeline(campaign: str, from_date: str = None,
                 to_date: str = None) -> list[dict]:
    """Get all notes in chronological order, optionally filtered by date range."""
    all_entities = list_all_entities(campaign)
    timeline = []

    for entity in all_entities:
        for note in entity.get("notes", []):
            d = note.get("date", "")
            if from_date and d < from_date:
                continue
            if to_date and d > to_date:
                continue
            timeline.append({
                "entity": entity["name"],
                "entity_type": entity["type"],
                "entity_id": entity["id"],
                **note,
            })

    return sorted(timeline, key=lambda x: x.get("date", ""))


# ---------------------------------------------------------------------------
# Graph data export
# ---------------------------------------------------------------------------

def build_graph_data(campaign: str, entity_type: str = None,
                     tag: str = None) -> dict:
    """Build a graph data structure suitable for D3.js visualization."""
    entities = list_all_entities(campaign, entity_type, tag)
    entity_index = {f"{e['type']}/{e['id']}": e for e in entities}

    nodes = []
    links = []
    all_tags = set()
    all_types = set()

    for entity in entities:
        ref = f"{entity['type']}/{entity['id']}"
        all_types.add(entity["type"])
        for t in entity.get("tags", []):
            all_tags.add(t)

        nodes.append({
            "id": ref,
            "name": entity["name"],
            "type": entity["type"],
            "tags": entity.get("tags", []),
            "description": entity.get("description", ""),
            "note_count": len(entity.get("notes", [])),
            "relationship_count": len(entity.get("relationships", [])),
        })

        for rel in entity.get("relationships", []):
            target = rel["target"]
            # Only add link if target exists in our current filtered set
            if target in entity_index:
                links.append({
                    "source": ref,
                    "target": target,
                    "type": rel["type"],
                    "bidirectional": rel.get("bidirectional", False),
                })

    return {
        "nodes": nodes,
        "links": links,
        "types": sorted(all_types),
        "tags": sorted(all_tags),
        "campaign": campaign,
        "generated": datetime.now().isoformat(),
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def cli():
    parser = argparse.ArgumentParser(description="D&D Notes Database")
    sub = parser.add_subparsers(dest="command")

    # --- add ---
    p_add = sub.add_parser("add", help="Add a new entity")
    p_add.add_argument("campaign")
    p_add.add_argument("type")
    p_add.add_argument("id")
    p_add.add_argument("--name", required=True)
    p_add.add_argument("--tags", default="")
    p_add.add_argument("--desc", default="")
    p_add.add_argument("--aliases", default="")

    # --- note ---
    p_note = sub.add_parser("note", help="Add a note to an entity")
    p_note.add_argument("campaign")
    p_note.add_argument("type")
    p_note.add_argument("id")
    p_note.add_argument("--text", required=True)
    p_note.add_argument("--date", default=None)
    p_note.add_argument("--session", type=int, default=None)
    p_note.add_argument("--author", default=None)

    # --- link ---
    p_link = sub.add_parser("link", help="Add a relationship")
    p_link.add_argument("campaign")
    p_link.add_argument("type")
    p_link.add_argument("id")
    p_link.add_argument("--target", required=True, help="target_type/target_id")
    p_link.add_argument("--rel", required=True)
    p_link.add_argument("--bidir", action="store_true")

    # --- search ---
    p_search = sub.add_parser("search", help="Search entities")
    p_search.add_argument("campaign")
    p_search.add_argument("--query", required=True)
    p_search.add_argument("--type", default=None)
    p_search.add_argument("--tag", default=None)

    # --- list ---
    p_list = sub.add_parser("list", help="List entities")
    p_list.add_argument("campaign")
    p_list.add_argument("--type", default=None)
    p_list.add_argument("--tag", default=None)

    # --- show ---
    p_show = sub.add_parser("show", help="Show entity details")
    p_show.add_argument("campaign")
    p_show.add_argument("type")
    p_show.add_argument("id")

    # --- recap ---
    p_recap = sub.add_parser("recap", help="Get session recap")
    p_recap.add_argument("campaign")
    p_recap.add_argument("--session", type=int, default=None)
    p_recap.add_argument("--last", type=int, default=None)

    # --- timeline ---
    p_time = sub.add_parser("timeline", help="Show timeline")
    p_time.add_argument("campaign")
    p_time.add_argument("--from-date", default=None)
    p_time.add_argument("--to-date", default=None)

    # --- graph ---
    p_graph = sub.add_parser("graph", help="Generate graph data JSON")
    p_graph.add_argument("campaign")
    p_graph.add_argument("--type", default=None)
    p_graph.add_argument("--tag", default=None)
    p_graph.add_argument("--output", default=None)

    args = parser.parse_args()

    if args.command == "add":
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
        aliases = [a.strip() for a in args.aliases.split(",") if a.strip()]
        entity = add_entity(args.campaign, args.id, args.name, args.type,
                            tags, args.desc, aliases)
        print(json.dumps(entity, indent=2))

    elif args.command == "note":
        entity = add_note(args.campaign, args.type, args.id,
                          args.text, args.date, args.session, args.author)
        print(f"Note added to {args.type}/{args.id} (total: {len(entity['notes'])})")

    elif args.command == "link":
        target_parts = args.target.split("/")
        if len(target_parts) != 2:
            print("Error: --target must be in format type/id")
            sys.exit(1)
        entity = add_relationship(args.campaign, args.type, args.id,
                                  target_parts[0], target_parts[1],
                                  args.rel, args.bidir)
        print(f"Relationship added: {args.type}/{args.id} --[{args.rel}]--> {args.target}")

    elif args.command == "search":
        results = search_entities(args.campaign, args.query, args.type, args.tag)
        for e in results:
            print(f"  [{e['type']}] {e['name']} ({e['id']}) - tags: {', '.join(e.get('tags', []))}")

    elif args.command == "list":
        results = list_all_entities(args.campaign, args.type, args.tag)
        for e in results:
            print(f"  [{e['type']}] {e['name']} ({e['id']}) - tags: {', '.join(e.get('tags', []))}")

    elif args.command == "show":
        entity = load_entity(args.campaign, args.type, args.id)
        if entity:
            print(json.dumps(entity, indent=2))
        else:
            print(f"Entity {args.type}/{args.id} not found")

    elif args.command == "recap":
        notes = get_session_notes(args.campaign, args.session, args.last)
        current_session = None
        for n in notes:
            if n.get("session") != current_session:
                current_session = n.get("session")
                print(f"\n=== Session {current_session} ===")
            print(f"  [{n['date']}] {n['entity']} ({n['entity_type']}): {n['text']}")

    elif args.command == "timeline":
        entries = get_timeline(args.campaign, args.from_date, args.to_date)
        for e in entries:
            sess = f" [S{e['session']}]" if e.get("session") else ""
            print(f"  {e['date']}{sess} {e['entity']}: {e['text']}")

    elif args.command == "graph":
        data = build_graph_data(args.campaign, args.type, args.tag)
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(data, f, indent=2)
            print(f"Graph data written to {args.output}")
        else:
            print(json.dumps(data, indent=2))

    else:
        parser.print_help()


if __name__ == "__main__":
    cli()
