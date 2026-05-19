"""Command-line interface."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import click

from gemini_hero.core import generate, GenerationConfig


@click.group()
def main():
    """gemini-hero — generate documentary-realism hero images via Gemini."""


@main.command()
@click.argument("prompt", required=True)
@click.option("--name", "-n", default=None, help="Output filename (auto-slugged from prompt if missing)")
@click.option("--style", default="documentary", type=click.Choice(["documentary", "cinematic", "studio", "raw"]))
@click.option("--out", "output_dir", default="output", type=click.Path())
def gen(prompt, name, style, output_dir):
    cfg = GenerationConfig(style=style, output_dir=Path(output_dir))
    try:
        result = generate(prompt, name, cfg)
        click.echo(json.dumps(result, indent=2))
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@main.command()
@click.argument("prompts_file", type=click.Path(exists=True))
@click.option("--style", default="documentary", type=click.Choice(["documentary", "cinematic", "studio", "raw"]))
@click.option("--out", "output_dir", default="output", type=click.Path())
def batch(prompts_file, style, output_dir):
    cfg = GenerationConfig(style=style, output_dir=Path(output_dir))
    results = []
    with open(prompts_file) as f:
        for i, line in enumerate(f, start=1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "|" in line:
                name, prompt = (p.strip() for p in line.split("|", 1))
            else:
                name, prompt = None, line
            click.echo(f"[{i}] Generating: {prompt[:60]}...", err=True)
            try:
                results.append(generate(prompt, name, cfg))
            except Exception as e:
                click.echo(f"  FAILED: {e}", err=True)
    click.echo(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
