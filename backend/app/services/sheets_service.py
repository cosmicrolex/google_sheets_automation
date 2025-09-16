"""
Google Sheets service 
Handles all Google Sheets operations with retry logic and rate limiting.

API surface:
- SheetsService(): Reads credentials from GOOGLE_CREDS_JSON env var or ~/.config/jobyaari/google_sheets.json or settings.google_sheets_credentials_path
- upsert_items(items: List[Dict]) -> None: Append new rows; avoid duplicates by normalized keyword
- read_pending_rows() -> List[Dict]: Return rows with status == 'pending' including row_id, keyword, status
- update_rows_with_classification(results: List[Dict]) -> None: Update status/category/confidence/reason/source_url
- get_rows_by_id(row_ids: List[int]) -> List[Dict]
- save_generated_content(row_id: int, content: Dict) -> Dict[str, str]: Upload to Drive via DriveService and write links

Includes retry with exponential backoff for Google API 429/5xx and simple rate limiting.
"""

import json
import os
import time
import logging
from typing import List, Dict, Optional, Any
from datetime import datetime
from pathlib import Path
import re

try:
    from google.oauth2.service_account import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from google.auth.exceptions import GoogleAuthError
except ImportError:  # pragma: no cover - environment without google client
    Credentials = None
    build = None
    HttpError = Exception
    GoogleAuthError = Exception

# Lazy/guarded settings import to allow running in minimal test envs
try:  # pragma: no cover - exercised implicitly in runtime
    from config import settings  # type: ignore
except Exception:
    class _Settings:
        google_sheets_credentials_path: str = "credentials/google_sheets.json"
        google_sheets_id: str = ""
    settings = _Settings()  # type: ignore

logger = logging.getLogger(__name__)


def _normalize_keyword(s: str) -> str:
    if not s:
        return ""
    s = s.strip().lower()
    # Replace any non-alphanumeric with space, then collapse spaces
    s = re.sub(r"[^a-z0-9]+", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


class SheetsService:
    """Service for interacting with Google Sheets API with retries and rate limiting"""

    # Column mapping for TrendsTracking sheet (1-based columns for readability)
    # A Keyword | B Timestamp | C Growth | D SearchVolume | E SourceURL | F Region |
    # G Status  | H Category  | I Confidence | J ContentLinks | K (reserved) | L Reason
    SHEET_RANGE_ALL = 'TrendsTracking!A:L'

    def __init__(self, service_override=None):
        self.service = service_override or self._initialize_service()
        self.spreadsheet_id = getattr(settings, 'google_sheets_id', None) or ''
        # rate-limit state
        self._min_delay = 0.8
        self._last_call = 0.0

    def _initialize_service(self):
        """Initialize Google Sheets API service using env, config path, or ~/.config fallback"""
        if build is None or Credentials is None:
            logger.warning("google-api-python-client not installed; SheetsService will operate in stub mode")
            return None

        try:
            creds = self._load_credentials()
            return build('sheets', 'v4', credentials=creds)
        except Exception as e:  # broad but logs
            logger.error(f"Failed to initialize Sheets service: {e}")
            return None

    def _load_credentials(self):
        """Load service account credentials from env or file."""
        env_json = os.getenv('GOOGLE_CREDS_JSON')
        scopes = ['https://www.googleapis.com/auth/spreadsheets']

        if Credentials is None:
            raise RuntimeError("Google client not available")

        if env_json:
            try:
                # If env contains JSON string
                if env_json.strip().startswith('{'):
                    info = json.loads(env_json)
                    return Credentials.from_service_account_info(info, scopes=scopes)
                # Else treat as path
                p = Path(env_json).expanduser()
                if p.exists():
                    return Credentials.from_service_account_file(str(p), scopes=scopes)
            except Exception as e:
                logger.warning(f"Failed to load credentials from GOOGLE_CREDS_JSON: {e}")

        # Try settings path
        path = Path(getattr(settings, 'google_sheets_credentials_path', 'credentials/google_sheets.json')).expanduser()
        if path.exists():
            return Credentials.from_service_account_file(str(path), scopes=scopes)

        # Fallback to ~/.config/jobyaari/google_sheets.json
        fallback = Path.home() / '.config' / 'jobyaari' / 'google_sheets.json'
        if fallback.exists():
            return Credentials.from_service_account_file(str(fallback), scopes=scopes)

        raise FileNotFoundError("Google Sheets credentials not found via env or default paths")

    # ---------- Helpers ----------
    def _rate_limit(self):
        now = time.time()
        gap = now - self._last_call
        if gap < self._min_delay:
            time.sleep(self._min_delay - gap)
        self._last_call = time.time()

    def _retry(self, func, *, attempts=4, base=0.8, factor=2.0):
        last_exc = None
        for i in range(attempts):
            try:
                self._rate_limit()
                return func()
            except HttpError as e:  # type: ignore
                code = getattr(e, 'status_code', None) or getattr(e, 'resp', {}).status if hasattr(getattr(e, 'resp', {}), 'status') else None
                # retry on 429/5xx
                if code in (429, 500, 502, 503, 504):
                    delay = base * (factor ** i) + (0.1 * i)
                    logger.warning(f"Sheets API error {code}, retrying in {delay:.2f}s...")
                    time.sleep(delay)
                    last_exc = e
                    continue
                raise
            except Exception as e:
                last_exc = e
                delay = base * (factor ** i) + (0.1 * i)
                logger.warning(f"Error calling Sheets API: {e}; retrying in {delay:.2f}s...")
                time.sleep(delay)
        if last_exc:
            raise last_exc

    
    def create_spreadsheet(self, title: str) -> Optional[str]:
        """Create a new spreadsheet"""
        if not self.service:
            return None
        
        try:
            body = {
                'properties': {
                    'title': title
                }
            }
            
            result = self.service.spreadsheets().create(body=body).execute()
            return result.get('spreadsheetId')
            
        except Exception as e:
            print(f"Error creating spreadsheet: {e}")
            return None
    
    def append_data(self, 
                   spreadsheet_id: str, 
                   range_name: str, 
                   values: List[List[Any]]) -> bool:
        """Append data to a spreadsheet"""
        if not self.service:
            return False
        
        def _call():
            body = {'values': values}
            return self.service.spreadsheets().values().append(
                spreadsheetId=spreadsheet_id,
                range=range_name,
                valueInputOption='RAW',
                body=body
            ).execute()

        try:
            self._retry(_call)
            return True
        except Exception as e:
            logger.error(f"Error appending data to sheet: {e}")
            return False
    
    def update_data(self, 
                   spreadsheet_id: str, 
                   range_name: str, 
                   values: List[List[Any]]) -> bool:
        """Update data in a spreadsheet"""
        if not self.service:
            return False
        
        def _call():
            body = {'values': values}
            return self.service.spreadsheets().values().update(
                spreadsheetId=spreadsheet_id,
                range=range_name,
                valueInputOption='RAW',
                body=body
            ).execute()

        try:
            self._retry(_call)
            return True
        except Exception as e:
            logger.error(f"Error updating sheet data: {e}")
            return False
    
    def read_data(self, 
                 spreadsheet_id: str, 
                 range_name: str) -> List[List[Any]]:
        """Read data from a spreadsheet"""
        if not self.service:
            return []

        def _call():
            return self.service.spreadsheets().values().get(
                spreadsheetId=spreadsheet_id,
                range=range_name
            ).execute()

        try:
            result = self._retry(_call)
            return result.get('values', []) if result else []
        except Exception as e:
            logger.error(f"Error reading sheet data: {e}")
            return []
    
    def log_trends_data(self, trends_data: List[Dict]) -> bool:
        """Log Google Trends data to a dedicated sheet"""
        # This would be configured with a specific spreadsheet ID
        spreadsheet_id = "your_trends_spreadsheet_id"
        
        # Convert trends data to rows
        rows = []
        for trend in trends_data:
            row = [
                trend.get('keyword', ''),
                trend.get('growth', 0),
                trend.get('search_volume', 0),
                trend.get('timestamp', ''),
                trend.get('source', '')
            ]
            rows.append(row)
        
        return self.append_data(spreadsheet_id, 'TrendsData!A:E', rows)
    
    def log_content_generation(self, content_data: List[Dict]) -> bool:
        """Log generated content to a dedicated sheet"""
        spreadsheet_id = "your_content_spreadsheet_id"
        
        rows = []
        for content in content_data:
            row = [
                content.get('title', ''),
                content.get('content', ''),
                content.get('category', ''),
                content.get('platform', ''),
                content.get('status', ''),
                content.get('timestamp', '')
            ]
            rows.append(row)
        
        return self.append_data(spreadsheet_id, 'ContentLog!A:F', rows)
    
    def upsert_items(self, items: List[Dict]) -> None:
        """Append new items to the tracking sheet, avoiding duplicates by normalized keyword."""
        if not self.service:
            logger.warning("Google Sheets service not initialized; upsert_items no-op")
            return

        # Read existing keywords (column A)
        existing = self.read_data(self.spreadsheet_id, 'TrendsTracking!A:A')
        existing_norm = {_normalize_keyword(r[0]) for r in existing[1:] if r and r[0]}

        new_rows: List[List[Any]] = []
        for item in items:
            kw = item.get('keyword', '')
            if not kw:
                continue
            norm = _normalize_keyword(kw)
            if norm in existing_norm:
                continue

            timestamp = item.get('timestamp') or datetime.now().isoformat()
            source_url = item.get('source_url', '')
            region = item.get('region', 'IN')

            # Prepare row aligned with A:L mapping
            row = [
                kw,                     # A Keyword
                timestamp,              # B Timestamp
                item.get('growth', ''), # C Growth (optional)
                item.get('search_volume', ''), # D Search Volume (optional)
                source_url,             # E Source URL
                region,                 # F Region
                'pending',              # G Status
                '',                     # H Category
                '',                     # I Confidence
                '',                     # J Content Links
                '',                     # K reserved
                ''                      # L Reason
            ]
            new_rows.append(row)
            existing_norm.add(norm)

        if new_rows:
            self.append_data(self.spreadsheet_id, self.SHEET_RANGE_ALL, new_rows)
    
    def read_pending_rows(self) -> List[Dict]:
        """Return rows with status == 'pending' including row_id, keyword, status."""
        if not self.service:
            return []
        try:
            values = self.read_data(self.spreadsheet_id, self.SHEET_RANGE_ALL)
            pending: List[Dict] = []
            for i, row in enumerate(values[1:], start=2):  # skip header
                status = (row[6].strip().lower() if len(row) > 6 and row[6] else '')
                if status == 'pending':
                    pending.append({
                        'row_id': i,
                        'keyword': row[0] if len(row) > 0 else '',
                        'status': status
                    })
            return pending
        except Exception as e:
            logger.error(f"Error reading pending rows: {e}")
            return []
    
    def get_rows_by_id(self, row_ids: List[int]) -> List[Dict]:
        """Get specific rows by their sheet row numbers."""
        if not self.service:
            return []
        try:
            values = self.read_data(self.spreadsheet_id, self.SHEET_RANGE_ALL)
            out: List[Dict] = []
            for rid in row_ids:
                if rid <= 0 or rid > len(values):
                    continue
                row = values[rid - 1]
                out.append({
                    'row_id': rid,
                    'keyword': row[0] if len(row) > 0 else '',
                    'status': row[6] if len(row) > 6 else '',
                    'category': row[7] if len(row) > 7 else '',
                    'confidence': float(row[8]) if len(row) > 8 and str(row[8]).replace('.', '', 1).isdigit() else 0.0,
                    'source_url': row[4] if len(row) > 4 else ''
                })
            return out
        except Exception as e:
            logger.error(f"Error getting rows by ID: {e}")
            return []
    
    def get_high_priority_rows(self, limit: int = 10) -> List[Dict]:
        """Get categorized rows with high confidence and no content links yet."""
        if not self.service:
            return []
        try:
            values = self.read_data(self.spreadsheet_id, self.SHEET_RANGE_ALL)
            out: List[Dict] = []
            for i, row in enumerate(values[1:], start=2):
                category = row[7] if len(row) > 7 else ''
                confidence = float(row[8]) if len(row) > 8 and str(row[8]).replace('.', '', 1).isdigit() else 0.0
                content_links = row[9] if len(row) > 9 else ''
                if category and confidence >= 0.7 and not content_links:
                    out.append({
                        'row_id': i,
                        'keyword': row[0] if len(row) > 0 else '',
                        'category': category,
                        'confidence': confidence,
                        'timestamp': row[1] if len(row) > 1 else ''
                    })
                    if len(out) >= limit:
                        break
            return out
        except Exception as e:
            logger.error(f"Error getting high priority rows: {e}")
            return []
    
    def update_rows_with_classification(self, results: List[Dict]) -> None:
        """Update rows with classification: status/category/confidence/reason/source_url."""
        if not self.service or not results:
            return
        data = []
        for res in results:
            row_id = res.get('row_id')
            if not row_id:
                continue
            # Update G:I
            data.append({'range': f'TrendsTracking!G{row_id}:I{row_id}',
                        'values': [[
                            'categorized',
                            res.get('category', ''),
                            str(res.get('confidence', ''))
                        ]]})
            # Update E source_url if provided
            if res.get('source_url'):
                data.append({'range': f'TrendsTracking!E{row_id}:E{row_id}',
                            'values': [[res['source_url']]]})
            # Update L reason if provided
            if res.get('reason'):
                data.append({'range': f'TrendsTracking!L{row_id}:L{row_id}',
                            'values': [[res['reason']]]})

        if not data:
            return

        def _call():
            body = {'valueInputOption': 'RAW', 'data': data}
            return self.service.spreadsheets().values().batchUpdate(
                spreadsheetId=self.spreadsheet_id,
                body=body
            ).execute()

        self._retry(_call)
    
    def save_generated_content(self, row_id: int, content: Dict) -> Dict[str, str]:
        """Upload text payloads to Drive and store public links in column J for the row."""
        try:
            from services.drive_service import DriveService  # local import to avoid cycles
            drive_service = DriveService()
            links: Dict[str, str] = {}
            for platform, payload in content.items():
                if platform == 'metadata':
                    continue
                text = []
                text.append(f"Platform: {platform}")
                if isinstance(payload, dict):
                    if payload.get('content'):
                        text.append(f"Content: {payload['content']}")
                    if payload.get('hashtags'):
                        text.append("Hashtags: " + ' '.join('#' + h for h in payload['hashtags']))
                    if payload.get('generated_at'):
                        text.append(f"Generated at: {payload['generated_at']}")
                else:
                    text.append(str(payload))

                filename = f"content_row_{row_id}_{platform}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
                file_id = drive_service.upload_file('\n\n'.join(text), filename, 'text/plain')
                if file_id:
                    links[platform] = f"https://drive.google.com/file/d/{file_id}/view"

            if links and self.service:
                self.update_data(self.spreadsheet_id, f'TrendsTracking!J{row_id}:J{row_id}', [[json.dumps(links)]])
            return links
        except Exception as e:
            logger.error(f"Error saving generated content: {e}")
            return {}