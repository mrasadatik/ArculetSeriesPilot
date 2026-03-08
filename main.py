#!/usr/bin/env python3
"""
Arculet Series Pilot - Console-based episodic series player with modular media player support
Main entry point for the application
"""
import sys
import os
import argparse
# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
from seriespilot.ui.console_ui import ConsoleUI
from seriespilot.storage.json_storage import JSONStorage
from seriespilot.series.series_manager import SeriesManager
from seriespilot.playlist.playlist_generator import PlaylistGenerator
from seriespilot.player.player_factory import PlayerFactory
def show_supported_players():
    """Display supported media players"""
    print("\n" + "="*80)
    print("                    SUPPORTED MEDIA PLAYERS")
    print("="*80)
    players = PlayerFactory.get_available_players()
    descriptions = PlayerFactory.get_player_descriptions()
    default_player = PlayerFactory.get_default_player()
    for i, player_name in enumerate(players, 1):
        status = " (DEFAULT)" if player_name == default_player else ""
        description = descriptions.get(player_name, "No description available")
        print(f"\n{i}. {player_name.upper()}{status}")
        print(f"   {description}")
    print(f"\nTotal supported players: {len(players)}")
    print("="*80)
def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="Arculet Series Pilot - Console-based episodic series player",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                    # Use default VLC player
  python main.py --player vlc       # Explicitly use VLC player
  python main.py --list-players     # Show supported players
        """
    )
    parser.add_argument(
        '--player', '-p',
        type=str,
        default=None,
        help=f'Media player to use (default: {PlayerFactory.get_default_player()})'
    )
    parser.add_argument(
        '--list-players', '-l',
        action='store_true',
        help='List all supported media players and exit'
    )
    return parser.parse_args()
def main():
    """Main application entry point"""
    try:
        args = parse_arguments()
        # Show supported players if requested
        if args.list_players:
            show_supported_players()
            return
        # Validate and get player
        try:
            player_name = PlayerFactory.validate_and_get_player(args.player)
        except ValueError as e:
            print(f"\nError: {e}")
            print("\nUse --list-players to see supported players.")
            sys.exit(1)
        # Show player selection
        print(f"\n🎬 Using media player: {player_name.upper()}")
        if player_name == PlayerFactory.get_default_player():
            print("   (Default player)")
        # Initialize storage
        storage = JSONStorage()
        # Initialize components
        series_manager = SeriesManager(storage)
        playlist_generator = PlaylistGenerator()
        # Create player using factory
        player = PlayerFactory.create_player(player_name)
        # Initialize and run console UI
        console_ui = ConsoleUI(series_manager, playlist_generator, player, storage)
        console_ui.run()
    except KeyboardInterrupt:
        print("\n\nApplication terminated by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\nFatal error: {e}")
        sys.exit(1)
if __name__ == "__main__":
    main()
