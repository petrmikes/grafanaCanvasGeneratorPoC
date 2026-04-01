# Grafana Canvas Generator

Author: Miky  
Create Date: 2026-03-31  
Version: 1.0.0  

---

## Overview

Simple Python tool for generating Grafana Canvas dashboards from a lightweight configuration file.
The script converts a human-readable topology definition into a ready-to-import Grafana JSON dashboard.

---

## Status

This tool is a **prototype** intended for validating the approach and basic functionality.

It does **not cover the full problem domain**, especially:
- advanced layout logic
- real-time data binding
- integration with Grafana SELECT queries or data sources

The tool serves as a **technology demonstrator** and foundation for further development and extension.

---

## Features

- Generate Grafana Canvas panel
- Define objects (servers, nodes, etc.)
- Define connections between objects
- Automatic layout (grid-based)
- Auto-generated connection anchors
- Ready for import into Grafana

---

## Requirements

- Python 3.8+

No external dependencies required.

---

## Dynamic Dashboard Naming

To avoid duplicate dashboard names, the script generates a dynamic dashboard title.

Default format:

<environment>-<config_name>-<timestamp>

Example:

prod-radius-topology-20260401-075115

You can customize it using:

```bash
python3 generatior.py canvas.conf --env prod --title "radius topology"
```
---

## Usage

```bash
python3 generatior.py <config_file> [output_file] [--env ENV] [--title TITLE]
```