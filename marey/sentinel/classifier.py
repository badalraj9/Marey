from marey.types import ChangeType

def classify_change(roi_id: str, new_content: str, history: list[str] | None) -> ChangeType:
    if history is None or len(history) == 0:
        return ChangeType.appeared
    if new_content == "":
        return ChangeType.disappeared
    return ChangeType.modified
