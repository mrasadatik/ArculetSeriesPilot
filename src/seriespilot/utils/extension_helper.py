"""
Extension Helper Module - Manages file extensions and MIME types
"""
import requests
import json
import re
from typing import Dict, List, Tuple
from pathlib import Path
from datetime import datetime

class ExtensionHelper:
    """Manages file extensions and MIME types for media files"""
    
    def __init__(self, data_dir: str = "resources/data"):
        """
        Initialize Extension Helper
        Args:
            data_dir: Directory to store extension data
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.extensions_file = self.data_dir / "media_extensions.json"
        self.mime_types_url = "https://svn.apache.org/repos/asf/httpd/httpd/trunk/docs/conf/mime.types"
        self.extensions_data = self._load_or_create_extensions()
    
    def _load_or_create_extensions(self) -> Dict:
        """Load existing extensions data or create new one"""
        if self.extensions_file.exists():
            try:
                with open(self.extensions_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Check if data is valid and not just empty arrays
                    if self._is_valid_extensions_data(data):
                        return data
                    else:
                        print("[INFO] Existing extensions file has empty data, regenerating...")
            except Exception as e:
                print(f"[WARNING] Failed to load existing extensions: {e}")
        
        # Create new extensions data
        return self._scrape_and_create_extensions()
    
    def _is_valid_extensions_data(self, data: Dict) -> bool:
        """Check if extensions data is valid and contains actual extensions"""
        if not isinstance(data, dict) or "video" not in data or "audio" not in data:
            return False
        
        # Check if video and audio sections have extensions
        video_has_extensions = any(
            isinstance(exts, list) and len(exts) > 0 
            for exts in data["video"].values()
        )
        audio_has_extensions = any(
            isinstance(exts, list) and len(exts) > 0 
            for exts in data["audio"].values()
        )
        
        return video_has_extensions and audio_has_extensions
    
    def _scrape_and_create_extensions(self) -> Dict:
        """Scrape MIME types and create extensions database"""
        try:
            print("[INFO] Downloading MIME types database...")
            response = requests.get(self.mime_types_url, timeout=30)
            response.raise_for_status()
            
            extensions_data = {
                "video": {},
                "audio": {},
                "last_updated": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            lines = response.text.split('\n')
            
            for line in lines:
                line = line.strip()
                
                # Skip comments and empty lines
                if not line or line.startswith('#'):
                    continue
                
                # Match lines with MIME types and extensions
                # Apache format: mime/type    ext1 ext2 ext3
                if any(char in line for char in ['\t', '  ']):  # Tab or multiple spaces
                    # Split on whitespace and take first as mime type, rest as extensions
                    parts = line.split()
                    if len(parts) >= 2:
                        mime_type = parts[0].strip()
                        extensions = [ext.strip() for ext in parts[1:] if ext.strip()]
                        
                        # Process video types
                        if mime_type.startswith('video/'):
                            extensions_data["video"][mime_type] = extensions
                        
                        # Process audio types
                        elif mime_type.startswith('audio/'):
                            extensions_data["audio"][mime_type] = extensions
            
            # Only save if we have valid data
            if self._is_valid_extensions_data(extensions_data):
                with open(self.extensions_file, 'w', encoding='utf-8') as f:
                    json.dump(extensions_data, f, indent=2)
                
                print(f"[SUCCESS] Extensions database created with {len(extensions_data['video'])} video and {len(extensions_data['audio'])} audio types.")
                return extensions_data
            else:
                print("[WARNING] Downloaded MIME data appears to be invalid, using fallback.")
                return self._get_fallback_extensions()
            
        except Exception as e:
            print(f"[WARNING] Failed to download MIME types: {e}")
            return self._get_fallback_extensions()
    
    def _get_fallback_extensions(self) -> Dict:
        """Fallback extensions if scraping fails"""
        return {
            "video": {
                "video/3gpp": ["3gp"],
                "video/3gpp2": ["3g2"],
                "video/h261": ["h261"],
                "video/h263": ["h263"],
                "video/h264": ["h264"],
                "video/jpeg": ["jpgv"],
                "video/jpm": ["jpm", "jpgm"],
                "video/mj2": ["mj2", "mjp2"],
                "video/mp2t": ["ts", "m2t", "m2ts", "mts"],
                "video/mp4": ["mp4", "mp4v", "mpg4"],
                "video/mpeg": ["mpeg", "mpg", "mpe", "m1v", "m2v"],
                "video/ogg": ["ogv"],
                "video/quicktime": ["qt", "mov"],
                "video/vnd.dece.hd": ["uvh", "uvvh"],
                "video/vnd.dece.mobile": ["uvm", "uvvm"],
                "video/vnd.dece.pd": ["uvp", "uvvp"],
                "video/vnd.dece.sd": ["uvs", "uvvs"],
                "video/vnd.dece.video": ["uvv", "uvvv"],
                "video/vnd.dvb.file": ["dvb"],
                "video/vnd.fvt": ["fvt"],
                "video/vnd.mpegurl": ["mxu", "m4u"],
                "video/vnd.ms-playready.media.pyv": ["pyv"],
                "video/vnd.uvvu.mp4": ["uvu", "uvvu"],
                "video/vnd.vivo": ["viv"],
                "video/webm": ["webm"],
                "video/x-f4v": ["f4v"],
                "video/x-fli": ["fli"],
                "video/x-flv": ["flv"],
                "video/x-m4v": ["m4v"],
                "video/x-matroska": ["mkv", "mk3d", "mks"],
                "video/x-mng": ["mng"],
                "video/x-ms-asf": ["asf", "asx"],
                "video/x-ms-vob": ["vob"],
                "video/x-ms-wm": ["wm"],
                "video/x-ms-wmv": ["wmv"],
                "video/x-ms-wmx": ["wmx"],
                "video/x-ms-wvx": ["wvx"],
                "video/x-msvideo": ["avi"],
                "video/x-sgi-movie": ["movie"],
                "video/x-smv": ["smv"]
            },
            "audio": {
                "audio/adpcm": ["adp"],
                "audio/basic": ["au", "snd"],
                "audio/midi": ["mid", "midi", "kar", "rmi"],
                "audio/mp4": ["m4a", "mp4a"],
                "audio/mpeg": ["mpga", "mp2", "mp2a", "mp3", "m2a", "m3a"],
                "audio/ogg": ["oga", "ogg", "spx", "opus"],
                "audio/s3m": ["s3m"],
                "audio/silk": ["sil"],
                "audio/vnd.dece.audio": ["uva", "uvva"],
                "audio/vnd.digital-winds": ["eol"],
                "audio/vnd.dra": ["dra"],
                "audio/vnd.dts": ["dts"],
                "audio/vnd.dts.hd": ["dtshd"],
                "audio/vnd.lucent.voice": ["lvp"],
                "audio/vnd.ms-playready.media.pya": ["pya"],
                "audio/vnd.nuera.ecelp4800": ["ecelp4800"],
                "audio/vnd.nuera.ecelp7470": ["ecelp7470"],
                "audio/vnd.nuera.ecelp9600": ["ecelp9600"],
                "audio/vnd.rip": ["rip"],
                "audio/webm": ["weba"],
                "audio/x-aac": ["aac"],
                "audio/x-aiff": ["aif", "aiff", "aifc"],
                "audio/x-caf": ["caf"],
                "audio/x-flac": ["flac"],
                "audio/x-matroska": ["mka"],
                "audio/x-mpegurl": ["m3u"],
                "audio/x-ms-wax": ["wax"],
                "audio/x-ms-wma": ["wma"],
                "audio/x-pn-realaudio": ["ram", "ra"],
                "audio/x-pn-realaudio-plugin": ["rmp"],
                "audio/x-wav": ["wav"],
                "audio/xm": ["xm"]
            },
            "last_updated": "fallback"
        }
    
    def scan_url_for_media(self, url: str) -> Tuple[List[Tuple[str, str, int]], int]:
        """
        Scan URL for media files and return extension statistics
        Args:
            url: URL to scan
        Returns:
            Tuple of (media_list, total_count) where media_list contains (extension, mime_type, count)
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            content = response.text
            media_stats = {}
            
            # Get all possible extensions
            all_extensions = set()
            for media_type in ["video", "audio"]:
                for mime_type, exts in self.extensions_data[media_type].items():
                    all_extensions.update(exts)
            
            # Find unique media URLs - look for full URLs in href attributes and similar patterns
            unique_media_urls = set()
            
            for ext in all_extensions:
                # Pattern to find complete URLs with this extension
                # Look for href="...", src="...", or standalone URLs
                patterns = [
                    rf'href=["\']([^"\']*\.{re.escape(ext)}(?:\?[^"\']*)?)["\']',  # href attributes
                    rf'src=["\']([^"\']*\.{re.escape(ext)}(?:\?[^"\']*)?)["\']',   # src attributes
                ]
                
                for pattern in patterns:
                    matches = re.findall(pattern, content, re.IGNORECASE)
                    for match in matches:
                        # Clean up the URL and add to unique set
                        clean_url = match.strip()
                        if clean_url:
                            # Extract the actual file extension from the end of the URL
                            url_path = clean_url.split('?')[0].split('#')[0]
                            if '.' in url_path:
                                actual_ext = url_path.split('.')[-1].lower()
                                # Check if this URL has the extension we're looking for
                                if actual_ext == ext.lower():
                                    unique_media_urls.add(clean_url)
            
            # Count extensions from unique URLs
            for unique_url in unique_media_urls:
                # Extract the actual file extension from the end of the URL
                # Remove query parameters first
                url_path = unique_url.split('?')[0].split('#')[0]
                
                # Get the file extension (everything after the last dot)
                if '.' in url_path:
                    actual_ext = url_path.split('.')[-1].lower()
                    
                    # Check if this extension is in our known extensions
                    for ext in all_extensions:
                        if actual_ext == ext.lower():
                            mime_type = self._get_mime_type_for_extension(ext)
                            if ext not in media_stats:
                                media_stats[ext] = (mime_type, 0)
                            media_stats[ext] = (media_stats[ext][0], media_stats[ext][1] + 1)
                            break  # Only count each URL once per extension
            
            # Convert to sorted list
            media_list = []
            for ext, (mime_type, count) in media_stats.items():
                media_list.append((ext, mime_type, count))
            
            # Sort by count (descending) then by extension
            media_list.sort(key=lambda x: (-x[2], x[0]))
            
            total_count = sum(count for _, _, count in media_list)
            return media_list, total_count
            
        except Exception as e:
            print(f"[WARNING] Failed to scan URL for media: {e}")
            return [], 0
    
    def _get_mime_type_for_extension(self, ext: str) -> str:
        """Get MIME type for a given extension"""
        for media_type in ["video", "audio"]:
            for mime_type, exts in self.extensions_data[media_type].items():
                if ext.lower() in [e.lower() for e in exts]:
                    return mime_type
        return "unknown"
    
    def get_media_type_info(self, ext: str) -> Tuple[str, str]:
        """
        Get media type and MIME type for extension
        Args:
            ext: File extension
        Returns:
            Tuple of (media_type, mime_type) - media_type is 'video' or 'audio'
        """
        for media_type in ["video", "audio"]:
            for mime_type, exts in self.extensions_data[media_type].items():
                if ext.lower() in [e.lower() for e in exts]:
                    return media_type, mime_type
        return "unknown", "unknown"
