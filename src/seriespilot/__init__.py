"""
Arculet Series Pilot Package
Console-based episodic series player with modular media player support
"""
__version__ = "1.0.0"
__author__ = "Arculet Studios"
__description__ = "Console-based episodic series player with modular media player support"
# Import main components for convenience
from .ui.console_ui import ConsoleUI
from .storage.json_storage import JSONStorage
from .series.series_manager import SeriesManager
from .playlist.playlist_generator import PlaylistGenerator
from .player.player_factory import PlayerFactory
from .player.media_player import MediaPlayer, PlayerState
__all__ = [
    'ConsoleUI',
    'JSONStorage',
    'SeriesManager',
    'PlaylistGenerator',
    'PlayerFactory',
    'MediaPlayer',
    'PlayerState'
]
