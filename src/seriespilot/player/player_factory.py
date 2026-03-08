"""
Player Factory Module - Factory for creating media players
"""
from typing import Dict, Type, List
from .media_player import MediaPlayer
from .vlc_player import VLCPlayer
# from .mpv_player import MPVPlayer  # Example: Uncomment when MPV is fully implemented
class PlayerFactory:
    """Factory class for creating media players"""
    # Registry of available players
    _players: Dict[str, Type[MediaPlayer]] = {
        'vlc': VLCPlayer,
        # 'mpv': MPVPlayer,  # Example: Uncomment when MPV is fully implemented
    }
    # Player descriptions
    _descriptions: Dict[str, str] = {
        'vlc': 'VLC Media Player - Full-featured media player with python-vlc bindings',
        # 'mpv': 'MPV Media Player - Lightweight and highly configurable player (Template)',
    }
    @classmethod
    def get_available_players(cls) -> List[str]:
        """
        Get list of available player names
        Returns:
            List of available player names
        """
        return list(cls._players.keys())
    @classmethod
    def get_player_descriptions(cls) -> Dict[str, str]:
        """
        Get descriptions of available players
        Returns:
            Dictionary mapping player names to descriptions
        """
        return cls._descriptions.copy()
    @classmethod
    def create_player(cls, player_name: str) -> MediaPlayer:
        """
        Create a media player instance
        Args:
            player_name: Name of the player to create
        Returns:
            MediaPlayer instance
        Raises:
            ValueError: If player name is not supported
        """
        if player_name not in cls._players:
            available = ', '.join(cls._players.keys())
            raise ValueError(f"Unsupported player '{player_name}'. Available players: {available}")
        player_class = cls._players[player_name]
        return player_class()
    @classmethod
    def is_player_available(cls, player_name: str) -> bool:
        """
        Check if a player is available
        Args:
            player_name: Name of the player to check
        Returns:
            True if player is available
        """
        return player_name in cls._players
    @classmethod
    def register_player(cls, name: str, player_class: Type[MediaPlayer], description: str = ""):
        """
        Register a new player class
        Args:
            name: Name of the player
            player_class: Player class that extends MediaPlayer
            description: Description of the player
        """
        cls._players[name] = player_class
        cls._descriptions[name] = description
    @classmethod
    def get_default_player(cls) -> str:
        """
        Get the default player name
        Returns:
            Default player name
        """
        return 'vlc'
    @classmethod
    def validate_and_get_player(cls, player_name: str = None) -> str:
        """
        Validate player name and return valid player name
        Args:
            player_name: Requested player name (None for default)
        Returns:
            Valid player name
        Raises:
            ValueError: If requested player is not available
        """
        if player_name is None:
            return cls.get_default_player()
        if not cls.is_player_available(player_name):
            available = ', '.join(cls.get_available_players())
            raise ValueError(f"Player '{player_name}' is not available. Available players: {available}")
        return player_name
