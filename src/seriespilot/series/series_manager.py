"""
Series Manager Module - Handles series management, metadata, and episode listing
"""
import re
import requests
from bs4 import BeautifulSoup
from typing import Dict, Any, List, Optional, Tuple
from urllib.parse import urljoin, urlparse
from ..storage.json_storage import JSONStorage
class SeriesManager:
    """Manages series configurations, metadata, and episode discovery"""
    def __init__(self, storage: JSONStorage):
        """
        Initialize Series Manager
        Args:
            storage: JSON storage instance
        """
        self.storage = storage
        self.default_extensions = ['mkv', 'mp4', 'avi']
        
    def _has_grouping(self, config: Dict[str, Any]) -> bool:
        """
        Check if series has grouping (backward compatible)
        Args:
            config: Series configuration
        Returns:
            True if series has grouping
        """
        return config.get('has_grouping', config.get('has_groups', config.get('has_seasons', False)))
    def create_series_config(self, series_code: str, series_name: str,
                           has_groups: bool, group_number: Optional[int] = None,
                           group_url: str = "", group_type: str = "season",
                           group_name: str = "") -> Dict[str, Any]:
        """
        Create a new series configuration with array-based content groups support
        Args:
            series_code: Unique identifier for the series
            series_name: Display name of the series
            has_groups: Whether the series has content groups (seasons/OVA/etc)
            group_number: Content group number (if has_groups)
            group_url: URL for the content group directory
            group_type: Type of content (season, ova, oad, ona, etc)
            group_name: Display name for the group
        Returns:
            New series configuration dictionary
        """
        base_config = {
            'code': series_code,
            'name': series_name,
            'has_grouping': has_groups
        }
        
        if has_groups:
            # Use new array-based content_groups structure
            group_config = {
                'type': group_type,
                'number': group_number,
                'name': group_name or f"{group_type.title()} {group_number}",
                'base_url': group_url,
                'file_extensions': [],  # Will be populated dynamically during discovery
                'episodes': [],
                'media_settings': {
                    'default_audio': 'English',
                    'default_subtitles': 'English',
                    'audio_forbidden_words': [],
                    'subtitle_forbidden_words': []
                }
            }
            
            base_config['content_groups'] = [group_config]  # Array structure
        else:
            base_config.update({
                'base_url': group_url,
                'file_extensions': [],  # Will be populated dynamically during discovery
                'episodes': [],
                'media_settings': {
                    'default_audio': 'English',
                    'default_subtitles': 'English',
                    'audio_forbidden_words': [],
                    'subtitle_forbidden_words': []
                }
            })
        return base_config
    def get_series_config(self, series_code: str) -> Optional[Dict[str, Any]]:
        """
        Get series configuration
        Args:
            series_code: Unique identifier for the series
        Returns:
            Series configuration or None if not found
        """
        return self.storage.get_series_config(series_code)
    def save_series_config(self, series_code: str, config: Dict[str, Any]):
        """
        Save series configuration
        Args:
            series_code: Unique identifier for the series
            config: Series configuration
        """
        self.storage.save_series_config(series_code, config)
    def update_file_extensions(self, config: Dict[str, Any], season_identifier: Optional[str],
                             extensions_input: str, session_only: bool = True) -> List[str]:
        """
        Update file extensions for a series/content group
        Args:
            config: Series configuration
            season_identifier: Season identifier (e.g., 'season_1', 'ova_1') or group number for old format
            extensions_input: User input for extensions
            session_only: Whether changes are session-only
        Returns:
            Updated extensions list
        """
        # Get current extensions
        if self._has_grouping(config) and season_identifier is not None:
            content_groups = config.get('content_groups', config.get('seasons', {}))
            current_extensions = []
            
            # Handle both new array-based and old key-based structures
            if isinstance(content_groups, list):
                # New array-based structure - find group by season identifier
                target_group = None
                if isinstance(season_identifier, str) and '_' in season_identifier:
                    # Parse season_identifier like 'season_1', 'ova_1'
                    group_type, group_number_str = season_identifier.split('_', 1)
                    try:
                        group_number = int(group_number_str)
                        for group in content_groups:
                            if group.get('type') == group_type and group.get('number') == group_number:
                                target_group = group
                                break
                    except ValueError:
                        pass
                
                # Fallback: try as group number (for backward compatibility)
                if not target_group:
                    try:
                        group_number = int(season_identifier)
                        for group in content_groups:
                            if group.get('number') == group_number:
                                target_group = group
                                break
                    except (ValueError, TypeError):
                        pass
                
                if target_group:
                    current_extensions = target_group.get('file_extensions', [])
            elif isinstance(content_groups, dict):
                # Old key-based structure - access by group key
                group_key = str(season_identifier)
                if group_key in content_groups:
                    current_extensions = content_groups[group_key].get('file_extensions', [])
            
            if not current_extensions:
                current_extensions = []
        else:
            current_extensions = config.get('file_extensions', [])
            
        new_extensions = current_extensions.copy()
        
        # Parse input
        extensions_input = extensions_input.strip()
        if extensions_input.startswith('r:'):
            # Reset extensions
            new_list = extensions_input[2:].split(',')
            new_extensions = [ext.strip() for ext in new_list if ext.strip()]
        else:
            # Append extensions
            new_list = extensions_input.split(',')
            for ext in new_list:
                ext = ext.strip()
                if ext and ext not in new_extensions:
                    new_extensions.append(ext)
        
        # Update config if not session-only
        if not session_only:
            if self._has_grouping(config) and season_identifier is not None:
                content_groups = config.get('content_groups', config.get('seasons', {}))
                
                # Handle both new array-based and old key-based structures
                if isinstance(content_groups, list):
                    # New array-based structure - find and update group by season identifier
                    target_group = None
                    if isinstance(season_identifier, str) and '_' in season_identifier:
                        # Parse season_identifier like 'season_1', 'ova_1'
                        group_type, group_number_str = season_identifier.split('_', 1)
                        try:
                            group_number = int(group_number_str)
                            for group in content_groups:
                                if group.get('type') == group_type and group.get('number') == group_number:
                                    target_group = group
                                    break
                        except ValueError:
                            pass
                    
                    # Fallback: try as group number (for backward compatibility)
                    if not target_group:
                        try:
                            group_number = int(season_identifier)
                            for group in content_groups:
                                if group.get('number') == group_number:
                                    target_group = group
                                    break
                        except (ValueError, TypeError):
                            pass
                    
                    if target_group:
                        target_group['file_extensions'] = new_extensions
                elif isinstance(content_groups, dict):
                    # Old key-based structure - update by group key
                    group_key = str(season_identifier)
                    if group_key in content_groups:
                        content_groups[group_key]['file_extensions'] = new_extensions
            else:
                config['file_extensions'] = new_extensions
                
        return new_extensions
    def update_media_settings(self, config: Dict[str, Any], group_key: Optional[str],
                            audio_lang: Optional[str] = None, subtitle_lang: Optional[str] = None,
                            audio_forbidden: Optional[str] = None, subtitle_forbidden: Optional[str] = None,
                            session_only: bool = True):
        """
        Update media settings for a series/content group
        Args:
            config: Series configuration
            group_key: Content group key (None if no groups)
            audio_lang: Default audio language
            subtitle_lang: Default subtitle language
            audio_forbidden: Forbidden words for audio (comma-separated or r:list)
            subtitle_forbidden: Forbidden words for subtitles (comma-separated or r:list)
            session_only: Whether changes are session-only
        """
        # Get current settings
        if self._has_grouping(config) and group_key:
            # Try new content_groups structure first, fallback to seasons for backward compatibility
            if 'content_groups' in config and group_key in config['content_groups']:
                settings = config['content_groups'][group_key]['media_settings']
            elif 'seasons' in config and group_key in config['seasons']:
                settings = config['seasons'][group_key]['media_settings']
            else:
                settings = config.setdefault('media_settings', {})
        else:
            settings = config['media_settings']
        # Update settings
        if audio_lang:
            settings['default_audio'] = audio_lang
        if subtitle_lang:
            settings['default_subtitles'] = subtitle_lang
        if audio_forbidden:
            if audio_forbidden.startswith('r:'):
                # Reset
                new_words = audio_forbidden[2:].split(',')
                settings['audio_forbidden_words'] = [w.strip() for w in new_words if w.strip()]
            else:
                # Append
                new_words = audio_forbidden.split(',')
                for word in new_words:
                    word = word.strip()
                    if word and word not in settings['audio_forbidden_words']:
                        settings['audio_forbidden_words'].append(word)
        if subtitle_forbidden:
            if subtitle_forbidden.startswith('r:'):
                # Reset
                new_words = subtitle_forbidden[2:].split(',')
                settings['subtitle_forbidden_words'] = [w.strip() for w in new_words if w.strip()]
            else:
                # Append
                new_words = subtitle_forbidden.split(',')
                for word in new_words:
                    word = word.strip()
                    if word and word not in settings['subtitle_forbidden_words']:
                        settings['subtitle_forbidden_words'].append(word)
    def discover_episodes(self, url: str, extensions: List[str], episode_identifier_config: Dict[str, Any] = None) -> List[str]:
        """
        Discover episode URLs from a directory URL
        Args:
            url: Directory URL to scan
            extensions: File extensions to look for
            episode_identifier_config: Episode identifier configuration for sorting
        Returns:
            List of episode URLs
        """
        try:
            # Add timeout and headers to avoid blocking
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            episode_urls = []
            # Look for links with video file extensions
            for link in soup.find_all('a', href=True):
                href = link['href']
                # Skip parent directory links
                if href in ['../', '../', './', './']:
                    continue
                # Check if link ends with any of the allowed extensions
                if any(href.lower().endswith(f'.{ext}') for ext in extensions):
                    full_url = urljoin(url, href)
                    episode_urls.append(full_url)
            
            # Sort episodes based on identifier config or natural sort
            if episode_identifier_config and episode_identifier_config.get('enabled', False):
                episode_urls = self._sort_episodes_by_identifiers(episode_urls, episode_identifier_config)
            else:
                # Default natural sort (original behavior)
                episode_urls.sort(key=self._natural_sort_key)
            
            return episode_urls
        except requests.RequestException as e:
            raise Exception(f"Failed to fetch episode list: {e}")
        except Exception as e:
            raise Exception(f"Error parsing episode list: {e}")
            
    def _sort_episodes_by_identifiers(self, episode_urls: List[str], identifier_config: Dict[str, Any]) -> List[str]:
        """
        Sort episodes using identifier patterns
        Args:
            episode_urls: List of episode URLs
            identifier_config: Episode identifier configuration
        Returns:
            Sorted list of episode URLs
        """
        # Get all patterns to try
        patterns = identifier_config.get('patterns', []) + identifier_config.get('user_patterns', [])
        
        if not patterns:
            # Fallback to natural sort if no patterns
            episode_urls.sort(key=self._natural_sort_key)
            return episode_urls
        
        # Extract identifiers and create sorting tuples
        episodes_with_identifiers = []
        unmatched_episodes = []
        
        for url in episode_urls:
            # Extract filename from URL
            filename = url.split('/')[-1]
            identifier_match = None
            
            # Try each pattern
            for pattern in patterns:
                matches = re.findall(pattern, filename, re.IGNORECASE)
                if matches:
                    # Use first match as identifier
                    identifier_match = matches[0]
                    break
            
            if identifier_match:
                # Extract numeric values for sorting
                sort_key = self._extract_sort_key_from_identifier(identifier_match)
                episodes_with_identifiers.append((sort_key, url))
            else:
                unmatched_episodes.append(url)
        
        # Sort matched episodes by identifier
        episodes_with_identifiers.sort(key=lambda x: x[0])
        sorted_matched = [url for _, url in episodes_with_identifiers]
        
        # Sort unmatched episodes naturally and append
        unmatched_episodes.sort(key=self._natural_sort_key)
        
        # Return matched episodes first, then unmatched
        return sorted_matched + unmatched_episodes
        
    def _extract_sort_key_from_identifier(self, identifier: str) -> Tuple:
        """
        Extract sorting key from episode identifier
        Args:
            identifier: Episode identifier string
        Returns:
            Tuple for sorting (season, episode, extra_numbers)
        """
        # Extract all numbers from identifier
        numbers = re.findall(r'\d+', identifier)
        
        if not numbers:
            return (0, 0, 0)
        
        # Convert to integers
        nums = [int(n) for n in numbers]
        
        # Determine sorting pattern based on identifier format
        if 'S' in identifier.upper() and 'E' in identifier.upper():
            # Season/Episode format: S01E02 -> (1, 2, 0)
            if len(nums) >= 2:
                return (nums[0], nums[1], nums[2] if len(nums) > 2 else 0)
            else:
                return (0, nums[0] if nums else 0, 0)
        elif 'x' in identifier.lower():
            # Season x Episode format: 1x02 -> (1, 2, 0)
            if len(nums) >= 2:
                return (nums[0], nums[1], nums[2] if len(nums) > 2 else 0)
            else:
                return (0, nums[0] if nums else 0, 0)
        else:
            # Episode only format: E02, EP02, 02 -> (0, 2, 0)
            return (0, nums[0] if nums else 0, nums[1] if len(nums) > 1 else 0)
    def _natural_sort_key(self, text: str) -> List:
        """
        Generate a key for natural sorting (handles numbers in strings)
        Args:
            text: Text to generate sort key for
        Returns:
            Sort key
        """
        def tryint(s):
            try:
                return int(s)
            except ValueError:
                return s
        return [tryint(c) for c in re.split(r'(\d+)', text)]
    def update_episode_urls(self, config: Dict[str, Any], season_identifier: Optional[str],
                          force_refresh: bool = False) -> Tuple[List[str], bool]:
        """
        Update episode URLs for a series/content group
        Args:
            config: Series configuration
            season_identifier: Season identifier (e.g., 'season_1', 'ova_1') or group number for old format
            force_refresh: Force refresh even if URLs exist
        Returns:
            Tuple of (episode_urls, was_updated)
        """
        print(f"[DEBUG SERIES_MANAGER] update_episode_urls called with season_identifier: {season_identifier}")
        
        # Get current data
        if self._has_grouping(config) and season_identifier is not None:
            content_groups = config.get('content_groups', config.get('seasons', {}))
            group_data = None
            
            print(f"[DEBUG SERIES_MANAGER] Content groups type: {type(content_groups)}")
            print(f"[DEBUG SERIES_MANAGER] Looking for season_identifier: {season_identifier}")
            
            # Handle both new array-based and old key-based structures
            if isinstance(content_groups, list):
                # New array-based structure - find group by season identifier
                if isinstance(season_identifier, str) and '_' in season_identifier:
                    # Parse season_identifier like 'season_1', 'ova_1'
                    group_type, group_number_str = season_identifier.split('_', 1)
                    try:
                        group_number = int(group_number_str)
                        print(f"[DEBUG SERIES_MANAGER] Parsed: type='{group_type}', number={group_number}")
                        
                        for i, group in enumerate(content_groups):
                            print(f"[DEBUG SERIES_MANAGER] Checking group {i}: type='{group.get('type')}', number={group.get('number')}")
                            if group.get('type') == group_type and group.get('number') == group_number:
                                group_data = group
                                print(f"[DEBUG SERIES_MANAGER] Found matching group at index {i}")
                                break
                    except ValueError:
                        print(f"[DEBUG SERIES_MANAGER] ValueError parsing group_number from {group_number_str}")
                
                # Fallback: try as group number (for backward compatibility)
                if not group_data:
                    print(f"[DEBUG SERIES_MANAGER] No match found, trying fallback...")
                    try:
                        group_number = int(season_identifier)
                        for group in content_groups:
                            if group.get('number') == group_number:
                                group_data = group
                                print(f"[DEBUG SERIES_MANAGER] Found group by number fallback: {group.get('type')} {group.get('number')}")
                                break
                    except (ValueError, TypeError):
                        print(f"[DEBUG SERIES_MANAGER] Fallback failed")
                        
                if not group_data:
                    print(f"[DEBUG SERIES_MANAGER] ERROR: No group found for '{season_identifier}'")
                    raise ValueError(f"Content group '{season_identifier}' not found in series configuration")
            elif isinstance(content_groups, dict):
                # Old key-based structure - access by group key
                group_key = str(season_identifier)
                if group_key in content_groups:
                    group_data = content_groups[group_key]
                else:
                    raise ValueError(f"Content group '{group_key}' not found in series configuration")
            
            base_url = group_data.get('base_url', group_data.get('url', ''))  # Backward compatibility
            current_episodes = group_data.get('episodes', [])
            extensions = group_data.get('file_extensions', [])
            # Get group-specific episode identifier config
            episode_identifier_config = group_data.get('episode_identifiers', {})
        else:
            base_url = config.get('base_url', config.get('url', ''))  # Backward compatibility
            current_episodes = config.get('episodes', [])
            extensions = config.get('file_extensions', self.default_extensions)
            # Get global episode identifier config for non-grouped series
            episode_identifier_config = config.get('episode_identifiers', {})
        
        # Check if update is needed
        if current_episodes and not force_refresh:
            return [ep.get('url', '') for ep in current_episodes], False
        
        # Discover episodes
        episode_urls = self.discover_episodes(base_url, extensions, episode_identifier_config)
        
        # Convert URLs to episode objects with numbers, path, and url
        episodes = []
        for i, episode_url in enumerate(episode_urls, 1):
            # Extract relative path from full URL
            if episode_url.startswith(base_url):
                relative_path = episode_url[len(base_url):].lstrip('/')
            else:
                # Fallback: use filename as path
                relative_path = episode_url.split('/')[-1]
            
            episodes.append({
                'number': i,
                'path': relative_path,
                'url': episode_url
            })
        
        # Update config
        if self._has_grouping(config) and group_number is not None:
            content_groups = config.get('content_groups', config.get('seasons', {}))
            
            # Handle both new array-based and old key-based structures
            if isinstance(content_groups, list):
                # New array-based structure - find and update group by number
                for group in content_groups:
                    if group.get('number') == group_number:
                        group['episodes'] = episodes
                        break
            elif isinstance(content_groups, dict):
                # Old key-based structure - update by group key
                group_key = str(group_number)
                if group_key in content_groups:
                    content_groups[group_key]['episodes'] = episodes
        else:
            config['episodes'] = episodes
        
        return episode_urls, True
    def get_episode_urls(self, config: Dict[str, Any], group_number: Optional[int]) -> List[str]:
        """
        Get episode URLs for a series/content group (compatible with both old and new formats)
        Args:
            config: Series configuration
            group_number: Content group number (None if no groups)
        Returns:
            List of episode URLs
        """
        if self._has_grouping(config) and group_number is not None:
            content_groups = config.get('content_groups', config.get('seasons', {}))
            group_data = None
            
            # Handle both new array-based and old key-based structures
            if isinstance(content_groups, list):
                # New array-based structure - find group by number
                for group in content_groups:
                    if group.get('number') == group_number:
                        group_data = group
                        break
            elif isinstance(content_groups, dict):
                # Old key-based structure - access by group key
                group_key = str(group_number)
                if group_key in content_groups:
                    group_data = content_groups[group_key]
            
            if group_data:
                # Check for new format (episodes array) - prioritize this
                if 'episodes' in group_data:
                    episodes = group_data['episodes']
                    return [ep.get('url', '') for ep in episodes if ep.get('url')]
                # Fallback to old format (episode_urls)
                else:
                    return group_data.get('episode_urls', [])
            else:
                return []
        else:
            # Check for new format (episodes array) - prioritize this
            if 'episodes' in config:
                episodes = config['episodes']
                return [ep.get('url', '') for ep in episodes if ep.get('url')]
            # Fallback to old format (episode_urls)
            else:
                return config.get('episode_urls', [])
    def get_media_settings(self, config: Dict[str, Any], group_key: Optional[str]) -> Dict[str, Any]:
        """
        Get media settings for a series/content group (compatible with both old and new formats)
        Args:
            config: Series configuration
            group_key: Content group key (None if no groups)
        Returns:
            Media settings dictionary
        """
        if self._has_grouping(config) and group_key:
            # Try new content_groups structure first, fallback to seasons for backward compatibility
            if 'content_groups' in config and group_key in config['content_groups']:
                group_data = config['content_groups'][group_key]
            elif 'seasons' in config and group_key in config['seasons']:
                group_data = config['seasons'][group_key]
            else:
                return {}
            
            return group_data.get('media_settings', {})
        else:
            return config.get('media_settings', {})
    def validate_series_code(self, series_code: str) -> bool:
        """
        Validate series code format
        Args:
            series_code: Series code to validate
        Returns:
            True if valid
        """
        if not series_code or not series_code.strip():
            return False
        # Allow alphanumeric characters, hyphens, and underscores
        return re.match(r'^[a-zA-Z0-9_-]+$', series_code.strip()) is not None
    def validate_url(self, url: str) -> bool:
        """
        Validate URL format
        Args:
            url: URL to validate
        Returns:
            True if valid
        """
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False
