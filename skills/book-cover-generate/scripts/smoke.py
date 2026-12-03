#!/usr/bin/env python3
from __future__ import annotations
import os
from book_cover_skill.cli_entry import main

commands = [
    ['recommend-styles', '--brief', 'templates/brief.zh.json', '--output-dir', '/tmp/atlas-book-cover-ai-native-smoke'],
    ['generate', '--brief', 'templates/brief.zh.json', '--style', 'atmospheric-sci-fi', '--concepts', '3', '--provider', 'mock', '--output-dir', '/tmp/atlas-book-cover-ai-native-smoke', '--overwrite'],
]
for cmd in commands:
    code = main(cmd)
    if code != 0:
        os._exit(code)
os._exit(0)
