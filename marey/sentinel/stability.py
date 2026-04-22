from dataclasses import dataclass, field
import hashlib
import numpy as np

from marey.types import ROI, ChangeType

@dataclass
class TrackedRegion:
    roi: ROI
    frames_seen: int = 1
    last_seen_frame_id: str = ""

class StabilityGate:
    def __init__(self, stability_frames: int = 3):
        self.stability_frames = stability_frames
        self.active_regions: dict[str, TrackedRegion] = {}

    def hash_crop(self, crop: np.ndarray) -> str:
        """MD5 hash of the pixel data to detect content changes quickly."""
        return hashlib.md5(crop.tobytes()).hexdigest()

    def process_frame(self, frame_id: str, timestamp: float, new_rois: list[tuple[int, int, int, int]], full_frame: np.ndarray) -> tuple[list[ROI], list[ROI]]:
        """
        Takes raw bboxes, hashes their content, and tracks them over time.
        Returns:
            stable_rois: list of ROIs that just crossed the stability threshold.
            disappeared_rois: list of previously stable ROIs that disappeared.
        """
        current_frame_hashes = {}
        stable_rois = []

        # 1. Update/Add current regions
        for x, y, w, h in new_rois:
            # Prevent out-of-bounds crop
            max_y, max_x = full_frame.shape[:2]
            cx, cy = max(0, x), max(0, y)
            cw, ch = min(w, max_x - cx), min(h, max_y - cy)

            if cw <= 0 or ch <= 0:
                continue

            crop = full_frame[cy:cy+ch, cx:cx+cw]
            region_hash = self.hash_crop(crop)
            current_frame_hashes[region_hash] = (x, y, w, h)

            if region_hash in self.active_regions:
                # We've seen this exact content before
                tracked = self.active_regions[region_hash]
                tracked.frames_seen += 1
                tracked.last_seen_frame_id = frame_id
                tracked.roi.consecutive_frames = tracked.frames_seen

                # Check if it *just* became stable
                if tracked.frames_seen == self.stability_frames:
                    # Emitting as a new change
                    tracked.roi.change_type = ChangeType.modified if hasattr(tracked, 'was_stable') else ChangeType.appeared
                    tracked.roi.timestamp = timestamp
                    tracked.roi.frame_id = frame_id
                    tracked.was_stable = True
                    stable_rois.append(tracked.roi)
            else:
                # Brand new content
                new_roi = ROI(
                    x=x, y=y, w=w, h=h,
                    frame_id=frame_id,
                    change_type=ChangeType.appeared,
                    sentinel_score=1.0, # Placeholder, true diff could be passed
                    timestamp=timestamp,
                    pixel_hash=region_hash,
                )
                self.active_regions[region_hash] = TrackedRegion(
                    roi=new_roi,
                    frames_seen=1,
                    last_seen_frame_id=frame_id
                )

        # 2. Find vanished regions and cleanup
        disappeared_rois = []
        vanished_hashes = []

        for region_hash, tracked in self.active_regions.items():
            if region_hash not in current_frame_hashes:
                # Missing from this frame. Reset or emit disappearance.
                if getattr(tracked, 'was_stable', False):
                    # It was a stable region that is now gone
                    gone_roi = ROI(
                        x=tracked.roi.x, y=tracked.roi.y, w=tracked.roi.w, h=tracked.roi.h,
                        frame_id=frame_id,
                        change_type=ChangeType.disappeared,
                        sentinel_score=1.0,
                        timestamp=timestamp,
                        pixel_hash=tracked.roi.pixel_hash
                    )
                    disappeared_rois.append(gone_roi)
                vanished_hashes.append(region_hash)

        for v in vanished_hashes:
            del self.active_regions[v]

        return stable_rois, disappeared_rois
