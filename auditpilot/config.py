from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit
import csv
import io

FIXTURES = {
    "gated": {"id": "gated", "name": "Morrow · Consent-gated", "description": "The configured analytics signal starts only after acceptance."},
    "early": {"id": "early", "name": "Morrow · Early signal", "description": "A known synthetic analytics signal occurs before a choice."},
    "broken": {"id": "broken", "name": "Morrow · Unresponsive choices", "description": "Visible controls have no observable effect."},
}
PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    port: int = 8788
    data_dir: Path = PROJECT_ROOT / ".auditpilot"
    observe_ms: int = 500
    after_ms: int = 350

    @property
    def origin(self):
        return f"http://127.0.0.1:{self.port}"

    def catalog(self):
        return [{**fixture, "url": f"{self.origin}/fixtures/{key}"} for key, fixture in FIXTURES.items()]


def parse_targets_csv(text: str, settings: Settings):
    """Validate the complete import before accepting any rows; never echo URL values."""
    if len(text.encode("utf-8")) > 32768:
        raise ValueError("CSV must be at most 32 KiB.")
    try:
        reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")), strict=True)
        if reader.fieldnames != ["url"]:
            raise ValueError("CSV must contain exactly one header: url.")
        known = {item["url"]: item["id"] for item in settings.catalog()}
        targets = []
        duplicate_count = 0
        for line, row in enumerate(reader, 2):
            if line > 101:
                raise ValueError("CSV must contain at most 100 rows.")
            if set(row) != {"url"} or row["url"] is None:
                raise ValueError(f"Row {line} has an unexpected column count.")
            url = row["url"].strip()
            if not url:
                continue
            try:
                parsed = urlsplit(url)
                if parsed.username or parsed.password or parsed.query or parsed.fragment:
                    raise ValueError
            except ValueError:
                raise ValueError(f"Row {line} must use a clean bundled fixture URL.") from None
            if url not in known:
                raise ValueError(f"Row {line} is outside the three bundled fixture URLs.")
            target = known[url]
            if target in targets:
                duplicate_count += 1
            else:
                targets.append(target)
    except csv.Error:
        raise ValueError("The CSV is malformed.") from None
    if not targets:
        raise ValueError("The CSV has no fixture URLs.")
    return {"target_ids": targets, "duplicates_omitted": duplicate_count}


def initial_results(ids, settings):
    catalog = {row["id"]: row for row in settings.catalog()}
    return {"targets": [{**catalog[key], "status": "pending", "branches": {}, "findings": []} for key in ids]}
