"""State management for tracking the last sync timestamp"""
import os
from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class StateManager:
    """Manage pipeline state for incremental loading"""
    
    def __init__(self, gcs_client, gcs_state_path: str = "state/last_sync.json"):
        """State lives only in GCS so stateless runs (Cloud Run Job) work."""
        self.gcs_client = gcs_client
        self.gcs_state_path = gcs_state_path

    def get_last_timestamp(self) -> Optional[str]:
        """Return last synced played_at from GCS, or None if no state yet."""
        try:
            state = self.gcs_client.download_json(self.gcs_state_path)
        except Exception as e:
            logger.warning(f"No state in GCS ({e}); doing initial load")
            return None
        return state.get("last_played_at") if isinstance(state, dict) else None

    def save_timestamp(self, timestamp: str) -> None:
        """Persist last synced played_at to GCS. Raises on failure."""
        state = {"last_played_at": timestamp, "updated_at": datetime.utcnow().isoformat()}
        self.gcs_client.upload_json(
            state,
            prefix=os.path.dirname(self.gcs_state_path),
            filename=os.path.basename(self.gcs_state_path),
        )
        logger.info(f"Saved state to GCS: {timestamp}")
