"""State management untuk tracking last sync timestamp"""
import json
import os
from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class StateManager:
    """Manage ETL state untuk incremental loading"""
    
    def __init__(self, state_file: str = ".spotify_state.json", gcs_client=None, gcs_state_path: str = "state/last_sync.json"):
        """
        Initialize state manager
        
        Args:
            state_file: Local file path untuk state
            gcs_client: Optional GCSClient untuk cloud storage
            gcs_state_path: Path di GCS untuk state file
        """
        self.state_file = state_file
        self.gcs_client = gcs_client
        self.gcs_state_path = gcs_state_path
    
    def get_last_timestamp(self) -> Optional[str]:
        """
        Get last sync timestamp
        Priority: GCS > Local file
        
        Returns:
            ISO timestamp string atau None jika belum ada state
        """
        # Try GCS first (production)
        if self.gcs_client:
            try:
                state = self.gcs_client.download_json(self.gcs_state_path)
                if state and 'last_played_at' in state:
                    logger.info(f"Loaded state from GCS: {state['last_played_at']}")
                    return state['last_played_at']
            except Exception as e:
                logger.warning(f"Could not load state from GCS: {e}")
        
        # Fallback to local file
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
                    if 'last_played_at' in state:
                        logger.info(f"Loaded state from local file: {state['last_played_at']}")
                        return state['last_played_at']
            except Exception as e:
                logger.warning(f"Could not load state from local file: {e}")
        
        logger.info("No previous state found, will fetch initial data")
        return None
    
    def save_timestamp(self, timestamp: str) -> None:
        """
        Save last sync timestamp
        Saves to both local file and GCS (if available)
        
        Args:
            timestamp: ISO timestamp string dari played_at
        """
        state = {
            'last_played_at': timestamp,
            'updated_at': datetime.utcnow().isoformat()
        }
        
        # Save to local file
        try:
            with open(self.state_file, 'w') as f:
                json.dump(state, f, indent=2)
            logger.info(f"Saved state to local file: {timestamp}")
        except Exception as e:
            logger.error(f"Failed to save state to local file: {e}")
        
        # Save to GCS (production)
        if self.gcs_client:
            try:
                self.gcs_client.upload_json(state, prefix=os.path.dirname(self.gcs_state_path), filename=os.path.basename(self.gcs_state_path))
                logger.info(f"Saved state to GCS: {timestamp}")
            except Exception as e:
                logger.error(f"Failed to save state to GCS: {e}")
    
    def clear_state(self) -> None:
        """Clear state (untuk testing atau reset)"""
        if os.path.exists(self.state_file):
            os.remove(self.state_file)
            logger.info("Cleared local state file")
        
        if self.gcs_client:
            try:
                # GCS client might not have delete method, skip for now
                logger.info("GCS state clear not implemented")
            except Exception as e:
                logger.warning(f"Could not clear GCS state: {e}")
