#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import json
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple


# ---------- Parsing ----------

def parse_config(text: str) -> Tuple[List[str], List[Tuple[str, str]]]:
    """
    Expected format:

    [Objects]
    A,B,C,D

    [CONNECTION]
    A -> B
    B -> C
    H –> A
    """
    objects: List[str] = []
    connections: List[Tuple[str, str]] = []

    current_section = None

    for raw_line in text.splitlines():
        line = raw_line.strip()

        if not line:
            continue

        if line.startswith("[") and line.endswith("]"):
            current_section = line.strip().lower()
            continue

        if current_section == "[objects]":
            parts = [x.strip() for x in line.split(",") if x.strip()]
            objects.extend(parts)

        elif current_section == "[connection]":
            normalized = (
                line.replace("–", "-")
                .replace("—", "-")
                .replace("−", "-")
            )
            normalized = re.sub(r"\s*-\s*>\s*", "->", normalized)

            match = re.match(r"^(.+?)->(.+?)$", normalized)
            if not match:
                raise ValueError(f"Invalid connection line: {raw_line!r}")

            src = match.group(1).strip()
            dst = match.group(2).strip()
            connections.append((src, dst))

    seen = set()
    unique_objects = []
    for obj in objects:
        if obj not in seen:
            unique_objects.append(obj)
            seen.add(obj)

    return unique_objects, connections


# ---------- Title / filename helpers ----------

def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"\s+", "-", value)
    value = re.sub(r"[^a-z0-9._-]", "-", value)
    value = re.sub(r"-{2,}", "-", value)
    return value.strip("-") or "generated-canvas"


def build_timestamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def generate_dashboard_title(input_path: Path, base_title: str = None, environment: str = "lab") -> str:
    ts = build_timestamp()
    title_base = base_title if base_title else input_path.stem
    safe_base = slugify(title_base)
    safe_env = slugify(environment)
    return f"{safe_env}-{safe_base}-{ts}"


def generate_output_filename(input_path: Path) -> Path:
    ts = build_timestamp()
    return Path(f"{input_path.stem}_{ts}.json")


# ---------- Layout ----------

def compute_grid_positions(objects: List[str]) -> Dict[str, Dict[str, int]]:
    count = len(objects)
    cols = max(2, math.ceil(math.sqrt(count)))

    start_x = 140
    start_y = 120
    step_x = 260
    step_y = 180
    width = 140
    height = 64

    positions: Dict[str, Dict[str, int]] = {}

    for idx, obj in enumerate(objects):
        row = idx // cols
        col = idx % cols
        positions[obj] = {
            "left": start_x + col * step_x,
            "top": start_y + row * step_y,
            "width": width,
            "height": height,
        }

    return positions


def choose_anchor(src_pos: Dict[str, int], dst_pos: Dict[str, int]) -> Tuple[Dict[str, float], Dict[str, float]]:
    sx = src_pos["left"] + src_pos["width"] / 2
    sy = src_pos["top"] + src_pos["height"] / 2
    dx = dst_pos["left"] + dst_pos["width"] / 2
    dy = dst_pos["top"] + dst_pos["height"] / 2

    delta_x = dx - sx
    delta_y = dy - sy

    if abs(delta_x) >= abs(delta_y):
        if delta_x >= 0:
            source = {"x": 1, "y": 0}
            target = {"x": -1, "y": 0}
        else:
            source = {"x": -1, "y": 0}
            target = {"x": 1, "y": 0}
    else:
        if delta_y >= 0:
            source = {"x": 0, "y": 1}
            target = {"x": 0, "y": -1}
        else:
            source = {"x": 0, "y": -1}
            target = {"x": 0, "y": 1}

    return source, target


# ---------- Grafana JSON generation ----------

def build_element(name: str, pos: Dict[str, int], connections_for_element: List[dict]) -> dict:
    return {
        "type": "rectangle",
        "name": name,
        "placement": {
            "top": pos["top"],
            "left": pos["left"],
            "width": pos["width"],
            "height": pos["height"]
        },
        "constraint": {
            "horizontal": "left",
            "vertical": "top"
        },
        "background": {
            "color": {
                "fixed": "super-light-blue"
            }
        },
        "border": {
            "width": 2,
            "color": {
                "fixed": "blue"
            }
        },
        "config": {
            "align": "center",
            "valign": "middle",
            "color": {
                "fixed": "#000000"
            },
            "text": {
                "fixed": name
            },
            "size": 20
        },
        "connections": connections_for_element
    }


def build_dashboard(objects: List[str], connections: List[Tuple[str, str]], title: str) -> dict:
    positions = compute_grid_positions(objects)
    outgoing_map: Dict[str, List[dict]] = {obj: [] for obj in objects}

    for src, dst in connections:
        if src not in positions:
            raise ValueError(f"Connection source '{src}' is not defined in [Objects]")
        if dst not in positions:
            raise ValueError(f"Connection target '{dst}' is not defined in [Objects]")

        source_anchor, target_anchor = choose_anchor(positions[src], positions[dst])

        outgoing_map[src].append({
            "path": "straight",
            "color": {
                "fixed": "blue"
            },
            "size": {
                "fixed": 2,
                "min": 1,
                "max": 10
            },
            "source": source_anchor,
            "target": target_anchor,
            "targetName": dst
        })

    elements = [
        build_element(obj, positions[obj], outgoing_map[obj])
        for obj in objects
    ]

    return {
        "annotations": {
            "list": [
                {
                    "builtIn": 1,
                    "datasource": {
                        "type": "grafana",
                        "uid": "-- Grafana --"
                    },
                    "enable": True,
                    "hide": True,
                    "iconColor": "rgba(0, 211, 255, 1)",
                    "name": "Annotations & Alerts",
                    "type": "dashboard"
                }
            ]
        },
        "editable": True,
        "fiscalYearStartMonth": 0,
        "graphTooltip": 0,
        "links": [],
        "liveNow": False,
        "panels": [
            {
                "id": 1,
                "type": "canvas",
                "title": title,
                "gridPos": {
                    "h": 18,
                    "w": 24,
                    "x": 0,
                    "y": 0
                },
                "datasource": {
                    "type": "grafana",
                    "uid": "-- Grafana --"
                },
                "targets": [],
                "fieldConfig": {
                    "defaults": {
                        "mappings": [],
                        "thresholds": {
                            "mode": "absolute",
                            "steps": [
                                {
                                    "value": None,
                                    "color": "green"
                                },
                                {
                                    "value": 80,
                                    "color": "red"
                                }
                            ]
                        },
                        "color": {
                            "mode": "thresholds"
                        }
                    },
                    "overrides": []
                },
                "options": {
                    "inlineEditing": True,
                    "showAdvancedTypes": True,
                    "root": {
                        "type": "frame",
                        "name": "Root",
                        "background": {
                            "color": {
                                "fixed": "transparent"
                            }
                        },
                        "border": {
                            "color": {
                                "fixed": "transparent"
                            }
                        },
                        "elements": elements
                    }
                }
            }
        ],
        "refresh": "",
        "schemaVersion": 38,
        "style": "dark",
        "tags": [],
        "templating": {
            "list": []
        },
        "time": {
            "from": "now-6h",
            "to": "now"
        },
        "timepicker": {},
        "timezone": "",
        "title": title,
        "version": 0,
        "weekStart": ""
    }


# ---------- CLI ----------

def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate Grafana Canvas dashboard JSON from a simple topology config."
    )
    parser.add_argument("config_file", help="Input configuration file")
    parser.add_argument("output_file", nargs="?", help="Output JSON file")
    parser.add_argument("--title", dest="title", help="Base dashboard title")
    parser.add_argument("--env", dest="environment", default="lab", help="Environment prefix, e.g. lab/prod/test")
    return parser


def main() -> int:
    parser = build_arg_parser()
    args = parser.parse_args()

    input_path = Path(args.config_file)

    if not input_path.exists():
        print(f"Input file not found: {input_path}")
        return 2

    config_text = input_path.read_text(encoding="utf-8")

    if "[objects]" not in config_text.lower() and "[connection]" not in config_text.lower():
        print(f"Input file '{input_path}' does not look like a canvas config.")
        print("Expected sections like [Objects] and/or [CONNECTION].")
        return 3

    try:
        objects, connections = parse_config(config_text)
    except Exception as exc:
        print(f"Failed to parse config '{input_path}': {exc}")
        return 4

    if not objects:
        print("No objects found in [Objects] section.")
        return 5

    dashboard_title = generate_dashboard_title(
        input_path=input_path,
        base_title=args.title,
        environment=args.environment
    )

    output_path = Path(args.output_file) if args.output_file else generate_output_filename(input_path)

    dashboard = build_dashboard(objects, connections, title=dashboard_title)

    output_path.write_text(
        json.dumps(dashboard, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"OK: generated {output_path}")
    print(f"Dashboard title: {dashboard_title}")
    print(f"Objects: {len(objects)}")
    print(f"Connections: {len(connections)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())