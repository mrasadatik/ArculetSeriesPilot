"""
Console UI Module - Beautiful ASCII-based user interface for the series player
"""
import os
import sys
import time
import threading
import re
from typing import Dict, Any, List, Optional, Tuple
from ..series.series_manager import SeriesManager
from ..playlist.playlist_generator import PlaylistGenerator
from ..player.media_player import MediaPlayer, PlayerState
from ..storage.json_storage import JSONStorage
from ..utils.extension_helper import ExtensionHelper
class ConsoleUI:
    """Console-based user interface with beautiful ASCII design"""
    def __init__(self, series_manager: SeriesManager, playlist_generator: PlaylistGenerator,
                 player: MediaPlayer, storage: JSONStorage):
        """
        Initialize Console UI
        Args:
            series_manager: Series management instance
            playlist_generator: Playlist generator instance
            player: Media player instance
            storage: Storage instance
        """
        self.series_manager = series_manager
        self.playlist_generator = playlist_generator
        self.player = player
        self.storage = storage
        self.extension_helper = ExtensionHelper()
        self.current_series_code = None
        self.current_season = None
        self.current_group_number = None  # Store the actual group number for array lookup
        self.current_config = None
        self.session_extensions = None
        self.session_media_settings = None
        
        # Command help system
        self.commands = {
            'cmd:b': 'Go back to previous step',
            'cmd:a': 'Abort and start over',
            'cmd:q': 'Quit the application',
            'cmd:h': 'Show this help message'
        }
        
        # Content type options
        self.content_types = {
            'season': 'Regular TV season',
            'ova': 'Original Video Animation (OVA)',
            'oad': 'Original Animation DVD/Disc (OAD)',
            'ona': 'Original Net Animation (ONA)',
            'extra': 'Extra content/episodes', 
            'special': 'Special episodes',
            'movie': 'Movie content',
            'recap': 'Recap episodes',
            'filler': 'Filler episodes'
        }
        
        # Set up episode change callback
        self.player.set_episode_change_callback(self._on_episode_change)
        
        # Set up progress callbacks
        if hasattr(self.player, 'set_progress_callback'):
            self.player.set_progress_callback(self._on_progress_update)
        if hasattr(self.player, 'set_completion_callback'):
            self.player.set_completion_callback(self._on_episode_completed)
    
    def _show_commands_help(self):
        """Display available commands"""
        print("\n" + "="*50)
        print("AVAILABLE COMMANDS:")
        print("="*50)
        for cmd, description in self.commands.items():
            print(f"  {cmd:<6} - {description}")
        print("="*50)
    
    def _handle_command(self, user_input: str) -> str:
        """
        Handle command input and return action
        Args:
            user_input: User input to check for commands
        Returns:
            'quit', 'abort', 'back', 'help', or 'continue'
        """
        if user_input.lower() == 'cmd:q':
            return 'quit'
        elif user_input.lower() == 'cmd:a':
            return 'abort' 
        elif user_input.lower() == 'cmd:b':
            return 'back'
        elif user_input.lower() == 'cmd:h':
            self._show_commands_help()
            return 'help'
        return 'continue'
    def run(self):
        """Main application loop"""
        try:
            self._show_header()
            while True:
                try:
                    # Step 1: Series Code and Resume Option
                    if not self._handle_series_selection():
                        continue
                    
                    # Step 2: File Extensions (if needed)
                    if not self._handle_file_extensions():
                        continue  # Abort and go back to series selection
                    
                    # Step 3: Episode Listing
                    episode_urls = self._handle_episode_listing()
                    if not episode_urls:
                        self._show_error("No episodes found. Please check the URL and try again.")
                        continue
                    
                    # Step 4: Media Settings (Optional)
                    self._handle_media_settings()
                    
                    # Step 5: Create Playlist Automatically
                    self._create_playlist_step(episode_urls)
                    
                    # Step 6: Ask what to do next
                    action_choice = self._ask_next_action_after_playlist()
                    if action_choice == 'ABORT':
                        continue  # Go back to series selection
                    elif action_choice == 'QUIT':
                        break  # Exit application
                    elif action_choice == 'ADD_ANOTHER':
                        continue  # Go back to add another series
                    elif action_choice == 'WATCH_NOW':
                        # Step 7: Episode Selection (only for playback)
                        start_episode = self._handle_start_episode_selection_for_playback()
                        if start_episode == 'ABORT':
                            continue  # Go back to series selection
                        elif start_episode == 'QUIT':
                            break  # Exit application
                        
                        # Step 8: Start Playback
                        if self._start_playback(episode_urls, start_episode):
                            # Step 9: Playback Control Loop
                            self._playback_control_loop()
                    
                    # Ask if user wants to continue with another series
                    continue_choice = self._ask_continue()
                    if continue_choice == 'QUIT':
                        break
                    elif continue_choice == 'ABORT':
                        continue  # Go back to series selection
                    elif not continue_choice:
                        break
                        
                except KeyboardInterrupt:
                    self._show_info("\nOperation cancelled by user.")
                    continue_choice = self._ask_continue()
                    if continue_choice == 'QUIT':
                        break
                    elif continue_choice == 'ABORT':
                        continue
                    elif not continue_choice:
                        break
        finally:
            self._cleanup()
    def _show_header(self):
        """Display application header"""
        self._clear_screen()
        # Get player info
        player_name = getattr(self.player, '__class__', type(self.player)).__name__
        player_display = player_name.replace('Player', '').upper()
        header = f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                          ARCULET SERIES PILOT                               ║
║                     Console-based Episodic Player                           ║
║                        with {player_display} Integration{' ' * (18 - len(player_display))}║
╚══════════════════════════════════════════════════════════════════════════════╝
        """
        print(header)
    def _clear_screen(self):
        """Clear the console screen"""
        os.system('cls' if os.name == 'nt' else 'clear')
    def _show_section(self, title: str):
        """Display section header"""
        print(f"\n{'='*80}")
        print(f"  {title.upper()}")
        print('='*80)
    def _show_info(self, message: str):
        """Display info message"""
        print(f"\n[INFO] {message}")
    def _show_error(self, message: str):
        """Display error message"""
        print(f"\n[ERROR] {message}")
    def _show_success(self, message: str):
        """Display success message"""
        print(f"\n[SUCCESS] {message}")
    def _get_input(self, prompt: str, default: str = None, allow_empty: bool = False, allow_abort: bool = True) -> str:
        """Get user input with compact command support and optional default"""
        while True:
            if default:
                display_prompt = f"{prompt} [{default}] (cmd:h): "
            else:
                display_prompt = f"{prompt} (cmd:h): "
            
            user_input = input(display_prompt).strip()
            
            # Handle commands first
            action = self._handle_command(user_input)
            if action in ['quit', 'abort', 'back']:
                return user_input.upper()  # Return the command in uppercase for compatibility
            elif action == 'help':
                continue
            
            # Use default if empty and default exists
            if not user_input and default:
                return default
                
            # Check if empty input is allowed
            if not user_input and not allow_empty:
                print("Input cannot be empty. Please enter a value.")
                continue
                
            return user_input
    def _get_yes_no(self, prompt: str, default: bool = None, allow_abort: bool = True) -> str:
        """Get yes/no input with compact command support"""
        while True:
            if default is True:
                options = "(Y/n/cmd:h)"
            elif default is False:
                options = "(y/N/cmd:h)"
            else:
                options = "(y/n/cmd:h)"
                
            display_prompt = f"{prompt} {options}: "
            user_input = input(display_prompt).strip().lower()
            
            # Handle commands first
            action = self._handle_command(user_input)
            if action in ['quit', 'abort', 'back']:
                return user_input.upper()  # Return command in uppercase for compatibility
            elif action == 'help':
                continue
            
            # Handle yes/no
            if user_input in ['y', 'yes']:
                return True
            elif user_input in ['n', 'no']:
                return False
            elif not user_input and default is not None:
                return default
            else:
                print("Please enter 'y' for yes, 'n' for no, or a command (cmd:h for help).")
    
    def _get_choice(self, prompt: str, choices: List[str], default: str = None) -> str:
        """
        Get choice from a list with compact command support
        Args:
            prompt: Choice prompt
            choices: List of valid choices
            default: Default choice
        Returns:
            Selected choice or command string
        """
        while True:
            print(f"\n{prompt}")
            for i, choice in enumerate(choices, 1):
                marker = " (default)" if choice == default else ""
                print(f"  {i}. {choice}{marker}")
            
            if default:
                try:
                    default_index = choices.index(default) + 1
                    display_prompt = f"Choose [1-{len(choices)}] [{default_index}] (cmd:h): "
                except ValueError:
                    display_prompt = f"Choose [1-{len(choices)}] (cmd:h): "
            else:
                display_prompt = f"Choose [1-{len(choices)}] (cmd:h): "
                
            user_input = input(display_prompt).strip()
            
            # Handle commands first
            action = self._handle_command(user_input)
            if action in ['quit', 'abort', 'back']:
                return user_input.upper()  # Return the command for caller to handle
            elif action == 'help':
                continue
            
            # Use default if empty
            if not user_input and default:
                return default
                
            # Try to parse as number
            try:
                choice_num = int(user_input)
                if 1 <= choice_num <= len(choices):
                    return choices[choice_num - 1]
                else:
                    print(f"Please enter a number between 1 and {len(choices)}.")
            except ValueError:
                print("Please enter a valid number or command (cmd:h for help).")
    def _get_number(self, prompt: str, min_val: int = None, max_val: int = None, default: int = None, allow_abort: bool = True) -> int:
        """Get numeric input from user with abort option"""
        while True:
            try:
                response = self._get_input(prompt, str(default) if default else None, allow_abort=allow_abort)
                
                # Handle abort/quit
                if response in ['ABORT', 'QUIT']:
                    return response
                
                number = int(response)
                if min_val is not None and number < min_val:
                    self._show_error(f"Number must be at least {min_val}")
                    continue
                if max_val is not None and number > max_val:
                    self._show_error(f"Number must be at most {max_val}")
                    continue
                return number
            except ValueError:
                self._show_error("Please enter a valid number.")
    def _handle_series_selection(self) -> bool:
        """Handle series code input and configuration loading with enhanced season management"""
        self._show_section("Step 1: Series Selection")
        
        while True:
            series_code = self._get_input("Enter series code/uid", allow_empty=False)
            
            # Handle commands
            action = self._handle_command(series_code)
            if action == 'quit':
                sys.exit(0)
            elif action == 'abort':
                return False  # Go back to main menu
            elif action == 'help':
                continue
            elif action == 'back':
                return False  # Cannot go back from first step
            
            if not series_code:
                self._show_error("Series code cannot be empty.")
                continue
                
            if not self.series_manager.validate_series_code(series_code):
                self._show_error("Invalid series code. Use only letters, numbers, hyphens, and underscores.")
                continue
                
            self.current_series_code = series_code
            break
        
        # Check if config exists
        existing_config = self.series_manager.get_series_config(series_code)
        if existing_config:
            self._show_info(f"Found existing configuration for '{existing_config.get('name', series_code)}'")
            
            # Check if series has content groups
            if existing_config.get('has_grouping', existing_config.get('has_groups', existing_config.get('has_seasons', False))):  # Support migration
                return self._handle_existing_grouped_series(existing_config)
            else:
                return self._handle_existing_single_series(existing_config)
        else:
            # Create new config
            self.current_config = self._create_new_config(series_code)
            if self.current_config is None:  # User aborted
                return False
            return True
    
    def _handle_existing_grouped_series(self, config: Dict[str, Any]) -> bool:
        """Handle series with content groups - show available groups and options"""
        content_groups = config.get('content_groups', [])
        
        # Handle backward compatibility - convert old dict structure to array
        if isinstance(content_groups, dict):
            content_groups = self._convert_old_groups_to_array(content_groups)
            config['content_groups'] = content_groups
        
        if not content_groups:
            self._show_error("Series marked as having content groups but none found.")
            return False
        
        # Display available content groups sorted by name
        self._show_section("Available Content Groups")
        sorted_groups = sorted(content_groups, key=lambda x: x.get('name', ''))
        
        print("Existing groups:")
        for i, group in enumerate(sorted_groups, 1):
            group_type = group.get('type', 'season')
            group_number = group.get('number', 1)
            episode_count = len(group.get('episodes', []))
            display_name = group.get('name', f"{group_type.title()} {group_number}")
            print(f"  {i}. {display_name} ({episode_count} episodes)")
        
        # Enhanced selection interface
        print(f"\nSelection options:")
        print(f"  Enter number (1-{len(sorted_groups)}) to play existing group")
        print(f"  Add new group:")
        print(f"\t  Enter 'a:type:number' to add new group (e.g., a:season:2, a:ova:1)")
        print(f"\t  Enter 'a:number:number' to add by position (e.g., a:1:1, a:2:1)")
        print(f"\t  Enter 'a:type' to add type only (e.g., a:season, a:ova)")
        print(f"\t  Enter 'a:number' to add by position only (e.g., a:1, a:2)")
        print(f"\t  Enter 'a:r:type:number' for custom type (e.g., a:r:plot:1)")
        print(f"\t  Enter 'a:i' for interactive mode")
        print(f"\t  Enter 'a:h' for content type help")
        print(f"  Enter 'm:s' to modify configuration")
        
        while True:
            choice = self._get_input("Select group or action", allow_empty=False)
            
            # Handle commands
            action = self._handle_command(choice) if isinstance(choice, str) else 'continue'
            if action == 'quit':
                sys.exit(0)
            elif action == 'abort':
                return False
            elif action == 'back':
                continue
            elif action == 'help':
                continue
            
            # Parse input
            if choice in ['modify', 'm:s']:
                # Modify existing configuration
                self.current_config = self._modify_existing_config(config)
                if self.current_config is None:
                    return False
                return True
                
            elif choice == 'a:i':
                # Interactive mode for adding new group
                new_group_config = self._add_content_group_interactive(content_groups)
                if new_group_config is None:
                    continue  # User aborted, go back to selection
                
                # Add the new group to config array
                content_groups.append(new_group_config)
                config['content_groups'] = content_groups
                
                # Save updated config
                self.series_manager.save_series_config(self.current_series_code, config)
                self._show_success(f"Content group '{new_group_config['name']}' added successfully!")
                
                # Set current group and config
                self.current_season = f"{new_group_config['type']}_{new_group_config['number']}"
                self.current_group_number = new_group_config['number']
                self.current_config = config
                return True
                
            elif choice == 'a:h':
                # Show content type help
                self._show_content_type_help()
                continue
                
            elif choice.startswith('a:'):
                # Add new content group with various formats
                add_result = self._handle_add_content_group_syntax(choice, content_groups)
                if add_result is None:
                    continue  # Invalid input, try again
                elif add_result == 'ABORT':
                    continue  # User aborted, go back to selection
                else:
                    # Success - add_result is the new group config
                    content_groups.append(add_result)
                    config['content_groups'] = content_groups
                    
                    # Save updated config
                    self.series_manager.save_series_config(self.current_series_code, config)
                    self._show_success(f"Content group '{add_result['name']}' added successfully!")
                    
                    # Set current group and config
                    self.current_season = f"{add_result['type']}_{add_result['number']}"
                    self.current_group_number = add_result['number'] 
                    self.current_config = config
                    return True
                
            elif choice.isdigit():
                # Play existing group by number
                try:
                    choice_num = int(choice)
                    if 1 <= choice_num <= len(sorted_groups):
                        selected_group = sorted_groups[choice_num - 1]
                        group_type = selected_group.get('type', 'season')
                        group_number = selected_group.get('number', 1)
                        
                        self.current_season = f"{group_type}_{group_number}"
                        self.current_config = config
                        
                        # Check for resume option
                        last_episode = self.storage.get_last_played_episode(self.current_series_code, self.current_season)
                        if last_episode > 1:
                            resume_choice = self._get_yes_no(f"Resume from last watched episode {last_episode}?", True)
                            action = self._handle_command(resume_choice) if isinstance(resume_choice, str) else 'continue'
                            if action == 'quit':
                                sys.exit(0)
                            elif action == 'abort':
                                return False
                        return True
                    else:
                        self._show_error(f"Please enter a number between 1 and {len(sorted_groups)}")
                        continue
                except ValueError:
                    self._show_error("Invalid number")
                    continue
            else:
                self._show_error("Invalid input. Enter a number, 'a:type:number', or 'modify'.")
                continue
    
    def _convert_old_groups_to_array(self, old_groups: dict) -> list:
        """Convert old dict-based groups to new array format"""
        new_groups = []
        for key, group_data in old_groups.items():
            # Try to extract type and number from old key format
            group_type = group_data.get('type', 'season')
            
            # Try to extract number from key (e.g., 's1' -> 1)
            number_match = re.search(r'\d+', key)
            group_number = int(number_match.group()) if number_match else 1
            
            new_group = {
                'type': group_type,
                'number': group_number,
                'name': group_data.get('name', f"{group_type.title()} {group_number}"),
                'base_url': group_data.get('base_url', group_data.get('url', '')),
                'file_extensions': group_data.get('file_extensions', []),
                'episodes': group_data.get('episodes', []),
                'media_settings': group_data.get('media_settings', {})
            }
            new_groups.append(new_group)
        
        return new_groups
    
    def _create_content_group_config_array(self, group_type: str, group_number: int, group_name: str = None) -> Optional[Dict[str, Any]]:
        """Create configuration for a new content group in array format"""
        self._show_section(f"Configure Content Group '{group_type} {group_number}'")
        
        # Use provided name or ask for it
        if group_name is None:
            # Generate default display name and ask for custom name
            default_name = self._generate_default_group_name(group_type, group_number)
            group_name = self._get_input(f"Enter display name", default=default_name)
            
            # Handle commands
            action = self._handle_command(group_name)
            if action == 'quit':
                sys.exit(0)
            elif action in ['abort', 'back']:
                return None
        
        # Get group URL
        group_url = self._get_input("Enter URL/directory path", allow_empty=False)
        
        # Handle commands
        action = self._handle_command(group_url)
        if action == 'quit':
            sys.exit(0)
        elif action in ['abort', 'back']:
            return None
        
        if not self.series_manager.validate_url(group_url):
            self._show_error("Invalid URL format.")
            return None
        
        # Create group config structure
        group_config = {
            'type': group_type,
            'number': group_number,
            'name': group_name,
            'base_url': group_url,
            'file_extensions': [],  # Start empty, will be populated by dynamic scanning
            'episodes': [],
            'media_settings': {
                'default_audio': 'English',
                'default_subtitles': 'English',
                'audio_forbidden_words': [],
                'subtitle_forbidden_words': []
            }
        }
        
        # Get episode identifier config for this group
        identifier_config = self._get_episode_identifier_config()
        if identifier_config is None:
            return None
        elif identifier_config != 'SKIP':
            group_config['episode_identifiers'] = identifier_config
        
        return group_config
    
    def _generate_default_group_name(self, group_type: str, group_number: int) -> str:
        """Generate default display name for a group"""
        if group_type == "season":
            return f"Season {group_number}"
        elif group_type in self.content_types:
            type_description = self.content_types[group_type]
            if "(" in type_description and ")" in type_description:
                # Extract abbreviation like (OVA)
                abbrev = type_description.split("(")[1].split(")")[0]
                return f"{abbrev} {group_number}"
            else:
                return f"{group_type.title()} {group_number}"
        else:
            # Custom type
            return f"{group_type.title()} {group_number}"
    
    def _show_content_type_help(self):
        """Display available content types"""
        print("\n" + "="*80)
        print("AVAILABLE CONTENT TYPES:")
        print("="*80)
        for i, (key, description) in enumerate(self.content_types.items(), 1):
            print(f"  {i}. {key:<8} - {description}")
        print("="*80)
    
    def _add_content_group_interactive(self, existing_groups: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Interactive mode for adding new content group"""
        self._show_section("Adding new content group:")
        
        print("\nContent Grouping Configuration:")
        self._show_content_type_help()
        
        print("\nFlexible Selection:")
        print("  [Enter]         - Default season grouping (will ask for number)")
        print("  type:number     - e.g., season:1, ova:2")
        print("  number:number   - e.g., 1:1, 2:1 (type by position)")
        print("  type only       - e.g., season, ova (will ask for number)")
        print("  number only     - e.g., 1, 2 (will ask for number)")
        print("  r:type:number   - Custom type, e.g., r:plot:1")
        
        while True:
            selection = self._get_input("Select content grouping", allow_empty=True)
            
            # Handle commands
            action = self._handle_command(selection) if isinstance(selection, str) else 'continue'
            if action == 'quit':
                sys.exit(0)
            elif action in ['abort', 'back']:
                return None
            elif action == 'help':
                continue
            
            # Parse selection
            result = self._parse_interactive_selection(selection, existing_groups)
            if result is None:
                continue  # Invalid input, try again
            elif result == 'ABORT':
                return None
            else:
                return result  # Success
    
    def _parse_interactive_selection(self, selection: str, existing_groups: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Parse interactive selection input"""
        if not selection.strip():
            # Default season grouping
            group_type = "season"
            group_number = self._get_next_available_number(group_type, existing_groups)
            number_input = self._get_input(f"Enter {group_type} number", default=str(group_number))
            
            # Handle commands
            action = self._handle_command(number_input) if isinstance(number_input, str) else 'continue'
            if action == 'quit':
                sys.exit(0)
            elif action in ['abort', 'back']:
                return 'ABORT'
            
            try:
                group_number = int(number_input)
            except ValueError:
                self._show_error("Number must be an integer")
                return None
                
        elif ':' in selection:
            parts = selection.split(':')
            if len(parts) == 2:
                # type:number or number:number format
                first, second = parts[0].strip(), parts[1].strip()
                
                if first.isdigit() and second.isdigit():
                    # number:number format - type by position
                    type_pos = int(first)
                    group_number = int(second)
                    
                    types_list = list(self.content_types.keys())
                    if 1 <= type_pos <= len(types_list):
                        group_type = types_list[type_pos - 1]
                    else:
                        self._show_error(f"Type position must be 1-{len(types_list)}")
                        return None
                elif first.isdigit():
                    self._show_error("Use format number:number for position selection")
                    return None
                else:
                    # type:number format
                    group_type = first
                    try:
                        group_number = int(second)
                    except ValueError:
                        self._show_error("Number must be an integer")
                        return None
                        
            elif len(parts) == 3 and parts[0] == 'r':
                # r:type:number format - custom type
                group_type = parts[1].strip()
                try:
                    group_number = int(parts[2].strip())
                except ValueError:
                    self._show_error("Number must be an integer")
                    return None
            else:
                self._show_error("Invalid format. Use type:number, number:number, or r:type:number")
                return None
                
        elif selection.isdigit():
            # number only - type by position, ask for number
            type_pos = int(selection)
            types_list = list(self.content_types.keys())
            
            if 1 <= type_pos <= len(types_list):
                group_type = types_list[type_pos - 1]
                group_number = self._get_next_available_number(group_type, existing_groups)
                number_input = self._get_input(f"Enter {group_type} number", default=str(group_number))
                
                # Handle commands
                action = self._handle_command(number_input) if isinstance(number_input, str) else 'continue'
                if action == 'quit':
                    sys.exit(0)
                elif action in ['abort', 'back']:
                    return 'ABORT'
                
                try:
                    group_number = int(number_input)
                except ValueError:
                    self._show_error("Number must be an integer")
                    return None
            else:
                self._show_error(f"Position must be 1-{len(types_list)}")
                return None
                
        elif selection in self.content_types:
            # type only - ask for number
            group_type = selection
            group_number = self._get_next_available_number(group_type, existing_groups)
            number_input = self._get_input(f"Enter {group_type} number", default=str(group_number))
            
            # Handle commands
            action = self._handle_command(number_input) if isinstance(number_input, str) else 'continue'
            if action == 'quit':
                sys.exit(0)
            elif action in ['abort', 'back']:
                return 'ABORT'
            
            try:
                group_number = int(number_input)
            except ValueError:
                self._show_error("Number must be an integer")
                return None
        else:
            self._show_error("Invalid selection. Please try again.")
            return None
        
        # Check if group already exists
        if any(g['type'] == group_type and g['number'] == group_number for g in existing_groups):
            self._show_error(f"Group {group_type} {group_number} already exists.")
            return None
        
        # Get display name
        default_name = self._generate_default_group_name(group_type, group_number)
        group_name = self._get_input(f"Enter display name", default=default_name)
        
        # Handle commands
        action = self._handle_command(group_name) if isinstance(group_name, str) else 'continue'
        if action == 'quit':
            sys.exit(0)
        elif action in ['abort', 'back']:
            return 'ABORT'
        
        # Create the group configuration
        return self._create_content_group_config_array(group_type, group_number, group_name)
    
    def _get_next_available_number(self, group_type: str, existing_groups: List[Dict[str, Any]]) -> int:
        """Get next available number for a group type"""
        used_numbers = [g['number'] for g in existing_groups if g['type'] == group_type]
        if not used_numbers:
            return 1
        return max(used_numbers) + 1
    
    def _handle_add_content_group_syntax(self, choice: str, existing_groups: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Handle various a: syntax for adding content groups"""
        if choice == 'a:h':
            self._show_content_type_help()
            return None
        
        parts = choice[2:].split(':')
        
        if len(parts) == 1:
            # a:type or a:number format
            part = parts[0].strip()
            
            if part.isdigit():
                # a:number format - type by position, ask for number
                type_pos = int(part)
                types_list = list(self.content_types.keys())
                
                if 1 <= type_pos <= len(types_list):
                    group_type = types_list[type_pos - 1]
                    group_number = self._get_next_available_number(group_type, existing_groups)
                    number_input = self._get_input(f"Enter {group_type} number", default=str(group_number))
                    
                    # Handle commands
                    action = self._handle_command(number_input) if isinstance(number_input, str) else 'continue'
                    if action == 'quit':
                        sys.exit(0)
                    elif action in ['abort', 'back']:
                        return 'ABORT'
                    
                    try:
                        group_number = int(number_input)
                    except ValueError:
                        self._show_error("Number must be an integer")
                        return None
                else:
                    self._show_error(f"Position must be 1-{len(types_list)}")
                    return None
                    
            elif part in self.content_types:
                # a:type format - ask for number
                group_type = part
                group_number = self._get_next_available_number(group_type, existing_groups)
                number_input = self._get_input(f"Enter {group_type} number", default=str(group_number))
                
                # Handle commands
                action = self._handle_command(number_input) if isinstance(number_input, str) else 'continue'
                if action == 'quit':
                    sys.exit(0)
                elif action in ['abort', 'back']:
                    return 'ABORT'
                
                try:
                    group_number = int(number_input)
                except ValueError:
                    self._show_error("Number must be an integer")
                    return None
            else:
                self._show_error(f"Unknown content type: {part}")
                return None
                
        elif len(parts) == 2:
            # a:type:number or a:number:number format
            first, second = parts[0].strip(), parts[1].strip()
            
            if first.isdigit() and second.isdigit():
                # a:number:number format - type by position
                type_pos = int(first)
                group_number = int(second)
                
                types_list = list(self.content_types.keys())
                if 1 <= type_pos <= len(types_list):
                    group_type = types_list[type_pos - 1]
                else:
                    self._show_error(f"Type position must be 1-{len(types_list)}")
                    return None
            elif first.isdigit():
                self._show_error("Use format a:number:number for position selection")
                return None
            else:
                # a:type:number format
                group_type = first
                try:
                    group_number = int(second)
                except ValueError:
                    self._show_error("Number must be an integer")
                    return None
                    
        elif len(parts) == 3 and parts[0] == 'r':
            # a:r:type:number format - custom type
            group_type = parts[1].strip()
            try:
                group_number = int(parts[2].strip())
            except ValueError:
                self._show_error("Number must be an integer")
                return None
        else:
            self._show_error("Invalid format. Use a:type:number, a:number:number, a:type, a:number, or a:r:type:number")
            return None
        
        # Check if group already exists
        if any(g['type'] == group_type and g['number'] == group_number for g in existing_groups):
            self._show_error(f"Group {group_type} {group_number} already exists.")
            return None
        
        self._show_info(f"Adding new content group '{group_type} {group_number}'")
        
        # Create configuration for new group
        return self._create_content_group_config_array(group_type, group_number)
    
    def _handle_existing_single_series(self, config: Dict[str, Any]) -> bool:
        """Handle series without seasons"""
        use_existing = self._get_yes_no("Use existing configuration?", True)
        action = self._handle_command(use_existing) if isinstance(use_existing, str) else 'continue'
        if action == 'quit':
            sys.exit(0)
        elif action == 'abort':
            return False
        elif action == 'help':
            return self._handle_series_selection()  # Restart this step
        elif use_existing:
            self.current_config = config
            self.current_season = None
            
            # Check for resume option
            last_episode = self.storage.get_last_played_episode(self.current_series_code, self.current_season)
            if last_episode > 1:
                resume_choice = self._get_yes_no(f"Resume from last watched episode {last_episode}?", True)
                action = self._handle_command(resume_choice) if isinstance(resume_choice, str) else 'continue'
                if action == 'quit':
                    sys.exit(0)
                elif action == 'abort':
                    return False
            return True
        else:
            # User wants to modify config
            self.current_config = self._modify_existing_config(config)
            if self.current_config is None:  # User aborted
                return False
            return True
    
    def _select_from_available_seasons(self, season_list: List[int]) -> Optional[int]:
        """Select a season from the available seasons list"""
        if len(season_list) == 1:
            season_num = season_list[0]
            self._show_info(f"Using Season {season_num}")
            return season_num
        
        # Multiple seasons - let user choose
        print(f"\nSelect season to play:")
        for i, season_num in enumerate(season_list, 1):
            print(f"  {i}. Season {season_num}")
        
        while True:
            choice = self._get_number("Select season", min_val=1, max_val=len(season_list))
            
            # Handle commands
            if choice == 'ABORT':
                return 'ABORT'
            elif choice == 'QUIT':
                return 'QUIT'
                
            if 1 <= choice <= len(season_list):
                return season_list[choice - 1]
            else:
                self._show_error(f"Please enter a number between 1 and {len(season_list)}")
    
    def _create_content_group_config(self, group_key: str) -> Optional[Dict[str, Any]]:
        """Create configuration for a new content group"""
        self._show_section(f"Configure Content Group '{group_key}'")
        
        # Get content type
        content_type = self._get_content_type()
        if content_type is None:
            return None
        
        # Get display name
        default_name = f"{content_type.title()} {group_key}"
        group_name = self._get_input(f"Enter display name", default=default_name)
        
        # Handle commands
        action = self._handle_command(group_name)
        if action == 'quit':
            sys.exit(0)
        elif action in ['abort', 'back']:
            return None
        
        # Get group URL
        group_url = self._get_input("Enter URL/directory path", allow_empty=False)
        
        # Handle commands
        action = self._handle_command(group_url)
        if action == 'quit':
            sys.exit(0)
        elif action in ['abort', 'back']:
            return None
        
        if not self.series_manager.validate_url(group_url):
            self._show_error("Invalid URL format.")
            return None
        
        # Create group config structure
        group_config = {
            'type': content_type,
            'name': group_name,
            'base_url': group_url,
            'episodes': []
        }
        
        # Get episode identifier config for this group
        identifier_config = self._get_episode_identifier_config()
        if identifier_config is None:
            return None
        elif identifier_config != 'SKIP':
            group_config['episode_identifiers'] = identifier_config
        
        return group_config
    
    def _get_content_type(self) -> Optional[str]:
        """Get content type from user with shortcut support"""
        self._show_section("Content Type Selection")
        
        # Show available types
        type_list = list(self.content_types.keys())
        print("Available content types:")
        for i, (type_key, description) in enumerate(self.content_types.items(), 1):
            marker = " (default)" if type_key == "season" else ""
            print(f"  {i}. {type_key}: {description}{marker}")
        
        print(f"\nEnter number (1-{len(type_list)}), type key (e.g., 'season'), or 'r:custom' for custom type")
        
        while True:
            choice = self._get_input("Select content type", default="season")
            
            # Handle commands
            action = self._handle_command(choice)
            if action == 'quit':
                sys.exit(0)
            elif action in ['abort', 'back']:
                return None
            elif action == 'help':
                continue
            
            # Handle custom type with 'r:' prefix
            if choice.startswith('r:'):
                custom_type = choice[2:].strip()
                if custom_type:
                    return custom_type
                else:
                    self._show_error("Please specify a custom type after 'r:' (e.g., 'r:twist')")
                    continue
            
            # Try as number
            try:
                choice_num = int(choice)
                if 1 <= choice_num <= len(type_list):
                    return type_list[choice_num - 1]
                else:
                    self._show_error(f"Please enter a number between 1 and {len(type_list)}")
                    continue
            except ValueError:
                pass
            
            # Try as type key
            if choice in self.content_types:
                return choice
            
            # Try partial match
            matches = [t for t in type_list if t.startswith(choice.lower())]
            if len(matches) == 1:
                return matches[0]
            elif len(matches) > 1:
                self._show_error(f"Ambiguous input. Matches: {', '.join(matches)}")
                continue
            
            self._show_error("Invalid input. Enter number, type key, or 'r:custom'")
    
    def _get_content_grouping_config(self) -> Optional[Dict[str, Any]]:
        """Get content grouping configuration with enhanced selection interface"""
        print("\nContent Grouping Configuration:")
        print("Available content types:")
        
        type_list = list(self.content_types.keys())
        for i, (type_key, description) in enumerate(self.content_types.items(), 1):
            print(f"  {i}. {type_key} - {description}")
        print()
        
        print("Flexible Selection:")
        print("  [Enter]         - Default season grouping (will ask for number)")
        print("  type:number     - e.g., season:1, ova:2")
        print("  number:number   - e.g., 1:1, 2:1 (type by position)")
        print("  type only       - e.g., season, ova (will ask for number)")
        print("  number only     - e.g., 1, 2 (will ask for number)")
        print("  r:type:number   - Custom type, e.g., r:plot:1")
        print("  s:g             - Skip grouping")
        print()
        
        while True:
            choice = self._get_input("Select content grouping", "", allow_empty=True)
            
            # Handle commands
            action = self._handle_command(choice) if isinstance(choice, str) else 'continue'
            if action == 'quit':
                return 'QUIT'
            elif action == 'abort':
                return 'ABORT'
            elif action != 'continue':
                continue
            
            # Handle empty input (default season grouping)
            if not choice:
                return self._configure_group_with_number("season", "1")
            
            # Handle skip grouping
            if choice.lower() == 's:g':
                return {'has_groups': False}
            
            # Handle no grouping alternatives
            if choice.lower() in ['n', 'no']:
                return {'has_groups': False}
            
            # Parse the input
            if ':' in choice:
                parts = choice.split(':')
                if len(parts) == 2:
                    part1, part2 = parts[0].strip(), parts[1].strip()
                    
                    # Handle r:type:number format
                    if part1 == 'r':
                        self._show_error("Use r:type:number format (e.g., r:plot:1)")
                        continue
                    
                    # Handle type:number or number:number
                    if part1.isdigit():
                        # number:number format
                        try:
                            type_num = int(part1)
                            if 1 <= type_num <= len(type_list):
                                group_type = type_list[type_num - 1]
                                return self._configure_group_with_number(group_type, part2)
                            else:
                                self._show_error(f"Invalid type number. Use 1-{len(type_list)}")
                                continue
                        except ValueError:
                            self._show_error("Invalid format.")
                            continue
                    else:
                        # type:number format
                        if part1 in self.content_types:
                            return self._configure_group_with_number(part1, part2)
                        else:
                            self._show_error(f"Unknown content type '{part1}'. Available: {', '.join(type_list)}")
                            continue
                            
                elif len(parts) == 3 and parts[0] == 'r':
                    # r:type:number format
                    custom_type = parts[1].strip()
                    number = parts[2].strip()
                    return self._configure_group_with_number(custom_type, number)
                else:
                    self._show_error("Invalid format. Use type:number or r:type:number")
                    continue
            else:
                # Single input - type or number
                if choice.isdigit():
                    # Number only - ask for number later
                    try:
                        type_num = int(choice)
                        if 1 <= type_num <= len(type_list):
                            group_type = type_list[type_num - 1]
                            # Ask for number
                            number_input = self._get_input(f"Enter {group_type} number", "1")
                            if number_input in ['ABORT', 'QUIT']:
                                return number_input
                            return self._configure_group_with_number(group_type, number_input)
                        else:
                            self._show_error(f"Invalid type number. Use 1-{len(type_list)}")
                            continue
                    except ValueError:
                        self._show_error("Invalid number.")
                        continue
                else:
                    # Type only - ask for number later
                    if choice in self.content_types:
                        # Ask for number
                        number_input = self._get_input(f"Enter {choice} number", "1")
                        if number_input in ['ABORT', 'QUIT']:
                            return number_input
                        return self._configure_group_with_number(choice, number_input)
                    else:
                        # Check for partial match
                        matches = [t for t in type_list if t.startswith(choice.lower())]
                        if len(matches) == 1:
                            group_type = matches[0]
                            number_input = self._get_input(f"Enter {group_type} number", "1")
                            if number_input in ['ABORT', 'QUIT']:
                                return number_input
                            return self._configure_group_with_number(group_type, number_input)
                        elif len(matches) > 1:
                            self._show_error(f"Ambiguous input. Matches: {', '.join(matches)}")
                            continue
                        else:
                            self._show_error(f"Unknown content type '{choice}'. Use r:{choice}:number for custom type.")
                            continue
    
    def _configure_group_with_number(self, group_type: str, number: str) -> Dict[str, Any]:
        """Configure group with type and number, asking for display name"""
        try:
            group_number = int(number)
        except ValueError:
            # Allow string numbers for custom keys
            group_number = number
        
        # Generate default display name
        if group_type == "season":
            default_name = f"Season {group_number}"
        elif group_type in self.content_types:
            type_description = self.content_types[group_type]
            if "(" in type_description and ")" in type_description:
                # Extract abbreviation like (OVA)
                abbrev = type_description.split("(")[1].split(")")[0]
                default_name = f"{abbrev} {group_number}"
            else:
                default_name = f"{group_type.title()} {group_number}"
        else:
            # Custom type
            default_name = f"{group_type.title()} {group_number}"
        
        # Ask for display name
        display_name = self._get_input(f"Enter display name", default_name)
        if display_name in ['ABORT', 'QUIT']:
            return display_name
        
        return {
            'has_groups': True,
            'group_type': group_type,
            'group_number': group_number,
            'group_name': display_name
        }
    
    def _create_season_config(self, season_number: int) -> Optional[Dict[str, Any]]:
        """Legacy method - create configuration for a season (redirects to content group)"""
        return self._create_content_group_config(str(season_number))
    
    def _get_episode_identifier_config(self) -> Optional[Dict[str, Any]]:
        """Get episode identifier configuration from user"""
        use_identifiers = self._get_yes_no("Use episode identifiers for ordering?", False)
        
        # Handle commands
        action = self._handle_command(use_identifiers) if isinstance(use_identifiers, str) else 'continue'
        if action == 'quit':
            sys.exit(0)
        elif action == 'abort':
            return None
        elif action == 'help':
            return self._get_episode_identifier_config()  # Restart
        
        if not use_identifiers:
            return 'SKIP'  # Skip identifier configuration
        
        # Basic identifier configuration
        identifier_config = {
            'enabled': True,
            'patterns': [],
            'user_patterns': [],
            'detection_mode': 'pattern_based'
        }
        
        # Ask for example episode name for pattern detection
        example = self._get_input("Enter example episode filename for pattern detection", allow_empty=True)
        action = self._handle_command(example) if isinstance(example, str) else 'continue'
        if action == 'quit':
            sys.exit(0)
        elif action == 'abort':
            return None
        
        if example:
            # Try to detect pattern from example
            detected_patterns = self._detect_pattern_from_example(example)
            if detected_patterns:
                identifier_config['patterns'] = detected_patterns
                self._show_success(f"Detected patterns: {', '.join(detected_patterns)}")
        
        return identifier_config
    
    def _detect_pattern_from_example(self, example: str) -> List[str]:
        """Detect episode identifier patterns from example filename"""
        patterns = []
        example_lower = example.lower()
        
        # Common patterns to detect
        if 'e' in example_lower and any(char.isdigit() for char in example):
            if 's' in example_lower:
                patterns.append('S\\d+E\\d+')  # S01E01 format
            else:
                patterns.append('E\\d+')  # E01 format
        
        if 'ep' in example_lower:
            patterns.append('EP\\d+')  # EP01 format
            
        if 'episode' in example_lower:
            patterns.append('Episode\\s*\\d+')  # Episode 01 format
        
        # Look for simple number patterns
        import re
        if re.search(r'\d{2,3}', example):
            patterns.append('\\d{2,3}')  # 2-3 digit numbers
        
        return patterns
    def _select_season(self, config: Dict[str, Any]) -> Optional[int]:
        """Select season from available seasons (legacy method, use _select_from_available_seasons instead)"""
        seasons = config.get('seasons', {})
        if not seasons:
            self._show_error("No seasons found in configuration.")
            return None
            
        season_list = sorted([int(s) for s in seasons.keys()])
        return self._select_from_available_seasons(season_list)
    
    def _modify_existing_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Allow user to modify existing configuration"""
        self._show_section("Configuration Modification")
        
        # Show current config summary
        self._show_config_summary(config)
        
        print("\nWhat would you like to modify?")
        print("1. Series information (name, seasons)")
        print("2. Media settings (audio/subtitles, forbidden words)")
        print("3. File extensions")
        print("4. Season URL")
        print("5. Nothing - use as is")
        
        choice = self._get_number("Select option", min_val=1, max_val=5, default=5)
        
        if choice == 'ABORT':
            return None
        elif choice == 'QUIT':
            sys.exit(0)
        
        # Handle modification based on choice
        if choice == 1:
            config = self._modify_series_info(config)
        elif choice == 2:
            config = self._modify_media_settings_config(config)
        elif choice == 3:
            config = self._modify_extensions_config(config)
        elif choice == 4:
            config = self._modify_season_url(config)
        
        return config
    def _show_config_summary(self, config: Dict[str, Any]):
        """Display configuration summary"""
        print(f"\nCurrent configuration for '{config.get('name', 'Unknown')}':")
        print(f"  Has content grouping: {'Yes' if config.get('has_grouping', config.get('has_groups', config.get('has_seasons', False))) else 'No'}")
        if config.get('has_grouping', config.get('has_groups', config.get('has_seasons', False))):
            content_groups = config.get('content_groups', config.get('seasons', {}))
            
            # Handle both array and old dict format
            if isinstance(content_groups, list):
                # New array format
                group_names = [f"{g['type']} {g['number']}" for g in content_groups]
                print(f"  Content groups: {', '.join(sorted(group_names))}")
            elif isinstance(content_groups, dict):
                # Old dict format (backward compatibility)
                print(f"  Content groups: {', '.join(sorted(content_groups.keys()))}")
            else:
                print(f"  Content groups: None")
        else:
            print(f"  Base URL: {config.get('base_url', config.get('url', 'Not set'))}")  # Backward compatibility
        extensions = config.get('file_extensions', [])
        print(f"  Extensions: {', '.join(extensions)}")
        media_settings = config.get('media_settings', {})
        print(f"  Audio: {media_settings.get('default_audio', 'English')}")
        print(f"  Subtitles: {media_settings.get('default_subtitles', 'English')}")
    def _create_new_config(self, series_code: str) -> Dict[str, Any]:
        """Create new series configuration"""
        self._show_section("New Series Configuration")
        
        # Get series name
        series_name = self._get_input("Enter series name", series_code)
        if series_name == 'ABORT':
            return None
        elif series_name == 'QUIT':
            sys.exit(0)
        
        # Get content grouping configuration
        group_config = self._get_content_grouping_config()
        if group_config is None:
            return None
        elif group_config == 'ABORT':
            return None
        elif group_config == 'QUIT':
            sys.exit(0)
            
        has_groups = group_config['has_groups']
        group_number = group_config.get('group_number')
        group_url = group_config.get('group_url', "")
        group_type = group_config.get('group_type', "season")
        group_name = group_config.get('group_name', "")
        
        # Get content group URL if grouping is enabled
        if has_groups and not group_url:
            while True:
                prompt = f"Enter {group_type} URL"
                group_url = self._get_input(prompt)
                if group_url == 'ABORT':
                    return None
                elif group_url == 'QUIT':
                    sys.exit(0)
                
                if not group_url:
                    self._show_error("URL cannot be empty.")
                    continue
                if not self.series_manager.validate_url(group_url):
                    self._show_error("Invalid URL format.")
                    continue
                break
        elif not has_groups:
            # Get series URL for non-grouped series
            while True:
                group_url = self._get_input("Enter series URL")
                if group_url == 'ABORT':
                    return None
                elif group_url == 'QUIT':
                    sys.exit(0)
                
                if not group_url:
                    self._show_error("URL cannot be empty.")
                    continue
                if not self.series_manager.validate_url(group_url):
                    self._show_error("Invalid URL format.")
                    continue
                break
        
        # Get episode identifier configuration (group-specific or global)
        self._show_section("Episode Identifier Configuration")
        if has_groups:
            self._show_info(f"Configuring episode identifiers for {group_name}.")
            self._show_info("You can configure different patterns for each content group later.")
            identifier_config = self._get_episode_identifier_config()
        else:
            self._show_info("Configuring episode identifiers for the entire series.")
            identifier_config = self._get_episode_identifier_config()
        
        if identifier_config is None:  # User aborted
            return None
        
        # Create config
        config = self.series_manager.create_series_config(
            series_code, series_name, has_groups, group_number, group_url, group_type, group_name
        )
        
        # Add episode identifier config
        if has_groups:
            # For grouped series, add to the specific content group in array
            for group in config['content_groups']:
                if group['number'] == group_number and group['type'] == group_type:
                    group['episode_identifiers'] = identifier_config
                    break
        else:
            # For non-grouped series, add globally
            config['episode_identifiers'] = identifier_config
        
        self.current_season = f"{group_type}_{group_number}"  # Create a unique identifier for compatibility
        self.current_group_number = group_number  # Store actual number for array lookup
        # Save config
        self.series_manager.save_series_config(series_code, config)
        self._show_success("Series configuration created and saved.")
        return config
    def _handle_file_extensions(self) -> bool:
        """Handle file extensions configuration with media scanning"""
        self._show_section("Step 2: File Extensions")
        
        # Get current URL for scanning
        url = None
        
        if self.current_config.get('has_grouping', self.current_config.get('has_groups', self.current_config.get('has_seasons', False))) and self.current_season is not None:
            content_groups = self.current_config.get('content_groups', self.current_config.get('seasons', {}))
            
            # Handle both new array-based and old key-based structures
            if isinstance(content_groups, list):
                # New array-based structure - parse current_season to get type and number
                if '_' in self.current_season:
                    group_type, group_number_str = self.current_season.split('_', 1)
                    try:
                        group_number = int(group_number_str)
                        
                        for group in content_groups:
                            if group.get('type') == group_type and group.get('number') == group_number:
                                url = group.get('base_url', group.get('url', ''))
                                break
                    except ValueError:
                        pass
            elif isinstance(content_groups, dict):
                # Old key-based structure - access by season key
                if str(self.current_season) in content_groups:
                    url = content_groups[str(self.current_season)].get('base_url', content_groups[str(self.current_season)].get('url', ''))
        else:
            url = self.current_config.get('base_url', self.current_config.get('url', ''))
        
        # Don't show current extensions - we'll only show what's found
        
        # Scan URL for media files if URL is available
        if url:
            print(f"[INFO] Scanning URL for media files...")
            try:
                media_list, total_count = self.extension_helper.scan_url_for_media(url)
                
                if media_list:
                    print(f"\nFound {total_count} media files:")
                    for i, (ext, mime_type, count) in enumerate(media_list, 1):
                        media_type, _ = self.extension_helper.get_media_type_info(ext)
                        print(f"  {i}) .{ext} ({count} files) - {media_type}")
                    
                    # Default to first option (most found)
                    default_choice = "1"
                    
                    print(f"\nSelection (default: {default_choice} - most found):")
                    print(f"  - Press Enter to select #{default_choice} (.{media_list[0][0]})")
                    print(f"  - Enter comma-separated numbers to select multiple (e.g., 1,3,5)")
                    print(f"  - Enter 'c:a' to select all")
                    
                    extensions_input = self._get_input("Select extensions", default_choice, allow_empty=True)
                    
                    # Handle abort/quit
                    if extensions_input in ['ABORT', 'QUIT']:
                        if extensions_input == 'QUIT':
                            sys.exit(0)
                        return False
                    
                    # Process input
                    if not extensions_input:
                        # Use default (first choice)
                        self.session_extensions = [media_list[0][0]]
                        print(f"Selected: .{media_list[0][0]}")
                    elif extensions_input.lower() == "c:a":
                        # Use all found extensions
                        self.session_extensions = [ext for ext, _, _ in media_list]
                        print(f"Selected all: {', '.join('.' + ext for ext in self.session_extensions)}")
                    elif re.match(r'^[\d,\s]+$', extensions_input):
                        # User selected by numbers
                        try:
                            indices = [int(x.strip()) - 1 for x in extensions_input.split(',')]
                            selected_extensions = []
                            for idx in indices:
                                if 0 <= idx < len(media_list):
                                    selected_extensions.append(media_list[idx][0])
                            
                            if selected_extensions:
                                self.session_extensions = selected_extensions
                                print(f"Selected: {', '.join('.' + ext for ext in self.session_extensions)}")
                            else:
                                print("[ERROR] No valid selections made.")
                                return False
                        except ValueError:
                            print("[ERROR] Invalid selection format.")
                            return False
                    else:
                        print("[ERROR] Invalid input. Use numbers, 'c:a', or press Enter.")
                        return False
                else:
                    print("\n[ERROR] No media files found with known extensions.")
                    print("Cannot proceed without discoverable media files.")
                    print("Please ensure the URL contains media files with standard extensions.")
                    print("\nOperation aborted. Please start over with a valid URL.")
                    return False
                            
            except Exception as e:
                print(f"[ERROR] Failed to scan URL: {e}")
                print("Cannot proceed without URL scanning capability.")
                print("Operation aborted. Please start over with a valid URL.")
                return False
        else:
            print("[ERROR] No URL available for scanning.")
            print("Cannot proceed without URL scanning capability.")
            print("Operation aborted. Please start over.")
            return False
        
        # Ask if user wants to persist changes (with Y as default)
        save_choice = self._get_yes_no("Save extension changes to configuration?", True)  # Default to True
        if save_choice == 'ABORT':
            return False
        elif save_choice == 'QUIT':
            sys.exit(0)
        elif save_choice:
            try:
                self.series_manager.update_file_extensions(
                    self.current_config, self.current_season, 
                    'r:' + ','.join(self.session_extensions), session_only=False
                )
                self.series_manager.save_series_config(self.current_series_code, self.current_config)
                self._show_success("Extensions saved to configuration.")
            except Exception as e:
                print(f"[ERROR] Failed to save extensions: {e}")
                return False
        
        return True  # Success
    
    def _handle_episode_listing(self) -> List[str]:
        """Handle episode discovery and listing"""
        self._show_section("Step 3: Final Overview of Selection and Discovery")
        try:
            self._show_info("Discovering episodes...")
            episode_urls, was_updated = self.series_manager.update_episode_urls(
                self.current_config, self.current_season, force_refresh=True
            )
            if not episode_urls:
                return []
            # Display episode list
            print(f"\nEpisodes found:")
            # Show first 5 episodes
            display_count = min(5, len(episode_urls))
            for i in range(display_count):
                filename = os.path.basename(episode_urls[i])
                print(f"  {i+1}. {filename}")
            if len(episode_urls) > 5:
                print(f"  ... and {len(episode_urls) - 5} more episodes")
            series_name = self.current_config.get('name', self.current_series_code)
            if self.current_season is not None:
                # Get the display name from the content group
                group_name = "Unknown"
                content_groups = self.current_config.get('content_groups', [])
                if isinstance(content_groups, list) and '_' in self.current_season:
                    # Parse current_season like 'season_1', 'ova_1'
                    group_type, group_number_str = self.current_season.split('_', 1)
                    try:
                        group_number = int(group_number_str)
                        for group in content_groups:
                            if group.get('type') == group_type and group.get('number') == group_number:
                                group_name = group.get('name', f"{group_type.title()} {group_number}")
                                break
                    except ValueError:
                        group_name = self.current_season
                print(f"\nTotal {len(episode_urls)} episodes found for {series_name} {group_name}")
            else:
                print(f"\nTotal {len(episode_urls)} episodes found for {series_name}")
            # Save updated config if episodes were discovered
            if was_updated:
                self.series_manager.save_series_config(self.current_series_code, self.current_config)
            return episode_urls
        except Exception as e:
            self._show_error(f"Failed to discover episodes: {e}")
            return []
    def _handle_media_settings(self):
        """Handle media settings configuration"""
        self._show_section("Step 4: Media Settings (Optional)")
        
        configure_media = self._get_yes_no("Do you want to configure media settings?", False)
        if configure_media == 'ABORT':
            return
        elif configure_media == 'QUIT':
            sys.exit(0)
        elif not configure_media:
            return
        
        # Get current settings
        current_settings = self.series_manager.get_media_settings(self.current_config, self.current_season)
        self.session_media_settings = current_settings.copy()
        
        print(f"\nCurrent settings:")
        print(f"  Audio: {current_settings.get('default_audio', 'English')}")
        print(f"  Subtitles: {current_settings.get('default_subtitles', 'English')}")
        
        # Audio settings
        audio_lang = self._get_input("Default audio language", current_settings.get('default_audio', 'English'))
        if audio_lang == 'ABORT':
            return
        elif audio_lang == 'QUIT':
            sys.exit(0)
        
        # Audio forbidden words - simplified flow
        audio_forbidden = self._get_input("Forbidden words for audio files [press Enter to skip]", allow_empty=True)
        if audio_forbidden == 'ABORT':
            return
        elif audio_forbidden == 'QUIT':
            sys.exit(0)
        
        # If user just pressed Enter, set to None (no change)
        if not audio_forbidden.strip():
            audio_forbidden = None
        
        # Subtitle settings
        subtitle_lang = self._get_input("Default subtitle language", current_settings.get('default_subtitles', 'English'))
        if subtitle_lang == 'ABORT':
            return
        elif subtitle_lang == 'QUIT':
            sys.exit(0)
        
        # Subtitle forbidden words - simplified flow
        subtitle_forbidden = self._get_input("Forbidden words for subtitle files [press Enter to skip]", allow_empty=True)
        if subtitle_forbidden == 'ABORT':
            return
        elif subtitle_forbidden == 'QUIT':
            sys.exit(0)
        
        # If user just pressed Enter, set to None (no change)
        if not subtitle_forbidden.strip():
            subtitle_forbidden = None
        
        # Update settings
        try:
            self.series_manager.update_media_settings(
                self.current_config, self.current_season,
                audio_lang, subtitle_lang, audio_forbidden, subtitle_forbidden,
                session_only=True
            )
            # Update session settings
            self.session_media_settings = self.series_manager.get_media_settings(
                self.current_config, self.current_season
            )
            
            # Ask if user wants to persist (with Y as default)
            save_settings = self._get_yes_no("Save media settings to configuration?", True)  # Default to True
            if save_settings == 'ABORT':
                return
            elif save_settings == 'QUIT':
                sys.exit(0)
            elif save_settings:
                self.series_manager.update_media_settings(
                    self.current_config, self.current_season,
                    audio_lang, subtitle_lang, audio_forbidden, subtitle_forbidden,
                    session_only=False
                )
                self.series_manager.save_series_config(self.current_series_code, self.current_config)
                self._show_success("Media settings saved to configuration.")
        except Exception as e:
            self._show_error(f"Error updating media settings: {e}")
    
    def _create_playlist_step(self, episode_urls: List[str]) -> None:
        """Create playlist automatically with episode 1 as start"""
        try:
            self._show_section("Step 5: Creating Playlist")
            
            # Get series info
            series_name = self.current_config.get('name', self.current_series_code)
            
            # Determine content type and group info
            if self.current_group_number is not None:
                content_groups = self.current_config.get('content_groups', [])
                group_type = "season"
                group_key = str(self.current_group_number)
                
                if isinstance(content_groups, list):
                    for group in content_groups:
                        if group.get('number') == self.current_group_number:
                            group_type = group.get('type', 'season')
                            break
            else:
                group_type = "series"
                group_key = None
            
            # Create playlist starting from episode 1
            playlist_paths = self.playlist_generator.generate_playlist(
                series_code=self.current_series_code,
                group_key=group_key,
                content_type=group_type,
                episode_urls=episode_urls,
                start_episode=1,  # Always start from episode 1 for playlist creation
                series_name=series_name
            )
            
            self._show_success(f"Playlist created: {playlist_paths.get('primary', 'Unknown path')}")
            
        except Exception as e:
            self._show_error(f"Failed to create playlist: {e}")
    
    def _ask_next_action_after_playlist(self) -> str:
        """Ask user what they want to do after playlist is created"""
        self._show_section("Step 6: What would you like to do?")
        
        print("Options:")
        print("  1. Watch now")
        print("  2. Add another series")
        print("  3. Quit")
        
        while True:
            choice = self._get_input("Select option [1] (watch now)", "1").strip()
            
            if choice == 'ABORT':
                return 'ABORT'
            elif choice == 'QUIT':
                return 'QUIT'
            elif choice in ['1', '']:
                return 'WATCH_NOW'
            elif choice == '2':
                return 'ADD_ANOTHER'
            elif choice == '3':
                return 'QUIT'
            else:
                self._show_error("Invalid option. Choose 1-3.")
                continue
    
    def _handle_start_episode_selection_for_playback(self) -> int:
        """Handle start episode selection for playback only"""
        self._show_section("Step 7: Episode Selection for Playback")
        
        last_episode = self.storage.get_last_played_episode(self.current_series_code, self.current_season)
        episode_urls = self.series_manager.get_episode_urls(self.current_config, self.current_group_number)
        total_episodes = len(episode_urls)
        
        print(f"Total episodes: {total_episodes}")
        print("Note: This only affects playback start, not the playlist file.")
        
        if last_episode > 1:
            resume_choice = self._get_yes_no(f"Resume from last watched episode {last_episode}?", True)
            if resume_choice == 'ABORT':
                return 'ABORT'
            elif resume_choice == 'QUIT':
                return 'QUIT'  
            elif resume_choice:
                return last_episode
        
        # Get custom start episode
        start_episode = self._get_number("Enter episode number to start playback from",
                                       min_val=1, max_val=total_episodes, default=1)
        
        if start_episode in ['ABORT', 'QUIT']:
            return start_episode
            
        return start_episode
        """Handle start episode selection"""
        self._show_section("Step 5: Episode Selection")
        
        last_episode = self.storage.get_last_played_episode(self.current_series_code, self.current_season)
        episode_urls = self.series_manager.get_episode_urls(self.current_config, self.current_group_number)
        total_episodes = len(episode_urls)
        
        print(f"Total episodes: {total_episodes}")
        
        if last_episode > 1:
            resume_choice = self._get_yes_no(f"Resume from last watched episode {last_episode}?", True)
            if resume_choice == 'ABORT':
                return 'ABORT'
            elif resume_choice == 'QUIT':
                return 'QUIT'  
            elif resume_choice:
                return last_episode
        
        # Get custom start episode
        start_episode = self._get_number("Enter episode number to start from",
                                       min_val=1, max_val=total_episodes, default=1)
        
        if start_episode in ['ABORT', 'QUIT']:
            return start_episode
            
        return start_episode
    def _start_playback(self, episode_urls: List[str], start_episode: int) -> bool:
        """Start media playback using existing playlist"""
        self._show_section("Step 8: Starting Playback")
        try:
            # Find existing playlist instead of generating new one
            self._show_info("Locating existing playlist...")
            
            # Get content type and group key from current group configuration
            content_groups = self.current_config.get('content_groups', [])
            content_type = "season"
            group_key = None
            
            # Handle both new array-based and old key-based structures
            if isinstance(content_groups, list) and self.current_group_number is not None:
                # New array-based structure - find group by number
                for group in content_groups:
                    if group.get('number') == self.current_group_number:
                        content_type = group.get('type', 'season')
                        group_key = str(self.current_group_number)
                        break
            elif isinstance(content_groups, dict) and self.current_season:
                # Old key-based structure
                group_data = content_groups.get(self.current_season, {})
                content_type = group_data.get('type', 'season')
                group_key = self.current_season
            
            # If no grouping, use series as content type
            if not group_key:
                content_type = "series"
                group_key = None
            
            # Generate playlist paths to locate existing playlist
            playlist_paths = self.playlist_generator._generate_playlist_paths(
                self.current_config.get('name', ''),
                self.current_series_code,
                content_type,
                group_key or "main"
            )
            
            # Use the structured playlist if it exists, otherwise flat
            playlist_path = None
            if os.path.exists(playlist_paths['structured']):
                playlist_path = playlist_paths['structured']
            elif os.path.exists(playlist_paths['flat']):
                playlist_path = playlist_paths['flat']
            else:
                raise Exception("Playlist file not found. Please create playlist first.")
            
            self._show_success(f"Using playlist: {os.path.basename(playlist_path)}")
            self._show_info(f"Full path: {playlist_path}")
            
            # Start media player playback
            player_name = getattr(self.player, '__class__', type(self.player)).__name__.replace('Player', '')
            self._show_info(f"Starting {player_name} playback from episode {start_episode}...")
            if self.player.start_playback(playlist_path, start_episode, self.current_series_code):
                self._show_success(f"{player_name} started successfully!")
                self._show_info(f"{player_name} will play with its own GUI controls.")
                self._show_info("Use the console commands below for additional control.")
                return True
            else:
                self._show_error(f"Failed to start {player_name} playback.")
                return False
        except Exception as e:
            self._show_error(f"Error starting playback: {e}")
            return False
    def _playback_control_loop(self):
        """Main playback control loop"""
        self._show_section("Step 8-10: Playback Control")
        print("\nPlayback Controls:")
        print("  skip     - Skip to next episode")
        print("  jump N   - Jump to episode N")
        print("  play     - Resume playback")
        print("  pause    - Pause playback")
        print("  stop     - Stop playback")
        print("  status   - Show current status")
        print("  quit     - Stop and exit")
        print("  back     - Stop and go back to series selection")
        
        while self.player.is_running():
            try:
                command = input("\n> ").strip().lower()
                if not command:
                    continue
                    
                if command == 'skip':
                    if self.player.skip_to_next():
                        self._show_success("Skipped to next episode")
                    else:
                        self._show_error("Failed to skip episode")
                        
                elif command.startswith('jump '):
                    try:
                        episode_num = int(command.split()[1])
                        if self.player.jump_to_episode(episode_num):
                            self._show_success(f"Jumped to episode {episode_num}")
                        else:
                            self._show_error("Failed to jump to episode")
                    except (IndexError, ValueError):
                        self._show_error("Usage: jump N (where N is episode number)")
                        
                elif command == 'play':
                    if self.player.resume():
                        self._show_success("Playback resumed")
                    else:
                        self._show_error("Failed to resume playback")
                        
                elif command == 'pause':
                    if self.player.pause():
                        self._show_success("Playback paused")
                    else:
                        self._show_error("Failed to pause playback")
                        
                elif command == 'stop':
                    if self.player.stop():
                        self._show_success("Playback stopped")
                        break
                    else:
                        self._show_error("Failed to stop playback")
                        
                elif command == 'status':
                    self._show_player_status()
                    
                elif command in ['quit', 'exit', 'q']:
                    self.player.stop()
                    break
                    
                elif command in ['back', 'abort', 'return']:
                    self.player.stop()
                    self._show_info("Returning to series selection...")
                    break
                    
                else:
                    print("Unknown command. Available: skip, jump N, play, pause, stop, status, quit, back")
                    
            except KeyboardInterrupt:
                print("\nUse 'stop', 'quit', or 'back' to exit playback.")
                
        self._show_info("Playback session ended.")
    def _show_player_status(self):
        """Display current player status"""
        info = self.player.get_info()
        print(f"\nPlayer Status:")
        print(f"  State: {info['state']}")
        print(f"  Current Episode: {info['current_episode'] or 'Unknown'}")
        print(f"  Running: {'Yes' if info['is_running'] else 'No'}")
    def _on_episode_change(self, episode_number: int):
        """Callback for when episode changes"""
        # Update last played episode in storage
        self.storage.update_last_played_episode(
            self.current_series_code, self.current_season, episode_number
        )
    def _on_progress_update(self, series_code: str, episode_number: int, position: float, duration: float):
        """Callback for progress updates"""
        try:
            # Use the new progress tracking system
            self.storage.save_progress(
                series_code,
                episode_number,
                position,
                duration,
                self.current_season
            )
            # Also update last played episode in series config
            self.storage.update_last_played_episode(
                series_code, self.current_season, episode_number
            )
        except Exception as e:
            print(f"Error updating progress: {e}")
    def _on_episode_completed(self, series_code: str, episode_number: int):
        """Callback for when episode is completed"""
        try:
            # Use the new progress tracking system to mark completion
            self.storage.mark_episode_completed(
                series_code,
                episode_number,
                self.current_season
            )
            print(f"Episode {episode_number} marked as completed!")
        except Exception as e:
            print(f"Error marking episode completed: {e}")
    def _ask_continue(self) -> str:
        """Ask user if they want to continue with another series"""
        choice = self._get_yes_no("\nDo you want to play another series?", False)
        if choice in ['ABORT', 'QUIT']:
            return choice
        return choice
    def _cleanup(self):
        """Cleanup resources"""
        try:
            self.player.cleanup()
            self._show_info("Cleanup completed.")
        except Exception:
            pass
    # Additional helper methods for config modification
    def _modify_series_info(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Modify series information"""
        new_name = self._get_input("Series name", config.get('name', ''))
        if new_name:
            config['name'] = new_name
        return config
    def _modify_media_settings_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Modify media settings in config"""
        # This would implement media settings modification
        # Similar to _handle_media_settings but for stored config
        return config
    def _modify_extensions_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Modify file extensions in config"""
        # This would implement extensions modification
        return config
    def _modify_group_url(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Modify content group URL"""
        if config.get('has_groups', config.get('has_seasons', False)) and self.current_season:
            # Get from content groups (or migrate from old seasons structure)
            content_groups = config.get('content_groups', config.get('seasons', {}))
            if str(self.current_season) in content_groups:
                current_url = content_groups[str(self.current_season)]['url']
            else:
                current_url = config.get('base_url', config.get('url', ''))
        else:
            current_url = config.get('base_url', config.get('url', ''))  # Backward compatibility
        new_url = self._get_input("Content group URL", current_url)
        if new_url and self.series_manager.validate_url(new_url):
            if config.get('has_grouping', config.get('has_groups', config.get('has_seasons', False))) and self.current_season:
                # Update in content groups (or migrate from old seasons structure)
                if 'content_groups' in config:
                    config['content_groups'][str(self.current_season)]['base_url'] = new_url
                elif 'seasons' in config:  # Backward compatibility
                    config['seasons'][str(self.current_season)]['base_url'] = new_url
            else:
                config['base_url'] = new_url
        elif new_url:
            self._show_error("Invalid URL format.")
        return config
    
    # Episode Identifier System Methods
    def _get_default_identifier_config(self) -> Dict[str, Any]:
        """Get default episode identifier configuration (disabled)"""
        return {
            'enabled': False,
            'patterns': [],
            'user_patterns': [],
            'detection_mode': 'scraping_order'
        }
    
    def _get_episode_identifier_config(self) -> Dict[str, Any]:
        """Get episode identifier configuration from user"""
        identifier_config = {
            'enabled': False,
            'patterns': [],
            'user_patterns': [],
            'detection_mode': 'scraping_order'
        }
        
        # Ask if user wants episode identifiers
        use_identifiers = self._get_yes_no("Do you want to use episode identifiers for ordering?", False)
        
        if use_identifiers == 'ABORT':
            return None
        elif use_identifiers == 'QUIT':
            sys.exit(0)
        elif not use_identifiers:
            return identifier_config
            
        identifier_config['enabled'] = True
        identifier_config['detection_mode'] = 'pattern_matching'
        
        # Show common patterns (user-friendly format)
        self._show_info("\nCommon Episode Identifier Patterns:")
        common_patterns = self._get_common_episode_patterns()
        
        for i, (pattern, description, example) in enumerate(common_patterns, 1):
            print(f"  {i}. {description}")
            print(f"     Example: {example}")
        
        # Simplified selection system
        print(f"\nPattern Selection (default: use all {len(common_patterns)} patterns):")
        print("  [Enter]             - Use all default patterns")
        print("  [patterns]          - Enter patterns to append (e.g., S01E01,EP-01)")
        print("  c:x                 - Choose pattern x (e.g., c:1)")
        print("  c:x,y,z             - Choose multiple patterns (e.g., c:1,3,5)")
        print("  r:pattern1,pattern2 - Replace with custom patterns")
        
        while True:
            selection = self._get_input("Selection", "", allow_empty=True).strip()
            
            if selection == 'ABORT':
                return None
            elif selection == 'QUIT':
                sys.exit(0)
            
            if not selection:
                # Use all default patterns only
                identifier_config['patterns'] = [p[0] for p in common_patterns]
                self._show_success(f"Using all {len(common_patterns)} default patterns.")
                break
                
            elif selection.startswith('c:'):
                # Choose specific patterns
                try:
                    indices_str = selection[2:]  # Remove 'c:' prefix
                    if ',' in indices_str:
                        # Multiple patterns: c:1,3,5
                        indices = [int(x.strip()) for x in indices_str.split(',')]
                    else:
                        # Single pattern: c:1
                        indices = [int(indices_str)]
                    
                    # Validate indices
                    selected_patterns = []
                    for idx in indices:
                        if 1 <= idx <= len(common_patterns):
                            selected_patterns.append(common_patterns[idx-1][0])
                        else:
                            self._show_error(f"Invalid pattern number: {idx}")
                            raise ValueError()
                    
                    identifier_config['patterns'] = selected_patterns
                    self._show_success(f"Selected {len(selected_patterns)} pattern(s).")
                    break
                    
                except (ValueError, IndexError):
                    self._show_error("Invalid selection format. Use c:1 or c:1,2,3")
                    continue
                    
            elif selection.startswith('r:'):
                # Replace with custom patterns
                try:
                    patterns_str = selection[2:]  # Remove 'r:' prefix
                    if not patterns_str:
                        self._show_error("No custom patterns provided after 'r:'")
                        continue
                    
                    # Split by comma and detect patterns
                    custom_examples = [p.strip() for p in patterns_str.split(',') if p.strip()]
                    detected_patterns = []
                    
                    for example in custom_examples:
                        pattern = self._detect_pattern_from_example(example)
                        if pattern and pattern not in detected_patterns:
                            detected_patterns.append(pattern)
                            print(f"  Detected pattern: {pattern} from '{example}'")
                    
                    if detected_patterns:
                        identifier_config['patterns'] = []
                        identifier_config['user_patterns'] = detected_patterns
                        self._show_success(f"Using {len(detected_patterns)} custom pattern(s).")
                        break
                    else:
                        self._show_error("No valid patterns detected from your examples.")
                        continue
                        
                except Exception as e:
                    self._show_error(f"Error processing custom patterns: {e}")
                    continue
                    
            else:
                # Direct pattern input - append to defaults
                # Parse and add custom patterns
                custom_examples = [p.strip() for p in selection.split(',') if p.strip()]
                detected_patterns = []
                
                for example in custom_examples:
                    pattern = self._detect_pattern_from_example(example)
                    if pattern and pattern not in detected_patterns:
                        detected_patterns.append(pattern)
                        print(f"  Detected pattern: {pattern} from '{example}'")
                
                if detected_patterns:
                    identifier_config['patterns'] = [p[0] for p in common_patterns]
                    identifier_config['user_patterns'] = detected_patterns
                    self._show_success(f"Using all {len(common_patterns)} default patterns + {len(detected_patterns)} custom pattern(s).")
                    break
                else:
                    self._show_error("No valid patterns detected from your examples. Use c:x, r:pattern, or valid pattern examples.")
                    continue
        
        return identifier_config
    
    def _configure_season_episode_identifiers(self, config: Dict[str, Any], season_number: int):
        """Configure episode identifiers for a specific season"""
        self._show_section(f"Episode Identifier Configuration - Season {season_number}")
        
        # Check if this season already has identifier config
        season_key = str(season_number)
        current_config = config['seasons'][season_key].get('episode_identifiers', {})
        
        if current_config.get('enabled', False):
            if self._get_yes_no(f"Season {season_number} already has episode identifier configuration. Reconfigure?", False):
                identifier_config = self._get_episode_identifier_config()
                config['seasons'][season_key]['episode_identifiers'] = identifier_config
                return True
            return False
        else:
            identifier_config = self._get_episode_identifier_config()
            config['seasons'][season_key]['episode_identifiers'] = identifier_config
            return identifier_config.get('enabled', False)
    
    def _get_common_episode_patterns(self) -> List[Tuple[str, str, str]]:
        """Get list of common episode identifier patterns"""
        return [
            (r'S\d{2}E\d{2,3}', 'Season/Episode format', 'S01E01, S02E123'),
            (r'S\d+E\d+', 'Flexible Season/Episode', 'S1E1, S10E999'),
            (r'E\d{2,3}', 'Episode only format', 'E01, E123'),
            (r'EP\d{2,3}', 'EP prefix format', 'EP01, EP123'),
            (r'Episode\s*\d+', 'Episode word format', 'Episode 1, Episode 123'),
            (r'\d{2,3}', 'Number only format', '01, 123'),
            (r'Part\s*\d+', 'Part format', 'Part 1, Part 123'),
            (r'\[\d+\]', 'Bracket number format', '[01], [123]'),
            (r'\d+x\d+', 'Season x Episode format', '1x01, 12x123'),
        ]
    
    def _detect_pattern_from_example(self, example: str) -> str:
        """Detect regex pattern from user example"""
        import re
        
        # Replace digits with \d+ patterns
        # Replace common patterns
        pattern = example
        
        # Season/Episode patterns
        pattern = re.sub(r'S\d+E\d+', r'S\\d+E\\d+', pattern, flags=re.IGNORECASE)
        pattern = re.sub(r'Season\s*\d+.*Episode\s*\d+', r'Season\\s*\\d+.*Episode\\s*\\d+', pattern, flags=re.IGNORECASE)
        
        # Episode patterns
        pattern = re.sub(r'EP\s*\d+', r'EP\\s*\\d+', pattern, flags=re.IGNORECASE)
        pattern = re.sub(r'Episode\s*\d+', r'Episode\\s*\\d+', pattern, flags=re.IGNORECASE)
        pattern = re.sub(r'Part\s*\d+', r'Part\\s*\\d+', pattern, flags=re.IGNORECASE)
        
        # Bracket patterns
        pattern = re.sub(r'\[\d+\]', r'\\[\\d+\\]', pattern)
        pattern = re.sub(r'\(\d+\)', r'\\(\\d+\\)', pattern)
        
        # Number patterns (be careful not to replace already escaped ones)
        if '\\d' not in pattern:
            pattern = re.sub(r'\d+', r'\\d+', pattern)
        
        # Escape special regex characters
        special_chars = ['.', '^', '$', '*', '+', '?', '{', '}', '|', '(', ')']
        for char in special_chars:
            if char in pattern and f'\\{char}' not in pattern:
                pattern = pattern.replace(char, f'\\{char}')
        
        return pattern
    
    def _get_input_with_empty(self, prompt: str, default: str = None, allow_empty: bool = False) -> str:
        """Get input from user with optional default and empty allowance"""
        if default:
            full_prompt = f"{prompt} [default: {default}]: "
        else:
            full_prompt = f"{prompt}: "
        
        while True:
            response = input(full_prompt).strip()
            
            if not response and default:
                return default
            elif not response and allow_empty:
                return ""
            elif not response:
                self._show_error("Input cannot be empty.")
                continue
            else:
                return response
