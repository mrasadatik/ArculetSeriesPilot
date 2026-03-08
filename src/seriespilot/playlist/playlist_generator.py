"""
Playlist Generator Module - Creates extended M3U playlists for episodic playback
Simple and focused on essential M3U functionality
"""
import os
import time
import json
import hashlib
from typing import List, Dict, Any, Optional


class PlaylistGenerator:
    """Generates simple extended M3U playlists for episodic playback"""
    
    # M3U file extensions and encoding
    M3U_EXTENSION = ".m3u8"
    M3U_ENCODING = "utf-8"
    LINE_ENDING = "\r\n"
    
    # Essential M3U directive support (only what's needed)
    EXTENDED_M3U_DIRECTIVES = {
        'EXTM3U': 'file_header',           # Required header
        'EXTINF': 'track_info',            # Track information with duration and title
        'PLAYLIST': 'playlist_title',       # Playlist display title
        'EXTGRP': 'group_begin',           # Begin named grouping
    }
    
    def __init__(self, playlist_dir: str = None):
        """
        Initialize Playlist Generator
        Args:
            playlist_dir: Directory to store playlist files (defaults to resources/data/series/playlists)
        """
        if playlist_dir is None:
            playlist_dir = os.path.join("resources", "data", "series", "playlists")
        self.playlist_dir = playlist_dir
        # Also set up structured playlists directory
        self.structured_playlist_dir = "playlists"
        # Cache directory for storing playlist metadata
        self.cache_dir = os.path.join("resources", "data", "cache", "playlists")
        self.ensure_playlist_directory()
    
    def ensure_playlist_directory(self):
        """Ensure playlist directories exist"""
        if not os.path.exists(self.playlist_dir):
            os.makedirs(self.playlist_dir)
        if not os.path.exists(self.structured_playlist_dir):
            os.makedirs(self.structured_playlist_dir)
        if not os.path.exists(self.cache_dir):
            os.makedirs(self.cache_dir)
    
    def ensure_directory(self, directory_path: str):
        """Ensure a specific directory exists"""
        if not os.path.exists(directory_path):
            os.makedirs(directory_path)
    
    def _get_media_info(self, file_path: str) -> Dict[str, Any]:
        """
        Get basic media information for a file
        Args:
            file_path: Path to media file
        Returns:
            Dictionary with basic media information
        """
        info = {
            'duration': -1,  # Default duration for M3U
            'filename': os.path.basename(file_path),
            'title': ''
        }
        
        # Generate title from filename
        name_without_ext = os.path.splitext(info['filename'])[0]
        info['title'] = name_without_ext.replace('_', ' ').replace('-', ' ').title()
        
        return info
    
    def _normalize_path_for_playlist(self, file_path: str, playlist_dir: str) -> str:
        """
        Normalize file path for playlist entry
        Args:
            file_path: Original file path or URL
            playlist_dir: Directory where playlist will be saved
        Returns:
            Normalized path for playlist
        """
        # Check if it's a URL (contains protocol like http://, https://, ftp://, etc.)
        if '://' in file_path and (
            file_path.startswith('http://') or 
            file_path.startswith('https://') or
            file_path.startswith('ftp://') or
            file_path.startswith('ftps://') or
            file_path.startswith('rtmp://') or
            file_path.startswith('rtsp://')
        ):
            # It's a URL, return as-is without any path manipulation
            return file_path
        
        # For local files, use relative paths when possible
        try:
            abs_file_path = os.path.abspath(file_path)
            abs_playlist_dir = os.path.abspath(playlist_dir)
            
            # Try to create relative path
            rel_path = os.path.relpath(abs_file_path, abs_playlist_dir)
            if not rel_path.startswith('..'):
                return rel_path.replace('\\', '/')
            else:
                # Use absolute path if relative goes up too many levels
                return abs_file_path.replace('\\', '/')
                
        except (ValueError, OSError):
            # Fallback to original path
            return file_path.replace('\\', '/')
    
    def _write_simple_m3u_header(self, f, series_name: str = "", total_episodes: int = 0, 
                                 start_episode: int = 1, content_type: str = "", group_key: str = "", 
                                 is_update: bool = False, original_generated_time: str = None) -> None:
        """
        Write simple M3U header with essential information
        Args:
            f: File handle
            series_name: Name of the series
            total_episodes: Total number of episodes
            start_episode: Starting episode number
            content_type: Content type (season, ova, etc.)
            group_key: Content group key
            is_update: Whether this is an update to existing playlist
            original_generated_time: Original generation time if updating
        """
        # Required M3U header
        f.write(f"#EXTM3U{self.LINE_ENDING}")
        
        # Playlist title directive (PLAYLIST)
        if series_name:
            if content_type and content_type != "series":
                playlist_title = f"{series_name} - {content_type.title()} {group_key}"
            else:
                playlist_title = series_name
            f.write(f"#PLAYLIST:{playlist_title}{self.LINE_ENDING}")
        
        # Simple metadata comments
        f.write(f"# Generated by: Arculet Series Pilot{self.LINE_ENDING}")
        
        # Handle generation/update timestamps
        if is_update and original_generated_time:
            f.write(f"# Generated on: {original_generated_time}{self.LINE_ENDING}")
            f.write(f"# Updated on: {time.strftime('%Y-%m-%d %H:%M:%S')}{self.LINE_ENDING}")
        else:
            f.write(f"# Generated on: {time.strftime('%Y-%m-%d %H:%M:%S')}{self.LINE_ENDING}")
        
        f.write(f"# Total Episodes: {total_episodes}{self.LINE_ENDING}")
        # f.write(f"# Starting Episode: {start_episode}{self.LINE_ENDING}")  # Removed - not needed in header
        
        if series_name:
            f.write(f"# Series: {series_name}{self.LINE_ENDING}")
        if content_type:
            f.write(f"# Content Type: {content_type.title()}{self.LINE_ENDING}")
        if group_key:
            f.write(f"# Group Key: {group_key}{self.LINE_ENDING}")
            
        f.write(f"#{self.LINE_ENDING}")  # Empty comment line for separation
    
    def _write_grouping_directive(self, f, group_name: str):
        """
        Write grouping directive (EXTGRP)
        Args:
            f: File handle  
            group_name: Name of the group
        """
        f.write(f"#EXTGRP:{group_name}{self.LINE_ENDING}")
    
    def _generate_playlist_cache_key(self, series_code: str, group_key: str, content_type: str) -> str:
        """
        Generate cache key for playlist
        Args:
            series_code: Series code
            group_key: Content group key
            content_type: Content type
        Returns:
            Cache key string
        """
        return f"{series_code}_{content_type}_{group_key}"
    
    def _get_cache_file_path(self, cache_key: str) -> str:
        """
        Get cache file path for given key
        Args:
            cache_key: Cache key
        Returns:
            Path to cache file
        """
        return os.path.join(self.cache_dir, f"{cache_key}.json")
    
    def _generate_episode_hash(self, episode_urls: List[str], start_episode: int, series_name: str) -> str:
        """
        Generate hash for episode list to detect changes
        Args:
            episode_urls: List of episode URLs
            start_episode: Starting episode number
            series_name: Series name
        Returns:
            Hash string
        """
        content = {
            'episode_urls': sorted(episode_urls),  # Sort for consistent hashing
            'start_episode': start_episode,
            'series_name': series_name,
            'total_episodes': len(episode_urls)
        }
        content_str = json.dumps(content, sort_keys=True)
        return hashlib.md5(content_str.encode('utf-8')).hexdigest()
    
    def _load_playlist_cache(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """
        Load playlist cache data
        Args:
            cache_key: Cache key
        Returns:
            Cache data or None if not found/invalid
        """
        cache_file = self._get_cache_file_path(cache_key)
        if not os.path.exists(cache_file):
            return None
        
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)
            
            # Validate cache structure
            required_fields = ['episode_hash', 'generated_time', 'flat_path', 'structured_path']
            if all(field in cache_data for field in required_fields):
                return cache_data
            else:
                return None
                
        except (json.JSONDecodeError, OSError):
            return None
    
    def _save_playlist_cache(self, cache_key: str, episode_hash: str, flat_path: str, 
                           structured_path: str, generated_time: str = None) -> None:
        """
        Save playlist cache data
        Args:
            cache_key: Cache key
            episode_hash: Hash of episode data
            flat_path: Path to flat playlist
            structured_path: Path to structured playlist
            generated_time: Generation timestamp (uses current time if None)
        """
        cache_data = {
            'episode_hash': episode_hash,
            'generated_time': generated_time or time.strftime('%Y-%m-%d %H:%M:%S'),
            'flat_path': flat_path,
            'structured_path': structured_path,
            'last_checked': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        cache_file = self._get_cache_file_path(cache_key)
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=2)
        except OSError:
            # Cache save failed, continue without caching
            pass
    
    def _extract_original_generated_time(self, playlist_path: str) -> Optional[str]:
        """
        Extract original generated time from existing playlist
        Args:
            playlist_path: Path to playlist file
        Returns:
            Original generated time or None
        """
        if not os.path.exists(playlist_path):
            return None
        
        try:
            with open(playlist_path, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.startswith('# Generated on:'):
                        return line.replace('# Generated on:', '').strip()
                    elif line.startswith('#EXTINF:'):
                        # Stop reading after headers
                        break
            return None
        except OSError:
            return None
    
    def _check_playlist_cache(self, series_code: str, group_key: str, content_type: str,
                            episode_urls: List[str], start_episode: int, series_name: str) -> Optional[Dict[str, str]]:
        """
        Check if cached playlist is still valid
        Args:
            series_code: Series code
            group_key: Content group key
            content_type: Content type
            episode_urls: List of episode URLs
            start_episode: Starting episode number
            series_name: Series name
        Returns:
            Cached playlist paths if valid, None otherwise
        """
        cache_key = self._generate_playlist_cache_key(series_code, group_key, content_type)
        cache_data = self._load_playlist_cache(cache_key)
        
        if not cache_data:
            return None
        
        # Generate current episode hash
        current_hash = self._generate_episode_hash(episode_urls, start_episode, series_name)
        
        # Check if hash matches
        if cache_data['episode_hash'] != current_hash:
            return None
        
        # Check if playlist files still exist
        flat_path = cache_data.get('flat_path', '')
        structured_path = cache_data.get('structured_path', '')
        
        if not (os.path.exists(flat_path) and os.path.exists(structured_path)):
            return None
        
        # Cache is valid, return paths
        return {
            'flat': flat_path,
            'structured': structured_path,
            'primary': structured_path,
            'cached': True,
            'generated_time': cache_data.get('generated_time')
        }
    
    def _generate_playlist_paths(self, series_name: str, series_code: str, 
                               content_type: str, group_key: str) -> Dict[str, str]:
        """
        Generate playlist file paths (must match _write_playlist_to_locations exactly)
        Args:
            series_name: Series name
            series_code: Series code
            content_type: Content type
            group_key: Group key
        Returns:
            Dictionary with flat and structured paths
        """
        # Generate filename 
        playlist_filename = self._generate_playlist_filename(series_code, content_type, group_key)
        
        # Location 1: Flat structure in resources/data/series/playlists/ (or specified playlist_dir)
        flat_path = os.path.join(self.playlist_dir, playlist_filename)
        
        # Location 2: Structured in ./playlists/[series name]/[content type]/
        structured_dir = self._create_structured_playlist_path(series_name, series_code, content_type, group_key)
        structured_path = os.path.join(structured_dir, playlist_filename)
        
        return {
            'flat': flat_path,
            'structured': structured_path
        }
    
    def _write_simple_m3u_header_content(self, series_name: str, content_type: str, 
                                       group_key: str, total_episodes: int, start_episode: int,
                                       series_code: str, is_update: bool = False, 
                                       original_generated_time: str = None) -> str:
        """
        Generate M3U header content with update handling
        Args:
            series_name: Series name
            content_type: Content type
            group_key: Group key
            total_episodes: Total number of episodes
            start_episode: Starting episode number
            series_code: Series code
            is_update: Whether this is an update
            original_generated_time: Original generation time
        Returns:
            Header content string
        """
        header_content = ""
        header_content += f"#EXTM3U{self.LINE_ENDING}"
        
        # Playlist title directive (PLAYLIST)
        if series_name:
            if content_type and content_type != "series":
                playlist_title = f"{series_name} - {content_type.title()} {group_key}"
            else:
                playlist_title = series_name
            header_content += f"#PLAYLIST:{playlist_title}{self.LINE_ENDING}"
        
        # Simple metadata comments
        header_content += f"# Generated by: Arculet Series Pilot{self.LINE_ENDING}"
        
        current_time = time.strftime('%Y-%m-%d %H:%M:%S')
        if is_update and original_generated_time:
            header_content += f"# Generated on: {original_generated_time}{self.LINE_ENDING}"
            header_content += f"# Updated on: {current_time}{self.LINE_ENDING}"
        else:
            header_content += f"# Generated on: {current_time}{self.LINE_ENDING}"
        
        header_content += f"# Total Episodes: {total_episodes}{self.LINE_ENDING}"
        
        if series_name:
            header_content += f"# Series: {series_name}{self.LINE_ENDING}"
        if content_type:
            header_content += f"# Content Type: {content_type.title()}{self.LINE_ENDING}"
        if group_key:
            header_content += f"# Group Key: {group_key}{self.LINE_ENDING}"
            
        header_content += f"#{self.LINE_ENDING}"  # Empty comment line for separation
        
        return header_content
    
    def _create_structured_playlist_path(self, series_name: str, series_code: str, 
                                       content_type: str, group_key: str) -> str:
        """
        Create structured playlist path: ./playlists/[name with code]/[content type]/[series-code+type+key.m3u8]
        Args:
            series_name: Name of the series
            series_code: Series code
            content_type: Type of content (season, ova, etc.)
            group_key: Content group key
        Returns:
            Path to structured playlist location
        """
        # Clean series name for filesystem
        clean_series_name = "".join(c for c in series_name if c.isalnum() or c in (' ', '-', '_')).strip()
        if not clean_series_name:
            clean_series_name = series_code
        
        # Create directory structure: ./playlists/[series name with code]/[content type]/
        series_folder_name = f"{clean_series_name} ({series_code})"
        series_dir = os.path.join(self.structured_playlist_dir, series_folder_name, content_type)
        
        # Ensure directory exists
        if not os.path.exists(series_dir):
            os.makedirs(series_dir)
        
        return series_dir
    
    def _generate_playlist_filename(self, series_code: str, content_type: str, group_key: str) -> str:
        """
        Generate playlist filename: [series-code]_[type]_[key].m3u8
        Args:
            series_code: Series code  
            content_type: Content type (season, ova, etc.)
            group_key: Content group key
        Returns:
            Playlist filename
        """
        return f"{series_code}_{content_type}_{group_key}{self.M3U_EXTENSION}"
    
    def _write_playlist_to_locations(self, playlist_content: str, series_name: str, series_code: str,
                                   content_type: str, group_key: str) -> Dict[str, str]:
        """
        Write playlist to both flat and structured locations
        Args:
            playlist_content: Complete playlist content
            series_name: Name of the series
            series_code: Series code
            content_type: Content type (season, ova, etc.)
            group_key: Content group key
        Returns:
            Dictionary with paths to created playlists
        """
        playlist_filename = self._generate_playlist_filename(series_code, content_type, group_key)
        
        # Location 1: Flat structure in resources/data/series/playlists/
        flat_path = os.path.join(self.playlist_dir, playlist_filename)
        
        # Location 2: Structured in ./playlists/[series name]/[content type]/
        structured_dir = self._create_structured_playlist_path(series_name, series_code, content_type, group_key)
        structured_path = os.path.join(structured_dir, playlist_filename)
        
        paths = {}
        
        # Write to flat location
        try:
            with open(flat_path, 'w', encoding=self.M3U_ENCODING, newline='') as f:
                f.write(playlist_content)
            paths['flat'] = flat_path
        except Exception as e:
            paths['flat'] = f"Error: {e}"
        
        # Write to structured location  
        try:
            with open(structured_path, 'w', encoding=self.M3U_ENCODING, newline='') as f:
                f.write(playlist_content)
            paths['structured'] = structured_path
        except Exception as e:
            paths['structured'] = f"Error: {e}"
        
        return paths
    
    def generate_playlist(self, series_code: str, group_key: Optional[str], content_type: str,
                         episode_urls: List[str], start_episode: int = 1,
                         series_name: str = "", media_settings: Dict[str, Any] = None,
                         playlist_type: str = "vod", series_metadata: Dict[str, Any] = None) -> Dict[str, str]:
        """
        Generate simple extended M3U playlist for episodes with caching
        Creates playlists in both flat and structured locations
        Args:
            series_code: Unique identifier for the series
            group_key: Content group key (e.g., 's1', 'ova1', etc.) - None for non-grouped series
            content_type: Type of content ('season', 'ova', 'oad', 'ona', 'extra', 'special', etc.)
            episode_urls: List of episode URLs
            start_episode: Episode number to start from (1-indexed)
            series_name: Display name of the series
            media_settings: Not used in simple version
            playlist_type: Not used in simple version
            series_metadata: Not used in simple version
        Returns:
            Dictionary with paths to created playlists: {'flat': path, 'structured': path, 'primary': primary_path, 'cached': boolean}
        """
        if not episode_urls:
            raise ValueError("No episode URLs provided")
        if start_episode < 1 or start_episode > len(episode_urls):
            raise ValueError(f"Invalid start episode: {start_episode}")
        
        # Use series_code as group_key if not provided (for non-grouped series)
        if group_key is None:
            group_key = "main"
            content_type = content_type or "series"
        
        # Check cache first
        cached_result = self._check_playlist_cache(
            series_code, group_key, content_type, 
            episode_urls, start_episode, series_name
        )
        
        if cached_result:
            print(f"Using cached playlist for {series_code}:{group_key}")
            return cached_result
        
        print(f"Generating new playlist for {series_code}:{group_key}")
        
        # Reorder episodes to start from specified episode
        ordered_episodes = episode_urls[start_episode-1:] + episode_urls[:start_episode-1]
        
        # Check if we need to update existing playlists
        paths = self._generate_playlist_paths(series_name, series_code, content_type, group_key)
        original_generated_time = self._extract_original_generated_time(paths['structured'])
        is_update = original_generated_time is not None
        current_time = time.strftime('%Y-%m-%d %H:%M:%S')
        
        # Build playlist content in memory
        playlist_content = ""
        
        # Write simple M3U header with update handling
        header_content = self._write_simple_m3u_header_content(
            series_name, content_type, group_key, len(episode_urls), 
            start_episode, series_code, is_update, original_generated_time
        )
        
        playlist_content += header_content
        
        # Process and write episodes
        for i, url in enumerate(ordered_episodes):
            actual_episode = ((start_episode - 1 + i) % len(episode_urls)) + 1
            
            # Get basic media information
            media_info = self._get_media_info(url)
            
            # Normalize path for playlist (we'll use flat playlist dir as reference)
            normalized_url = self._normalize_path_for_playlist(url, self.playlist_dir)
            
            # Create episode title - clean format without encoded filename parts
            episode_title = f"Episode {actual_episode:02d}"
            
            # Enhanced format with series information and structured code
            if series_name and series_code:
                # Build structured series code: [series_code:group_key:episode_number]
                if group_key and group_key != "main":
                    structured_code = f"{series_code}:{group_key}:{actual_episode:02d}"
                else:
                    structured_code = f"{series_code}:{actual_episode:02d}"
                
                enhanced_title = f"{series_name} [{structured_code}] - {episode_title} | {series_name} [{series_code}]"
            elif series_name:
                enhanced_title = f"{series_name} - {episode_title} | {series_name}"
            elif series_code:
                if group_key and group_key != "main":
                    structured_code = f"{series_code}:{group_key}:{actual_episode:02d}"
                else:
                    structured_code = f"{series_code}:{actual_episode:02d}"
                enhanced_title = f"[{structured_code}] - {episode_title} | [{series_code}]"
            else:
                enhanced_title = episode_title
            
            # Add grouping if enabled
            if content_type and content_type != "series":
                group_content = f"#EXTGRP:{content_type.title()} {group_key}{self.LINE_ENDING}"
                playlist_content += group_content
            elif series_name:
                group_content = f"#EXTGRP:{series_name}{self.LINE_ENDING}"
                playlist_content += group_content
            
            # Write simple EXTINF directive
            playlist_content += f"#EXTINF:{media_info['duration']},{enhanced_title}{self.LINE_ENDING}"
            
            # Write the media URL/path
            playlist_content += f"{normalized_url}{self.LINE_ENDING}"
            
            playlist_content += f"{self.LINE_ENDING}"  # Empty line for separation
        
        # Write to both locations
        result_paths = self._write_playlist_to_locations(
            playlist_content, series_name, series_code, content_type, group_key
        )
        
        # Set primary path (prefer structured if both succeed)
        if 'structured' in result_paths and not result_paths['structured'].startswith('Error:'):
            result_paths['primary'] = result_paths['structured']
        elif 'flat' in result_paths and not result_paths['flat'].startswith('Error:'):
            result_paths['primary'] = result_paths['flat']
        else:
            # Both failed
            raise Exception(f"Failed to create playlist in any location: {result_paths}")
        
        # Save to cache
        episode_hash = self._generate_episode_hash(episode_urls, start_episode, series_name)
        cache_key = self._generate_playlist_cache_key(series_code, group_key, content_type)
        self._save_playlist_cache(
            cache_key, episode_hash, 
            result_paths.get('flat', ''), result_paths.get('structured', ''),
            original_generated_time or current_time
        )
        
        # Add cache status
        result_paths['cached'] = False
        result_paths['generated_time'] = original_generated_time or current_time
        
        return result_paths
    
    def generate_single_episode_playlist(self, series_code: str, season_number: Optional[int],
                                       episode_url: str, episode_number: int,
                                       series_name: str = "", media_settings: Dict[str, Any] = None) -> str:
        """
        Generate simple extended M3U playlist for a single episode
        Args:
            series_code: Unique identifier for the series
            season_number: Season number (None if no seasons)
            episode_url: URL of the episode
            episode_number: Episode number
            series_name: Display name of the series
            media_settings: Not used in simple version
        Returns:
            Path to generated playlist file
        """
        # Generate playlist filename
        if season_number:
            playlist_filename = f"{series_code}_s{season_number:02d}_e{episode_number:03d}{self.M3U_EXTENSION}"
        else:
            playlist_filename = f"{series_code}_e{episode_number:03d}{self.M3U_EXTENSION}"
        
        playlist_path = os.path.join(self.playlist_dir, playlist_filename)
        
        try:
            with open(playlist_path, 'w', encoding=self.M3U_ENCODING, newline='') as f:
                # Write simple M3U header
                f.write(f"#EXTM3U{self.LINE_ENDING}")
                
                # Playlist title
                if series_name:
                    if season_number:
                        playlist_title = f"{series_name} - Season {season_number} Episode {episode_number}"
                    else:
                        playlist_title = f"{series_name} - Episode {episode_number}"
                    f.write(f"#PLAYLIST:{playlist_title}{self.LINE_ENDING}")
                
                # Simple metadata comments
                f.write(f"# Generated by: Arculet Series Pilot{self.LINE_ENDING}")
                f.write(f"# Generated on: {time.strftime('%Y-%m-%d %H:%M:%S')}{self.LINE_ENDING}")
                f.write(f"# Total Episodes: 1{self.LINE_ENDING}")
                # f.write(f"# Starting Episode: {episode_number}{self.LINE_ENDING}")  # Removed - not needed in header
                
                if series_name:
                    f.write(f"# Series: {series_name}{self.LINE_ENDING}")
                if season_number:
                    f.write(f"# Season: {season_number}{self.LINE_ENDING}")
                    
                f.write(f"#{self.LINE_ENDING}")  # Empty comment line for separation
                
                # Get media information
                media_info = self._get_media_info(episode_url)
                
                # Normalize path for playlist
                normalized_url = self._normalize_path_for_playlist(episode_url, self.playlist_dir)
                
                # Create episode title - clean format without encoded filename parts
                episode_title = f"Episode {episode_number:02d}"
                
                # Enhanced format with series information and structured code
                if series_name and series_code:
                    # Build structured series code: [series_code:season:episode_number]
                    if season_number:
                        structured_code = f"{series_code}:s{season_number}:{episode_number:02d}"
                    else:
                        structured_code = f"{series_code}:{episode_number:02d}"
                    
                    enhanced_title = f"{series_name} [{structured_code}] - {episode_title} | {series_name} [{series_code}]"
                elif series_name:
                    enhanced_title = f"{series_name} - {episode_title} | {series_name}"
                elif series_code:
                    if season_number:
                        structured_code = f"{series_code}:s{season_number}:{episode_number:02d}"
                    else:
                        structured_code = f"{series_code}:{episode_number:02d}"
                    enhanced_title = f"[{structured_code}] - {episode_title} | [{series_code}]"
                else:
                    enhanced_title = episode_title
                
                # Write EXTINF directive
                f.write(f"#EXTINF:{media_info['duration']},{enhanced_title}{self.LINE_ENDING}")
                
                # Write the media URL/path
                f.write(f"{normalized_url}{self.LINE_ENDING}")
            
            return playlist_path
            
        except Exception as e:
            raise Exception(f"Failed to generate single episode playlist: {e}")
