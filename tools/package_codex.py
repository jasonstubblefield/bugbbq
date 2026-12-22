"""Export the shared skills for validators that reject Claude-only frontmatter."""

import argparse
from pathlib import Path
from shutil import copytree, ignore_patterns


def export(destination):
    source = Path(__file__).resolve().parents[1] / "skills"
    destination = destination.resolve()
    if source in destination.parents:
        raise ValueError("choose a destination outside skills/")
    destination.mkdir(parents=True, exist_ok=False)
    for skill in sorted(source.glob("bbq*")):
        target = copytree(skill, destination / skill.name,
                          ignore=ignore_patterns("__pycache__", "*.pyc"))
        path = target / "SKILL.md"
        _, header, body = path.read_text(encoding="utf-8").split("---\n", 2)
        # The two shared keys are single-line scalars in every source skill.
        fields = [line for line in header.splitlines()
                  if line.startswith(("name: ", "description: "))]
        if len(fields) != 2 or fields[0] != "name: " + skill.name:
            raise ValueError(f"unexpected frontmatter in {skill.name}")
        path.write_text("---\n" + "\n".join(fields) + "\n---\n" + body, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new directory for all six Codex skills")
    export(parser.parse_args().destination)
