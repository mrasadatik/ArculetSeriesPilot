"""
JSON Storage Module - Handles the enhanced JSON structure for series management
with better organization and episode arrays.
"""
import json
import os
from typing import Dict, Any, Optional, List
from datetime import datetime

class JSONStorage:
    """JSON storage for the enhanced series configuration format"""

    def __init__(self, data_dir: str = None):
        """
        Initialize JSON Storage
        Args:
            data_dir: Directory to store JSON files (defaults to ./resources/data)
        """

        if data_dir is None:
            data_dir = os.path.join("resources", "data")
        self.data_dir = data_dir
        self.series_dir = os.path.join(data_dir, "series")
        self.series_configs_dir = os.path.join(data_dir, "series", "configs")
        self.progress_dir = os.path.join(data_dir, "series", "progress")
        self.playlist_dir = os.path.join(data_dir, "series", "playlists")
        self.ensure_data_directories()

    def ensure_data_directories(self):
        """Ensure all data directories exist"""

        directories = [
            self.data_dir,
            self.series_dir,
            self.series_configs_dir,
            self.progress_dir,
            self.playlist_dir
        ]
        for directory in directories:
            if not os.path.exists(directory):
                os.makedirs(directory)
                print(f"Created directory: {directory}")

    def _get_series_file_path(self, series_code: str) -> str:
        """
        Get the file path for a specific series config
        Args:
            series_code: Series code
        Returns:
            File path for the series JSON file
        """

        return os.path.join(self.series_configs_dir, f"{series_code}.json")

    def _get_progress_file_path(self, series_code: str) -> str:
        """
        Get the file path for a specific series progress
        Args:
            series_code: Series code
        Returns:
            File path for the series progress JSON file
        """

        return os.path.join(self.progress_dir, f"{series_code}_progress.json")

    def _get_playlist_file_path(self, series_code: str, season: int = None) -> str:
        """
        Get the file path for a specific series playlist
        Args:
            series_code: Series code
            season: Season number (optional)
        Returns:
            File path for the playlist file
        """

        if season:
            filename = f"{series_code}_s{season:02d}.m3u"
        else:
            filename = f"{series_code}.m3u"
        return os.path.join(self.playlist_dir, filename)

    def load_all_configs(self) -> Dict[str, Any]:
        """
        Load all series configurations from individual files
        Returns:
            Dictionary with all series configurations
        """

        configs = {"series": {}}
        # Get all JSON files in the series configs directory
        if os.path.exists(self.series_configs_dir):
            for filename in os.listdir(self.series_configs_dir):
                if filename.endswith('.json'):
                    series_code = filename[:-5]  # Remove .json extension
                    try:
                        series_config = self.load_series_config(series_code)
                        if series_config:
                            configs["series"][series_code] = series_config
                    except Exception:
                        continue  # Skip invalid files
        return configs

    def save_all_configs(self, configs: Dict[str, Any]):
        """
        Save all series configurations to individual files
        Args:
            configs: Dictionary with all series configurations
        """

        try:
            series_configs = configs.get("series", {})
            for series_code, series_config in series_configs.items():
                self.save_series_config(series_code, series_config)
        except Exception as e:
            raise Exception(f"Failed to save configurations: {e}")

    def get_series_config(self, series_code: str) -> Optional[Dict[str, Any]]:
        """
        Get configuration for a specific series from its individual file
        Args:
            series_code: Series code
        Returns:
            Series configuration or None if not found
        """

        file_path = self._get_series_file_path(series_code)
        if not os.path.exists(file_path):
            return None
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return None

    def save_series_config(self, series_code: str, series_config: Dict[str, Any]):
        """
        Save configuration for a specific series to its individual file
        Args:
            series_code: Series code
            series_config: Series configuration
        """

        file_path = self._get_series_file_path(series_code)
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(series_config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            raise Exception(f"Failed to save series configuration for {series_code}: {e}")

    def get_series_episodes(self, series_code: str, season_key: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get episodes for a series/season
        Args:
            series_code: Series code
            season_key: Season key (e.g., "season_1", "season_2")
        Returns:
            List of episode dictionaries with 'number' and 'url' keys
        """

        series_config = self.get_series_config(series_code)
        if not series_config:
            return []
        if series_config.get("has_seasons", False) and season_key:
            seasons = series_config.get("seasons", {})
            season_data = seasons.get(season_key, {})
            return season_data.get("episodes", [])
        else:
            return series_config.get("episodes", [])

    def update_series_episodes(self, series_code: str, episodes: List[Dict[str, Any]],
                              season_key: Optional[str] = None):
        """
        Update episodes for a series/season
        Args:
            series_code: Series code
            episodes: List of episode dictionaries
            season_key: Season key (e.g., "season_1")
        """

        series_config = self.get_series_config(series_code)
        if not series_config:
            return
        if series_config.get("has_seasons", False) and season_key:
            if "seasons" not in series_config:
                series_config["seasons"] = {}
            if season_key not in series_config["seasons"]:
                series_config["seasons"][season_key] = {
                    "url": "",
                    "file_extensions": ["mkv", "mp4", "avi"],
                    "episodes": [],
                    "media_settings": {
                        "default_audio": "English",
                        "audio_forbidden_words": [],
                        "default_subtitles": "English",
                        "subtitle_forbidden_words": []
                    }
                }
            series_config["seasons"][season_key]["episodes"] = episodes
        else:
            series_config["episodes"] = episodes
        self.save_series_config(series_code, series_config)

    def get_episode_urls(self, series_code: str, season_key: Optional[str] = None) -> List[str]:
        """
        Extract episode URLs from series configuration
        Args:
            series_code: Series code
            season_key: Season key
        Returns:
            List of episode URLs
        """

        episodes = self.get_series_episodes(series_code, season_key)
        return [episode.get("url", "") for episode in episodes if episode.get("url")]

    def add_episode(self, series_code: str, episode_number: int, episode_url: str,
                   season_key: Optional[str] = None):
        """
        Add a single episode to a series/season
        Args:
            series_code: Series code
            episode_number: Episode number
            episode_url: Episode URL
            season_key: Season key
        """

        episodes = self.get_series_episodes(series_code, season_key)
        # Check if episode already exists
        for episode in episodes:
            if episode.get("number") == episode_number:
                episode["url"] = episode_url
                break
        else:
            # Add new episode
            episodes.append({
                "number": episode_number,
                "url": episode_url
            })
        # Sort episodes by number
        episodes.sort(key=lambda x: x.get("number", 0))
        self.update_series_episodes(series_code, episodes, season_key)

    def create_series_config(self, series_code: str, series_name: str,
                           has_seasons: bool, **kwargs) -> Dict[str, Any]:
        """
        Create a new series configuration in enhanced format
        Args:
            series_code: Unique series identifier
            series_name: Display name
            has_seasons: Whether series has seasons
            **kwargs: Additional configuration options
        Returns:
            New series configuration
        """

        config = {
            "code": series_code,
            "name": series_name,
            "has_seasons": has_seasons
        }
        if has_seasons:
            config["seasons"] = {}
        else:
            config.update({
                "url": kwargs.get("url", ""),
                "file_extensions": kwargs.get("file_extensions", ["mkv", "mp4", "avi"]),
                "episodes": [],
                "media_settings": kwargs.get("media_settings", {
                    "default_audio": "English",
                    "audio_forbidden_words": [],
                    "default_subtitles": "English",
                    "subtitle_forbidden_words": []
                })
            })
        return config

    def add_season(self, series_code: str, season_key: str, season_url: str = "",
                  file_extensions: List[str] = None, media_settings: Dict[str, Any] = None):
        """
        Add a season to a series
        Args:
            series_code: Series code
            season_key: Season key (e.g., "season_1")
            season_url: Season directory URL
            file_extensions: File extensions for this season
            media_settings: Media settings for this season
        """

        series_config = self.get_series_config(series_code)
        if not series_config or not series_config.get("has_seasons", False):
            return
        if "seasons" not in series_config:
            series_config["seasons"] = {}
        series_config["seasons"][season_key] = {
            "url": season_url,
            "file_extensions": file_extensions or ["mkv", "mp4", "avi"],
            "episodes": [],
            "media_settings": media_settings or {
                "default_audio": "English",
                "audio_forbidden_words": [],
                "default_subtitles": "English",
                "subtitle_forbidden_words": []
            }
        }
        self.save_series_config(series_code, series_config)

    def get_season_list(self, series_code: str) -> List[str]:
        """
        Get list of season keys for a series
        Args:
            series_code: Series code
        Returns:
            List of season keys
        """

        series_config = self.get_series_config(series_code)
        if not series_config or not series_config.get("has_seasons", False):
            return []
        return list(series_config.get("seasons", {}).keys())

    def get_media_settings(self, series_code: str, season_key: Optional[str] = None) -> Dict[str, Any]:
        """
        Get media settings for a series/season
        Args:
            series_code: Series code
            season_key: Season key
        Returns:
            Media settings dictionary
        """

        series_config = self.get_series_config(series_code)
        if not series_config:
            return {}
        if series_config.get("has_seasons", False) and season_key:
            seasons = series_config.get("seasons", {})
            season_data = seasons.get(season_key, {})
            return season_data.get("media_settings", {})
        else:
            return series_config.get("media_settings", {})

    def update_media_settings(self, series_code: str, media_settings: Dict[str, Any],
                             season_key: Optional[str] = None):
        """
        Update media settings for a series/season
        Args:
            series_code: Series code
            media_settings: New media settings
            season_key: Season key
        """

        series_config = self.get_series_config(series_code)
        if not series_config:
            return
        if series_config.get("has_seasons", False) and season_key:
            if "seasons" not in series_config:
                series_config["seasons"] = {}
            if season_key not in series_config["seasons"]:
                return
            series_config["seasons"][season_key]["media_settings"] = media_settings
        else:
            series_config["media_settings"] = media_settings
        self.save_series_config(series_code, series_config)

    def get_file_extensions(self, series_code: str, season_key: Optional[str] = None) -> List[str]:
        """
        Get file extensions for a series/season
        Args:
            series_code: Series code
            season_key: Season key
        Returns:
            List of file extensions
        """

        series_config = self.get_series_config(series_code)
        if not series_config:
            return ["mkv", "mp4", "avi"]
        if series_config.get("has_seasons", False) and season_key:
            seasons = series_config.get("seasons", {})
            season_data = seasons.get(season_key, {})
            return season_data.get("file_extensions", ["mkv", "mp4", "avi"])
        else:
            return series_config.get("file_extensions", ["mkv", "mp4", "avi"])

    def update_file_extensions(self, series_code: str, file_extensions: List[str],
                              season_key: Optional[str] = None):
        """
        Update file extensions for a series/season
        Args:
            series_code: Series code
            file_extensions: New file extensions
            season_key: Season key
        """

        series_config = self.get_series_config(series_code)
        if not series_config:
            return
        if series_config.get("has_seasons", False) and season_key:
            if "seasons" not in series_config:
                series_config["seasons"] = {}
            if season_key not in series_config["seasons"]:
                return
            series_config["seasons"][season_key]["file_extensions"] = file_extensions
        else:
            series_config["file_extensions"] = file_extensions
        self.save_series_config(series_code, series_config)

    def list_all_series(self) -> List[Dict[str, Any]]:
        """
        List all series with basic information
        Returns:
            List of series information dictionaries
        """

        configs = self.load_all_configs()
        series_list = []
        for code, series_data in configs.get("series", {}).items():
            series_info = {
                "code": code,
                "name": series_data.get("name", "Unknown"),
                "has_seasons": series_data.get("has_seasons", False)
            }
            if series_data.get("has_seasons", False):
                seasons = series_data.get("seasons", {})
                series_info["season_count"] = len(seasons)
                series_info["seasons"] = list(seasons.keys())
                # Calculate total episodes across all seasons
                total_episodes = 0
                for season_data in seasons.values():
                    total_episodes += len(season_data.get("episodes", []))
                series_info["total_episodes"] = total_episodes
            else:
                episodes = series_data.get("episodes", [])
                series_info["total_episodes"] = len(episodes)
            series_list.append(series_info)
        return series_list

    def delete_series(self, series_code: str) -> bool:
        """
        Delete a series configuration by removing its file
        Args:
            series_code: Series code to delete
        Returns:
            True if deleted, False if not found
        """

        file_path = self._get_series_file_path(series_code)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
                return True
            except Exception:
                return False
        return False

    def delete_season(self, series_code: str, season_key: str) -> bool:
        """
        Delete a season from a series
        Args:
            series_code: Series code
            season_key: Season key to delete
        Returns:
            True if deleted, False if not found
        """

        series_config = self.get_series_config(series_code)
        if not series_config or not series_config.get("has_seasons", False):
            return False
        seasons = series_config.get("seasons", {})
        if season_key in seasons:
            del seasons[season_key]
            self.save_series_config(series_code, series_config)
            return True
        return False

    def get_series_url(self, series_code: str, season_key: Optional[str] = None) -> str:
        """
        Get URL for a series/season
        Args:
            series_code: Series code
            season_key: Season key
        Returns:
            URL string
        """

        series_config = self.get_series_config(series_code)
        if not series_config:
            return ""
        if series_config.get("has_seasons", False) and season_key:
            seasons = series_config.get("seasons", {})
            season_data = seasons.get(season_key, {})
            return season_data.get("base_url", season_data.get("url", ""))  # Backward compatibility
        else:
            return series_config.get("base_url", series_config.get("url", ""))  # Backward compatibility

    def update_series_url(self, series_code: str, url: str, season_key: Optional[str] = None):
        """
        Update URL for a series/season
        Args:
            series_code: Series code
            url: New URL
            season_key: Season key
        """

        series_config = self.get_series_config(series_code)
        if not series_config:
            return
        if series_config.get("has_seasons", False) and season_key:
            if "seasons" not in series_config:
                series_config["seasons"] = {}
            if season_key not in series_config["seasons"]:
                return
            series_config["seasons"][season_key]["base_url"] = url
        else:
            series_config["base_url"] = url
        self.save_series_config(series_code, series_config)

    def convert_episode_urls_to_episodes(self, episode_urls: List[str]) -> List[Dict[str, Any]]:
        """
        Convert a list of episode URLs to episode objects
        Args:
            episode_urls: List of episode URLs
        Returns:
            List of episode dictionaries
        """

        episodes = []
        for i, url in enumerate(episode_urls, 1):
            episodes.append({
                "number": i,
                "url": url
            })
        return episodes

    def import_from_enhanced_format(self, enhanced_data: Dict[str, Any]):
        """
        Import data from the enhanced format structure to individual files
        Args:
            enhanced_data: Data in enhanced format
        """

        if "series" in enhanced_data:
            series_configs = enhanced_data["series"]
        else:
            # Assume the data is already in the correct format
            series_configs = enhanced_data
        # Save each series to its own file
        for series_code, series_config in series_configs.items():
            self.save_series_config(series_code, series_config)

    def load_series_config(self, series_code: str) -> Optional[Dict[str, Any]]:
        """
        Legacy method name for backward compatibility
        """

        return self.get_series_config(series_code)

    def save_series_config_legacy(self, series_code: str, config: Dict[str, Any]):
        """
        Legacy method name for backward compatibility
        """

        self.save_series_config(series_code, config)

    def update_last_played_episode(self, series_code: str, season_key: Optional[str], episode_number: int):
        """
        Update the last played episode for a series
        Args:
            series_code: Series code
            season_key: Season key (None for non-seasonal series)
            episode_number: Episode number
        """

        series_config = self.get_series_config(series_code)
        if not series_config:
            return
        if series_config.get("has_seasons", False) and season_key:
            if "seasons" not in series_config:
                series_config["seasons"] = {}
            if season_key not in series_config["seasons"]:
                return
            series_config["seasons"][season_key]["last_played_episode"] = episode_number
        else:
            series_config["last_played_episode"] = episode_number
        self.save_series_config(series_code, series_config)

    def get_last_played_episode(self, series_code: str, season_key: Optional[str] = None) -> int:
        """
        Get the last played episode for a series
        Args:
            series_code: Series code
            season_key: Season key (None for non-seasonal series)
        Returns:
            Last played episode number (default: 1)
        """

        series_config = self.get_series_config(series_code)
        if not series_config:
            return 1
        if series_config.get("has_seasons", False) and season_key:
            seasons = series_config.get("seasons", {})
            season_data = seasons.get(season_key, {})
            return season_data.get("last_played_episode", 1)
        else:
            return series_config.get("last_played_episode", 1)

    def delete_series_config(self, series_code: str) -> bool:
        """
        Legacy method name for backward compatibility with setup scripts
        Args:
            series_code: Series code to delete
        Returns:
            True if deleted, False if not found
        """

        return self.delete_series(series_code)

    # Progress tracking methods
    def save_progress(self, series_code: str, episode_number: int, position: float, duration: float, season: int = None):
        """
        Save episode progress to separate progress file
        Args:
            series_code: Series code
            episode_number: Episode number
            position: Current position in seconds
            duration: Total duration in seconds
            season: Season number (optional)
        """

        progress_file = self._get_progress_file_path(series_code)
        # Load existing progress
        progress_data = {}
        if os.path.exists(progress_file):
            try:
                with open(progress_file, 'r', encoding='utf-8') as f:
                    progress_data = json.load(f)
            except (json.JSONDecodeError, IOError):
                progress_data = {}
        # Initialize structure if needed
        if 'series_code' not in progress_data:
            progress_data['series_code'] = series_code
        if 'episodes' not in progress_data:
            progress_data['episodes'] = {}
        # Create episode key
        episode_key = f"s{season:02d}e{episode_number:02d}" if season else f"e{episode_number:02d}"
        # Save progress
        progress_data['episodes'][episode_key] = {
            'episode_number': episode_number,
            'season': season,
            'position': position,
            'duration': duration,
            'percentage': (position / duration) * 100 if duration > 0 else 0,
            'timestamp': datetime.now().isoformat(),
            'last_updated': datetime.now().timestamp()
        }
        # Save to file
        try:
            with open(progress_file, 'w', encoding='utf-8') as f:
                json.dump(progress_data, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error saving progress: {e}")

    def load_progress(self, series_code: str) -> Dict[str, Any]:
        """
        Load episode progress from progress file
        Args:
            series_code: Series code
        Returns:
            Progress data dictionary
        """

        progress_file = self._get_progress_file_path(series_code)
        if not os.path.exists(progress_file):
            return {'series_code': series_code, 'episodes': {}}
        try:
            with open(progress_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading progress: {e}")
            return {'series_code': series_code, 'episodes': {}}

    def get_episode_progress(self, series_code: str, episode_number: int, season: int = None) -> Dict[str, Any]:
        """
        Get progress for a specific episode
        Args:
            series_code: Series code
            episode_number: Episode number
            season: Season number (optional)
        Returns:
            Episode progress data
        """

        progress_data = self.load_progress(series_code)
        episode_key = f"s{season:02d}e{episode_number:02d}" if season else f"e{episode_number:02d}"
        return progress_data.get('episodes', {}).get(episode_key, {})

    def mark_episode_completed(self, series_code: str, episode_number: int, season: int = None):
        """
        Mark an episode as completed
        Args:
            series_code: Series code
            episode_number: Episode number
            season: Season number (optional)
        """

        progress_data = self.load_progress(series_code)
        episode_key = f"s{season:02d}e{episode_number:02d}" if season else f"e{episode_number:02d}"
        if 'episodes' not in progress_data:
            progress_data['episodes'] = {}
        if episode_key not in progress_data['episodes']:
            progress_data['episodes'][episode_key] = {
                'episode_number': episode_number,
                'season': season
            }
        progress_data['episodes'][episode_key].update({
            'completed': True,
            'completed_timestamp': datetime.now().isoformat(),
            'completion_time': datetime.now().timestamp()
        })
        # Save back to file
        progress_file = self._get_progress_file_path(series_code)
        try:
            with open(progress_file, 'w', encoding='utf-8') as f:
                json.dump(progress_data, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error saving completion status: {e}")
