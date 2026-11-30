#!/usr/bin/env python3
"""Make one Claude Project's saved instructions searchable in Nessie."""

import argparse
import json
import os
import sys
from pathlib import Path, PurePath, PurePosixPath
from tempfile import mkstemp
from typing import Iterator, Tuple
from uuid import UUID
from zipfile import BadZipFile, ZipFile


DEFAULT_PROJECT_NAME = "Untitled Claude Project"


def is_project_record(path: PurePath) -> bool:
    if path.name == "projects.json":
        return True
    if path.parent.name != "projects" or path.suffix != ".json":
        return False
    try:
        UUID(path.stem)
    except ValueError:
        return False
    return True


def read_project_records(source: Path) -> Iterator[object]:
    # Exports can contain one projects.json file or one file per project.
    if source.is_dir():
        project_files = [source / "projects.json"]
        project_files.extend(sorted((source / "projects").glob("*.json")))
        if source.name == "projects":
            project_files.extend(sorted(source.glob("*.json")))

        for project_file in project_files:
            if project_file.is_file() and is_project_record(project_file):
                yield json.loads(project_file.read_text(encoding="utf-8-sig"))
        return

    if source.suffix.lower() == ".zip":
        # Read project records in place and skip unrelated archive entries.
        with ZipFile(source) as archive:
            for member in archive.infolist():
                member_path = PurePosixPath(member.filename)
                if member.is_dir() or not is_project_record(member_path):
                    continue
                with archive.open(member) as stream:
                    yield json.load(stream)
        return

    yield json.loads(source.read_text(encoding="utf-8-sig"))


def load_projects(source: Path) -> dict:
    projects = {}
    found_record = False
    for record in read_project_records(source):
        found_record = True
        entries = record if isinstance(record, list) else [record]
        for project in entries:
            if not isinstance(project, dict) or not isinstance(
                project.get("uuid"), str
            ):
                raise ValueError("Expected Claude project records with a UUID.")

            project_id = str(UUID(project["uuid"]))
            if project_id in projects and projects[project_id] != project:
                raise ValueError(
                    f"Conflicting records for {project_id}. Select one Claude export."
                )
            projects[project_id] = project

    if not found_record:
        raise ValueError(
            "No Claude project records found. "
            "Supply an export ZIP, directory, or project JSON."
        )
    return projects


def text_field(record: dict, field: str) -> str:
    value = record.get(field)
    return value if isinstance(value, str) else ""


def single_line_field(record: dict, field: str, default: str = "") -> str:
    return " ".join(text_field(record, field).split()) or default


def render_project(project_id: str, project: dict) -> str:
    title = single_line_field(project, "name", DEFAULT_PROJECT_NAME)
    instructions = text_field(project, "prompt_template")
    has_instructions = bool(instructions.strip())
    sections = [
        f"# {title}",
        f"Source: [Claude Project](https://claude.ai/project/{project_id})",
        "Scope: This snapshot applies to this project only.",
    ]

    updated_at = single_line_field(project, "updated_at")
    if updated_at:
        sections.append(f"Claude project last updated: {updated_at}")

    description = text_field(project, "description")
    if description.strip():
        sections.append(f"## Description\n\n{description}")
    if has_instructions:
        sections.append(f"## Standing instructions\n\n{instructions}")

    knowledge_items = project.get("docs") or []
    if not isinstance(knowledge_items, list) or any(
        not isinstance(item, dict) for item in knowledge_items
    ):
        raise ValueError(f"Unexpected knowledge record format in {title}.")

    knowledge_sections = []
    for item in knowledge_items:
        content = text_field(item, "content")
        if not content.strip():
            continue
        filename = single_line_field(item, "filename", "Project note")
        knowledge_sections.append(f"### {filename}\n\n{content}")

    if not has_instructions and not knowledge_sections:
        raise ValueError(
            "The export contains no standing instructions or knowledge text "
            f"for {title}."
        )

    if knowledge_sections:
        sections.extend(["## Exported project knowledge", *knowledge_sections])

    # A knowledge item may be listed even when the export lacks its text.
    missing_text_count = len(knowledge_items) - len(knowledge_sections)
    if missing_text_count:
        sections.append(
            f"The export listed {missing_text_count} knowledge item(s) "
            "without text content."
        )

    return "\n\n".join(sections) + "\n"


def write_project(
    folder: Path, project_id: str, markdown: str
) -> Tuple[Path, bool]:
    folder.mkdir(parents=True, exist_ok=True)
    output_path = folder / f"claude-project-{project_id}.md"
    contents = markdown.encode("utf-8")

    # Leave unchanged files alone so Nessie sees only actual updates.
    if output_path.is_file() and output_path.read_bytes() == contents:
        return output_path, False

    # Write beside the destination so replacing the file is atomic.
    file_descriptor, temporary_name = mkstemp(dir=folder)
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(file_descriptor, "wb") as stream:
            stream.write(contents)
        temporary_path.replace(output_path)
    finally:
        temporary_path.unlink(missing_ok=True)

    return output_path, True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    list_command = commands.add_parser("list", help="List project names and IDs.")
    list_command.add_argument("export", type=Path)

    import_command = commands.add_parser(
        "import", help="Write one project's Markdown to a Nessie source folder."
    )
    import_command.add_argument("export", type=Path)
    import_command.add_argument(
        "--project", required=True, help="Project ID from the list command."
    )
    import_command.add_argument(
        "--into",
        required=True,
        type=Path,
        help="Folder for the generated Markdown file.",
    )

    args = parser.parse_args()

    try:
        projects = load_projects(args.export)
        if args.command == "list":
            for project_id, project in projects.items():
                title = single_line_field(project, "name", DEFAULT_PROJECT_NAME)
                print(f"{project_id}\t{title}")
            return 0

        project_id = str(UUID(args.project))
        if project_id not in projects:
            raise ValueError(
                f"Project {project_id} was not found. "
                "Run list to see available projects."
            )

        markdown = render_project(project_id, projects[project_id])
        output_path, changed = write_project(args.into, project_id, markdown)
    except (OSError, ValueError, BadZipFile) as exc:
        print(f"Import error: {exc}", file=sys.stderr)
        return 1

    status = "Wrote" if changed else "Unchanged"
    print(f"{status} {output_path.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
