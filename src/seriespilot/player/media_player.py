"""
Player Interface Module - Abstract interface for media players
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, Callable
from enum import Enum

class PlayerState(Enum):
    """Player state enumeration"""
    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"
    BUFFERING = "buffering"
    ERROR = "error"

class MediaPlayer(ABC):
    """Abstract base class for media players"""

    @abstractmethod
    def start_playback(self, playlist_path: str, start_episode: int = 1, series_code: str = None) -> bool:
        """
        Start playback from playlist
        Args:
            playlist_path: Path to M3U playlist file
            start_episode: Episode number to start from
            series_code: Series code for progress tracking
        Returns:
            True if playback started successfully
        """
        pass

    @abstractmethod
    def pause(self) -> bool:
        """
        Pause playback
        Returns:
            True if paused successfully
        """
        pass

    @abstractmethod
    def resume(self) -> bool:
        """
        Resume playback
        Returns:
            True if resumed successfully
        """
        pass

    @abstractmethod
    def stop(self) -> bool:
        """
        Stop playback
        Returns:
            True if stopped successfully
        """
        pass

    @abstractmethod
    def skip_to_next(self) -> bool:
        """
        Skip to next episode
        Returns:
            True if skipped successfully
        """
        pass

    @abstractmethod
    def jump_to_episode(self, episode_number: int) -> bool:
        """
        Jump to specific episode
        Args:
            episode_number: Episode number to jump to
        Returns:
            True if jumped successfully
        """
        pass

    @abstractmethod
    def get_current_episode(self) -> Optional[int]:
        """
        Get currently playing episode number
        Returns:
            Current episode number or None if not playing
        """
        pass

    @abstractmethod
    def get_state(self) -> PlayerState:
        """
        Get current player state
        Returns:
            Current player state
        """
        pass

    @abstractmethod
    def is_running(self) -> bool:
        """
        Check if player is running
        Returns:
            True if player is running
        """
        pass

    @abstractmethod
    def get_position(self) -> float:
        """
        Get current playback position in seconds
        Returns:
            Current position in seconds
        """
        pass

    @abstractmethod
    def get_duration(self) -> float:
        """
        Get total duration of current media in seconds
        Returns:
            Duration in seconds
        """
        pass

    @abstractmethod
    def set_episode_change_callback(self, callback: Callable[[int], None]):
        """
        Set callback for when episode changes
        Args:
            callback: Function to call when episode changes (receives episode number)
        """
        pass

    @abstractmethod
    def cleanup(self):
        """Clean up player resources"""
        pass

    def get_info(self) -> Dict[str, Any]:
        """
        Get player information
        Returns:
            Dictionary with player information
        """
        return {
            'state': self.get_state().value,
            'current_episode': self.get_current_episode(),
            'position': self.get_position(),
            'duration': self.get_duration(),
            'is_running': self.is_running()
        }
