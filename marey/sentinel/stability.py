from dataclasses import dataclass, field

from marey.types import ROI, ChangeType


def _bbox_key(x: int, y: int, w: int, h: int, tolerance: int = 8) -> tuple:
    """Snap bbox to a grid so nearby regions merge into the same key.
    Allows the gate to survive sub-pixel browser rendering."""
    return (x // tolerance, y // tolerance, w // tolerance, h // tolerance)


@dataclass
class TrackedRegion:
    roi: ROI
    frames_seen: int = 1
    last_seen_frame_id: str = ""
    was_stable: bool = False      # declared field — no more monkey-patching
    last_pixel_hash: str = ""


class StabilityGate:
    """
    Promotes ROIs to 'stable' after they appear at the same spatial position
    for `required_frames` consecutive frames.

    Keys on snapped position NOT exact pixel hash, so browser sub-pixel
    rendering, cursor blinks, and micro-animations don't block real UI events.
    """

    def __init__(self, required_frames: int = 2, tolerance: int = 8):
        self.required_frames = required_frames
        self.tolerance = tolerance
        self.active_regions: dict[tuple, TrackedRegion] = {}

    def update(self, roi_hash: str) -> bool:
        """Legacy interface — kept for backward compat."""
        return False

    def reset(self, roi_hash: str) -> None:
        pass

    def process_frame(
        self,
        frame_id: str,
        timestamp: float,
        new_rois: list[tuple[int, int, int, int, str]],
    ) -> tuple[list[ROI], list[ROI]]:
        """
        Args:
            new_rois: list of (x, y, w, h, pixel_hash)
        Returns:
            (stable_rois, disappeared_rois)
        """
        current_keys: set[tuple] = set()
        stable_rois: list[ROI] = []
        disappeared_rois: list[ROI] = []

        for x, y, w, h, pixel_hash in new_rois:
            key = _bbox_key(x, y, w, h, self.tolerance)
            current_keys.add(key)

            if key in self.active_regions:
                tracked = self.active_regions[key]
                tracked.frames_seen += 1
                tracked.last_seen_frame_id = frame_id
                tracked.last_pixel_hash = pixel_hash
                tracked.roi.consecutive_frames = tracked.frames_seen
                tracked.roi.timestamp = timestamp
                tracked.roi.frame_id = frame_id

                # Threshold reached → promote to stable (fire once on crossing, then on each subsequent frame as modified)
                if tracked.frames_seen >= self.required_frames:
                    if not tracked.was_stable or tracked.frames_seen == self.required_frames:
                        tracked.roi.change_type = (
                            ChangeType.modified if tracked.was_stable else ChangeType.appeared
                        )
                        tracked.was_stable = True
                        stable_rois.append(tracked.roi)
            else:
                new_roi = ROI(
                    x=x, y=y, w=w, h=h,
                    frame_id=frame_id,
                    change_type=ChangeType.appeared,
                    sentinel_score=1.0,
                    timestamp=timestamp,
                    pixel_hash=pixel_hash,
                )
                self.active_regions[key] = TrackedRegion(
                    roi=new_roi,
                    frames_seen=1,
                    last_seen_frame_id=frame_id,
                    last_pixel_hash=pixel_hash,
                )

        # Detect disappeared ROIs
        vanished = []
        for key, tracked in self.active_regions.items():
            if key not in current_keys:
                if tracked.was_stable:
                    gone_roi = ROI(
                        x=tracked.roi.x, y=tracked.roi.y,
                        w=tracked.roi.w, h=tracked.roi.h,
                        frame_id=frame_id,
                        change_type=ChangeType.disappeared,
                        sentinel_score=1.0,
                        timestamp=timestamp,
                        pixel_hash=tracked.roi.pixel_hash,
                    )
                    disappeared_rois.append(gone_roi)
                vanished.append(key)

        for key in vanished:
            del self.active_regions[key]

        return stable_rois, disappeared_rois