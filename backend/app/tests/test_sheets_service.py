import json
import types
from typing import List, Dict

from services.sheets_service import SheetsService, _normalize_keyword


class FakeValues:
    def __init__(self, store):
        self.store = store

    def append(self, spreadsheetId, range, valueInputOption, body):
        values: List[List[str]] = body['values']
        # Assume 'TrendsTracking!A:L' always
        self.store.extend(values)
        return types.SimpleNamespace(execute=lambda: {"updates": {"updatedRows": len(values)}})

    def update(self, spreadsheetId, range, valueInputOption, body):
        # range like 'TrendsTracking!G{row}:I{row}' or single cell ranges
        # We'll parse the row number(s) and update store accordingly
        def exec_update():
            values = body['values'][0]
            # Extract row number
            import re
            m = re.search(r'!(?:[A-Z]+)(\d+):', range)
            if not m:
                # Single cell like E{row}:E{row} or E{row}
                m = re.search(r'!(?:[A-Z]+)(\d+)', range)
            row = int(m.group(1)) if m else None
            if row is None:
                return {}
            # store does not include header; header is row 1 in sheet
            idx = row - 2
            # Ensure row exists
            while len(self.store) <= idx:
                self.store.append([""] * 12)
            # Determine column start by first letter in range
            col_letter = range.split('!')[1].split(':')[0][0]
            col_map = {c: i for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ", start=1)}
            start = col_map[col_letter] - 1
            for i, v in enumerate(values):
                while len(self.store[idx]) <= start + i:
                    self.store[idx].append("")
                self.store[idx][start + i] = v
            return {"updated": True}
        return types.SimpleNamespace(execute=exec_update)

    def batchUpdate(self, spreadsheetId, body):
        def exec_batch():
            for item in body['data']:
                self.update(spreadsheetId, item['range'], 'RAW', {"values": item['values']}).execute()
            return {"updated": True}
        return types.SimpleNamespace(execute=exec_batch)

    def get(self, spreadsheetId, range):
        def exec_get():
            # Return header + store
            header = [[
                'Keyword','Timestamp','Growth','SearchVolume','SourceURL','Region',
                'Status','Category','Confidence','ContentLinks','Reserved','Reason']]
            return {"values": header + self.store}
        return types.SimpleNamespace(execute=exec_get)


class FakeSheetsService:
    def __init__(self, backend_store: List[List[str]]):
        self.backend_store = backend_store

    def values(self):
        return FakeValues(self.backend_store)


class FakeGoogleSheetsClient:
    def __init__(self):
        # store represents rows after header
        self._store: List[List[str]] = []
        self._values = FakeValues(self._store)

    def spreadsheets(self):
        return types.SimpleNamespace(values=lambda: self._values)


def make_service_with_fake():
    fake_client = FakeGoogleSheetsClient()
    svc = SheetsService(service_override=fake_client)
    # ensure spreadsheet id
    svc.spreadsheet_id = 'sheet-1'
    return svc, fake_client


def test_normalize_keyword():
    assert _normalize_keyword('  Data-Science  ') == 'data science'
    assert _normalize_keyword('Data@Science!!') == 'data science'


def test_upsert_items_deduplication():
    svc, client = make_service_with_fake()
    # Seed with one existing row (as if already in sheet)
    # Note: Fake get() prepends header; store holds only data rows
    client._store.append([
        'python developer jobs','2025-09-14T00:00:00','', '', 'https://example.com','IN','pending','','','','',''
    ])

    items = [
        {"keyword": "Python Developer Jobs", "source_url": "https://a", "region": "IN"},  # dup (normalized)
        {"keyword": "data science careers", "source_url": "https://b", "region": "IN"},  # new
        {"keyword": "  data  science  careers  ", "source_url": "https://c", "region": "IN"}, # dup of new within same batch
    ]

    svc.upsert_items(items)

    # After upsert, only one new row should be appended (data science careers)
    # Initial seed = 1 row; expect total 2 rows now
    assert len(client._store) == 2
    keywords = [r[0] for r in client._store]
    assert 'python developer jobs' in keywords
    assert 'data science careers' in keywords


def test_update_rows_with_classification_updates_multiple_fields():
    svc, client = make_service_with_fake()
    # Create two rows
    client._store.append(['python developer jobs','', '', '', '', 'IN','pending','','','','',''])  # row 2
    client._store.append(['data science careers','', '', '', '', 'IN','pending','','','','',''])  # row 3

    results = [
        {"row_id": 2, "category": "Jobs", "confidence": 0.92, "reason": "Job query", "source_url": "https://trends.google.com"},
        {"row_id": 3, "category": "Career", "confidence": 0.81},
    ]

    svc.update_rows_with_classification(results)

    # Row 2 checks
    r2 = client._store[0]
    assert r2[6] == 'categorized'          # G status
    assert r2[7] == 'Jobs'                  # H category
    assert float(r2[8]) == 0.92             # I confidence
    assert r2[4] == 'https://trends.google.com'  # E source_url
    assert r2[11] == 'Job query'            # L reason

    # Row 3 checks
    r3 = client._store[1]
    assert r3[6] == 'categorized'
    assert r3[7] == 'Career'
    assert float(r3[8]) == 0.81
