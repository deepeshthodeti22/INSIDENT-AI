from datetime import datetime


def build_timeline(events):
    normalized = []
    for event in events[:300]:
        try:
            parsed = datetime.fromisoformat(event['timestamp'].replace('Z', '+00:00'))
            if parsed.tzinfo is None:
                continue
            normalized.append((parsed.timestamp(), event))
        except (ValueError, KeyError, TypeError):
            continue
    return [event for _, event in sorted(normalized, key=lambda entry: entry[0])]
