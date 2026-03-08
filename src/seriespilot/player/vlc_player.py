"""
VLC Player Module - VLC implementation using python-vlc bindings
"""
import os
import time
import threading
from typing import Optional, Callable, List, Dict, Any
from .media_player import MediaPlayer, PlayerState
# Try to import vlc, fallback if not available
try:
    import vlc
    VLC_AVAILABLE = True
    VLC_ERROR = None
except ImportError as e:
    VLC_AVAILABLE = False
    VLC_ERROR = f"Import error: {e}"
    print("Warning: python-vlc library not available.")
    print("Run 'pip install python-vlc' to enable full VLC control features.")
except OSError as e:
    VLC_AVAILABLE = False
    VLC_ERROR = f"VLC library error: {e}"
    print("Warning: VLC library compatibility issue detected.")
    print("This is usually caused by architecture mismatch (32-bit vs 64-bit).")
    print("Falling back to basic VLC control mode.")
except Exception as e:
    VLC_AVAILABLE = False
    VLC_ERROR = f"Unexpected error: {e}"
    print(f"Warning: Unexpected VLC error: {e}")
    print("Falling back to basic VLC control mode.")
class VLCPlayer(MediaPlayer):
    """VLC implementation of MediaPlayer interface using python-vlc bindings"""
    def __init__(self, vlc_path: Optional[str] = None):
        """
        Initialize VLC Player with python-vlc bindings or fallback mode
        Args:
            vlc_path: Custom path to VLC executable (optional)
        """
        # VLC instance and media player
        self.instance = None
        self.player = None
        self.media_list = None
        self.list_player = None
        self.vlc_process = None  # For fallback mode
        # Playback state
        self.current_playlist = None
        self.current_episode = None
        self.total_episodes = 0
        self.episode_change_callback = None
        self.monitoring_thread = None
        self.should_monitor = False
        self.state = PlayerState.STOPPED
        # Progress tracking
        self.playlist_items = []
        self.current_playlist_index = 0
        # Mode tracking
        self.vlc_bindings_mode = VLC_AVAILABLE
        self.vlc_path = vlc_path or self._find_vlc_path()
        if VLC_AVAILABLE:
            # Initialize VLC with python bindings
            try:
                self._init_vlc(vlc_path)
                print("VLC initialized with python-vlc bindings")
            except Exception as e:
                print(f"Failed to initialize VLC bindings: {e}")
                print("Falling back to basic VLC mode")
                self.vlc_bindings_mode = False
        else:
            print(f"VLC bindings not available: {VLC_ERROR}")
            print("Using basic VLC subprocess mode")
            self.vlc_bindings_mode = False
        if not self.vlc_bindings_mode and not self._check_vlc_executable():
            raise Exception("VLC not found. Please install VLC Media Player.")
    def _find_vlc_path(self) -> Optional[str]:
        """
        Find VLC executable path on the system
        Returns:
            Path to VLC executable or None if not found
        """
        # Common VLC installation paths on Windows
        common_paths = [
            r"C:\Program Files\VideoLAN\VLC\vlc.exe",
            r"C:\Program Files (x86)\VideoLAN\VLC\vlc.exe",
            r"C:\Program Files\VLC\vlc.exe",
            r"C:\Program Files (x86)\VLC\vlc.exe"
        ]
        # Check common paths
        for path in common_paths:
            if os.path.exists(path):
                return path
        # Try to find in PATH
        try:
            import subprocess
            result = subprocess.run(['where', 'vlc'], capture_output=True, text=True, shell=True)
            if result.returncode == 0:
                return result.stdout.strip().split('\n')[0]
        except Exception:
            pass
        return None
    def _check_vlc_executable(self) -> bool:
        """
        Check if VLC executable is available
        Returns:
            True if VLC executable is found
        """
        return self.vlc_path is not None and os.path.exists(self.vlc_path)
    def _init_vlc(self, vlc_path: Optional[str] = None):
        """
        Initialize VLC instance and player
        Args:
            vlc_path: Custom path to VLC executable
        """
        try:
            # Create VLC instance with options
            vlc_args = [
                '--intf', 'dummy',  # No interface
                '--no-xlib',        # Disable X11 (for headless)
            ]
            # Add custom VLC path if provided
            if vlc_path and os.path.exists(vlc_path):
                vlc_args.extend(['--plugin-path', os.path.dirname(vlc_path)])
            self.instance = vlc.Instance(vlc_args)
            # Create media list player for playlist support
            self.list_player = self.instance.media_list_player_new()
            self.player = self.list_player.get_media_player()
            # Set up event handling
            self._setup_events()
            print("VLC initialized successfully with python-vlc bindings")
        except Exception as e:
            raise Exception(f"Failed to initialize VLC: {e}")
    def _setup_events(self):
        """Set up VLC event callbacks"""
        if not self.player:
            return
        # Get event manager
        events = self.player.event_manager()
        # Bind events
        events.event_attach(vlc.EventType.MediaPlayerPlaying, self._on_playing)
        events.event_attach(vlc.EventType.MediaPlayerPaused, self._on_paused)
        events.event_attach(vlc.EventType.MediaPlayerStopped, self._on_stopped)
        events.event_attach(vlc.EventType.MediaPlayerEndReached, self._on_end_reached)
        # List player events
        if self.list_player:
            list_events = self.list_player.event_manager()
            list_events.event_attach(vlc.EventType.MediaListPlayerNextItemSet, self._on_next_item)
    def _on_playing(self, event):
        """Callback when playback starts"""
        self.state = PlayerState.PLAYING
    def _on_paused(self, event):
        """Callback when playback is paused"""
        self.state = PlayerState.PAUSED
    def _on_stopped(self, event):
        """Callback when playback stops"""
        self.state = PlayerState.STOPPED
    def _on_end_reached(self, event):
        """Callback when media ends"""
        # This will trigger next episode in playlist
        pass
    def _on_next_item(self, event):
        """Callback when next item in playlist starts"""
        if self.current_episode and self.current_episode < self.total_episodes:
            self.current_episode += 1
            self.current_playlist_index += 1
            print(f"Now playing episode {self.current_episode}")
            if self.episode_change_callback:
                self.episode_change_callback(self.current_episode)
    def _load_playlist_items(self, playlist_path: str) -> List[str]:
        """
        Load playlist items from M3U file
        Args:
            playlist_path: Path to playlist file
        Returns:
            List of episode URLs
        """
        items = []
        try:
            with open(playlist_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            for line in lines:
                line = line.strip()
                if line and not line.startswith('#'):
                    items.append(line)
        except Exception as e:
            print(f"Error loading playlist: {e}")
        return items
    def start_playback(self, playlist_path: str, start_episode: int = 1, series_code: str = None) -> bool:
        """
        Start playback from playlist using python-vlc or fallback mode
        Args:
            playlist_path: Path to M3U playlist file
            start_episode: Episode number to start from
            series_code: Series code for progress tracking
        Returns:
            True if playback started successfully
        """
        if not os.path.exists(playlist_path):
            print(f"Playlist file not found: {playlist_path}")
            return False
        try:
            # Stop any existing playback
            self.stop()
            # Store series code for progress tracking
            self.current_series_code = series_code
            # Load playlist items
            self.playlist_items = self._load_playlist_items(playlist_path)
            self.total_episodes = len(self.playlist_items)
            self.current_episode = start_episode
            self.current_playlist = playlist_path
            self.current_playlist_index = start_episode - 1
            if not self.playlist_items:
                print("No episodes found in playlist")
                return False
            print(f"Loading {self.total_episodes} episodes...")
            if self.vlc_bindings_mode:
                return self._start_playback_bindings(playlist_path, start_episode)
            else:
                return self._start_playback_subprocess(playlist_path, start_episode)
        except Exception as e:
            print(f"Error starting VLC playback: {e}")
            self.state = PlayerState.ERROR
            return False
    def _start_playback_bindings(self, playlist_path: str, start_episode: int) -> bool:
        """Start playback using python-vlc bindings"""
        try:
            # Create media list
            self.media_list = self.instance.media_list_new()
            # Add all episodes to media list
            for episode_url in self.playlist_items:
                media = self.instance.media_new(episode_url)
                self.media_list.add_media(media)
            # Set media list to list player
            self.list_player.set_media_list(self.media_list)
            # Jump to starting episode if not the first
            if start_episode > 1:
                self.list_player.play_item_at_index(start_episode - 1)
            else:
                self.list_player.play()
            # Wait a moment for playback to start
            time.sleep(1)
            # Start monitoring
            self.should_monitor = True
            self.monitoring_thread = threading.Thread(target=self._monitor_playback, daemon=True)
            self.monitoring_thread.start()
            print(f"VLC playback started from episode {start_episode} (bindings mode)")
            return True
        except Exception as e:
            print(f"Error in bindings mode: {e}")
            return False
    def _start_playback_subprocess(self, playlist_path: str, start_episode: int) -> bool:
        """Start playback using VLC subprocess"""
        try:
            import subprocess
            # Build VLC command
            cmd = [
                self.vlc_path,
                playlist_path,
                '--intf', 'qt',  # Use Qt interface (GUI)
                '--no-repeat',
                '--no-random',
                '--playlist-autostart',
                '--fullscreen'
            ]
            # Start VLC process
            print(f"Launching VLC subprocess: {self.vlc_path}")
            self.vlc_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            # Wait for VLC to start
            time.sleep(2)
            if self.vlc_process.poll() is None:
                self.state = PlayerState.PLAYING
                # Start basic monitoring
                self.should_monitor = True
                self.monitoring_thread = threading.Thread(target=self._monitor_playback, daemon=True)
                self.monitoring_thread.start()
                print(f"VLC playback started from episode {start_episode} (subprocess mode)")
                print("Note: Limited control available in subprocess mode")
                return True
            else:
                print("VLC failed to start")
                return False
        except Exception as e:
            print(f"Error in subprocess mode: {e}")
            return False
            # Set media list to list player
            self.list_player.set_media_list(self.media_list)
            # Jump to starting episode if not the first
            if start_episode > 1:
                self.list_player.play_item_at_index(start_episode - 1)
            else:
                self.list_player.play()
            # Wait a moment for playback to start
            time.sleep(1)
            # Start monitoring
            self.should_monitor = True
            self.monitoring_thread = threading.Thread(target=self._monitor_playback, daemon=True)
            self.monitoring_thread.start()
            print(f"VLC playback started from episode {start_episode}")
            return True
        except Exception as e:
            print(f"Error starting VLC playback: {e}")
            self.state = PlayerState.ERROR
            return False
    def pause(self) -> bool:
        """
        Pause playback using python-vlc or fallback
        Returns:
            True if paused successfully
        """
        try:
            if self.vlc_bindings_mode:
                if self.player and self.player.is_playing():
                    self.player.pause()
                    return True
                return False
            else:
                # In subprocess mode, just update our state
                self.state = PlayerState.PAUSED
                print("Pause command sent (manual VLC control required)")
                return True
        except Exception as e:
            print(f"Error pausing: {e}")
            return False
    def resume(self) -> bool:
        """
        Resume playback using python-vlc or fallback
        Returns:
            True if resumed successfully
        """
        try:
            if self.vlc_bindings_mode:
                if self.player:
                    self.player.play()
                    return True
                return False
            else:
                # In subprocess mode, just update our state
                self.state = PlayerState.PLAYING
                print("Resume command sent (manual VLC control required)")
                return True
        except Exception as e:
            print(f"Error resuming: {e}")
            return False
    def stop(self) -> bool:
        """
        Stop playback using python-vlc or fallback
        Returns:
            True if stopped successfully
        """
        try:
            self.should_monitor = False
            if self.vlc_bindings_mode:
                if self.list_player:
                    self.list_player.stop()
                if self.player:
                    self.player.stop()
            else:
                # In subprocess mode, terminate the process
                if self.vlc_process:
                    try:
                        self.vlc_process.terminate()
                        self.vlc_process.wait(timeout=5)
                    except Exception:
                        self.vlc_process.kill()
                    self.vlc_process = None
            self.state = PlayerState.STOPPED
            self.current_episode = None
            self.current_playlist = None
            return True
        except Exception as e:
            print(f"Error stopping: {e}")
            return False
    def skip_to_next(self) -> bool:
        """
        Skip to next episode using python-vlc
        Returns:
            True if skipped successfully
        """
        try:
            if self.list_player:
                self.list_player.next()
                return True
            return False
        except Exception as e:
            print(f"Error skipping to next: {e}")
            return False
    def skip_to_previous(self) -> bool:
        """
        Skip to previous episode using python-vlc
        Returns:
            True if skipped successfully
        """
        try:
            if self.list_player:
                self.list_player.previous()
                return True
            return False
        except Exception as e:
            print(f"Error skipping to previous: {e}")
            return False
    def jump_to_episode(self, episode_number: int) -> bool:
        """
        Jump to specific episode using python-vlc or fallback
        Args:
            episode_number: Episode number to jump to
        Returns:
            True if jumped successfully
        """
        if episode_number < 1 or episode_number > self.total_episodes:
            print(f"Episode {episode_number} is out of range (1-{self.total_episodes})")
            return False
        try:
            if self.vlc_bindings_mode:
                if self.list_player:
                    # VLC playlist is 0-indexed
                    playlist_index = episode_number - 1
                    self.list_player.play_item_at_index(playlist_index)
                    # Update our tracking
                    self.current_episode = episode_number
                    self.current_playlist_index = playlist_index
                    print(f"Jumped to episode {episode_number}")
                    if self.episode_change_callback:
                        self.episode_change_callback(self.current_episode)
                    return True
                return False
            else:
                # In subprocess mode, restart VLC with new episode
                print(f"Attempting to jump to episode {episode_number} (subprocess mode)")
                old_playlist = self.current_playlist
                self.stop()
                time.sleep(1)
                return self._start_playback_subprocess(old_playlist, episode_number)
        except Exception as e:
            print(f"Error jumping to episode {episode_number}: {e}")
            return False
    def get_current_episode(self) -> Optional[int]:
        """
        Get currently playing episode number
        Returns:
            Current episode number or None if not playing
        """
        return self.current_episode
    def get_state(self) -> PlayerState:
        """
        Get current player state
        Returns:
            Current player state
        """
        return self.state
    def is_running(self) -> bool:
        """
        Check if player is running
        Returns:
            True if player is running
        """
        return self.player is not None and self.state != PlayerState.STOPPED
    def get_position(self) -> float:
        """
        Get current playback position in seconds
        Returns:
            Current position in seconds
        """
        try:
            if self.player:
                # VLC returns position in milliseconds
                pos_ms = self.player.get_time()
                return pos_ms / 1000.0 if pos_ms >= 0 else 0.0
            return 0.0
        except Exception:
            return 0.0
    def get_duration(self) -> float:
        """
        Get total duration of current media in seconds
        Returns:
            Duration in seconds
        """
        try:
            if self.player:
                # VLC returns duration in milliseconds
                dur_ms = self.player.get_length()
                return dur_ms / 1000.0 if dur_ms > 0 else 0.0
            return 0.0
        except Exception:
            return 0.0
    def seek_to_position(self, position: float) -> bool:
        """
        Seek to specific position in current episode
        Args:
            position: Position in seconds
        Returns:
            True if seek successful
        """
        try:
            if self.player:
                # Convert to milliseconds
                pos_ms = int(position * 1000)
                self.player.set_time(pos_ms)
                return True
            return False
        except Exception:
            return False
    def seek_relative(self, seconds: float) -> bool:
        """
        Seek relative to current position
        Args:
            seconds: Seconds to seek (positive for forward, negative for backward)
        Returns:
            True if seek successful
        """
        try:
            if self.player:
                current_pos = self.get_position()
                new_pos = current_pos + seconds
                return self.seek_to_position(max(0, new_pos))
            return False
        except Exception:
            return False
    def set_episode_change_callback(self, callback: Callable[[int], None]):
        """
        Set callback for when episode changes
        Args:
            callback: Function to call when episode changes
        """
        self.episode_change_callback = callback
    def _monitor_playback(self):
        """Monitor VLC playback in background thread"""
        last_position = 0
        last_episode = self.current_episode
        last_save_time = time.time()
        while self.should_monitor and self.player:
            try:
                # Get current playback info
                current_position = self.get_position()
                current_duration = self.get_duration()
                # Check if episode changed
                if self.current_episode != last_episode:
                    print(f"Episode changed from {last_episode} to {self.current_episode}")
                    self._save_progress()
                    last_episode = self.current_episode
                    last_save_time = time.time()
                # Save progress every 30 seconds or significant position change
                current_time = time.time()
                position_changed = abs(current_position - last_position) > 5  # 5 seconds difference
                time_to_save = (current_time - last_save_time) > 30  # 30 seconds passed
                if (position_changed or time_to_save) and current_position > 0:
                    self._save_progress()
                    last_position = current_position
                    last_save_time = current_time
                # Check if episode ended (95% completion)
                if current_duration > 0 and current_position > 0:
                    completion_percentage = (current_position / current_duration) * 100
                    if completion_percentage >= 95:
                        print(f"Episode {self.current_episode} completed ({completion_percentage:.1f}%)")
                        self._mark_episode_completed()
                # Sleep before next check
                time.sleep(2)
            except Exception as e:
                print(f"Monitoring error: {e}")
                break
        self.should_monitor = False
    def _save_progress(self):
        """Save current playback progress to JSON"""
        try:
            if not self.current_series_code or not self.current_episode:
                return
            # Get current position and duration
            position = self.get_position()
            duration = self.get_duration()
            if position <= 0 or duration <= 0:
                return
            # Calculate progress percentage
            progress_percentage = (position / duration) * 100
            print(f"Saving progress: Episode {self.current_episode} at {position:.1f}s ({progress_percentage:.1f}%)")
            # Call the progress callback if available
            if hasattr(self, 'progress_callback') and self.progress_callback:
                self.progress_callback(self.current_series_code, self.current_episode, position, duration)
        except Exception as e:
            print(f"Error saving progress: {e}")
    def _mark_episode_completed(self):
        """Mark current episode as completed"""
        try:
            if not self.current_series_code or not self.current_episode:
                return
            print(f"Marking episode {self.current_episode} as completed")
            # Call the completion callback if available
            if hasattr(self, 'completion_callback') and self.completion_callback:
                self.completion_callback(self.current_series_code, self.current_episode)
        except Exception as e:
            print(f"Error marking episode completed: {e}")
    def set_progress_callback(self, callback):
        """Set callback for progress updates"""
        self.progress_callback = callback
    def set_completion_callback(self, callback):
        """Set callback for episode completion"""
        self.completion_callback = callback
    def get_playback_info(self) -> Dict[str, Any]:
        """
        Get comprehensive playback information
        Returns:
            Dictionary with current playback info
        """
        info = {
            'episode': self.current_episode,
            'total_episodes': self.total_episodes,
            'position': self.get_position(),
            'duration': self.get_duration(),
            'state': self.state.value,
            'playlist_index': self.current_playlist_index,
            'vlc_running': self.is_running()
        }
        if self.playlist_items and self.current_playlist_index < len(self.playlist_items):
            current_file = self.playlist_items[self.current_playlist_index]
            # Extract filename from URL
            filename = current_file.split('/')[-1] if '/' in current_file else current_file
            info['current_file'] = filename
        # Add progress percentage
        duration = info['duration']
        position = info['position']
        if duration > 0:
            progress_percent = (position / duration) * 100
            info['progress_percent'] = round(progress_percent, 1)
        else:
            info['progress_percent'] = 0
        return info
    def save_progress(self, storage, series_code: str, season_key: Optional[str] = None) -> bool:
        """
        Save current playback progress
        Args:
            storage: Storage instance to save to
            series_code: Series code
            season_key: Season key (if applicable)
        Returns:
            True if saved successfully
        """
        try:
            if self.current_episode:
                # Save last played episode
                storage.update_last_played_episode(series_code, season_key, self.current_episode)
                return True
        except Exception as e:
            print(f"Error saving progress: {e}")
        return False
    def cleanup(self):
        """Clean up player resources"""
        try:
            self.stop()
            self.should_monitor = False
            if self.monitoring_thread and self.monitoring_thread.is_alive():
                self.monitoring_thread.join(timeout=2)
            if self.list_player:
                self.list_player.release()
            if self.player:
                self.player.release()
            if self.instance:
                self.instance.release()
        except Exception as e:
            print(f"Error during cleanup: {e}")
