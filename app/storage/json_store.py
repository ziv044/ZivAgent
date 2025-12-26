"""
Thread-safe JSON file storage for ZivAgent.
Provides atomic read/write operations with file locking.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, TypeVar, Generic
from datetime import datetime
from filelock import FileLock

from app.config import DB_DIR

T = TypeVar('T')


class DateTimeEncoder(json.JSONEncoder):
    """JSON encoder that handles datetime objects."""

    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


def datetime_decoder(obj: Dict) -> Dict:
    """Decode ISO format strings back to datetime objects."""
    for key, value in obj.items():
        if isinstance(value, str):
            try:
                # Try to parse as ISO datetime
                if 'T' in value and len(value) >= 19:
                    obj[key] = datetime.fromisoformat(value.replace('Z', '+00:00'))
            except (ValueError, TypeError):
                pass
    return obj


class JSONStore:
    """
    Thread-safe JSON file storage.
    Each entity type is stored in a separate JSON file.
    """

    def __init__(self, filename: str):
        """
        Initialize JSON store for a specific entity type.

        Args:
            filename: Name of the JSON file (e.g., 'users.json')
        """
        self.filepath = DB_DIR / filename
        self.lockpath = DB_DIR / f"{filename}.lock"
        self._ensure_file_exists()

    def _ensure_file_exists(self):
        """Create the JSON file if it doesn't exist."""
        if not self.filepath.exists():
            self._write_data([])

    def _get_lock(self) -> FileLock:
        """Get a file lock for thread-safe operations."""
        return FileLock(str(self.lockpath), timeout=10)

    def _read_data(self) -> List[Dict[str, Any]]:
        """Read all data from the JSON file."""
        with self._get_lock():
            try:
                with open(self.filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f, object_hook=datetime_decoder)
                    return data if isinstance(data, list) else []
            except (json.JSONDecodeError, FileNotFoundError):
                return []

    def _write_data(self, data: List[Dict[str, Any]]):
        """Write all data to the JSON file atomically."""
        with self._get_lock():
            # Write to temp file first, then rename (atomic on most systems)
            temp_path = self.filepath.with_suffix('.tmp')
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, cls=DateTimeEncoder, indent=2, ensure_ascii=False)
            temp_path.replace(self.filepath)

    def get_all(self) -> List[Dict[str, Any]]:
        """Get all records."""
        return self._read_data()

    def get_by_id(self, id: str) -> Optional[Dict[str, Any]]:
        """Get a record by its ID."""
        data = self._read_data()
        for item in data:
            if item.get('id') == id:
                return item
        return None

    def find(self, predicate: callable) -> List[Dict[str, Any]]:
        """Find records matching a predicate function."""
        data = self._read_data()
        return [item for item in data if predicate(item)]

    def find_one(self, predicate: callable) -> Optional[Dict[str, Any]]:
        """Find the first record matching a predicate function."""
        data = self._read_data()
        for item in data:
            if predicate(item):
                return item
        return None

    def create(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new record."""
        data = self._read_data()
        data.append(record)
        self._write_data(data)
        return record

    def update(self, id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update a record by ID."""
        data = self._read_data()
        for i, item in enumerate(data):
            if item.get('id') == id:
                data[i] = {**item, **updates}
                self._write_data(data)
                return data[i]
        return None

    def replace(self, id: str, record: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Replace a record entirely by ID."""
        data = self._read_data()
        for i, item in enumerate(data):
            if item.get('id') == id:
                data[i] = record
                self._write_data(data)
                return record
        return None

    def delete(self, id: str) -> bool:
        """Delete a record by ID."""
        data = self._read_data()
        original_length = len(data)
        data = [item for item in data if item.get('id') != id]
        if len(data) < original_length:
            self._write_data(data)
            return True
        return False

    def delete_many(self, predicate: callable) -> int:
        """Delete all records matching a predicate. Returns count of deleted items."""
        data = self._read_data()
        original_length = len(data)
        data = [item for item in data if not predicate(item)]
        deleted_count = original_length - len(data)
        if deleted_count > 0:
            self._write_data(data)
        return deleted_count

    def count(self, predicate: callable = None) -> int:
        """Count records, optionally matching a predicate."""
        data = self._read_data()
        if predicate:
            return len([item for item in data if predicate(item)])
        return len(data)

    def clear(self):
        """Delete all records."""
        self._write_data([])


# Pre-configured stores for each entity type
class Stores:
    """Container for all JSON stores."""

    users = JSONStore('users.json')
    reminders = JSONStore('reminders.json')
    goals = JSONStore('goals.json')
    transactions = JSONStore('transactions.json')
    conversations = JSONStore('conversations.json')
    calendar_events = JSONStore('calendar_events.json')
    rag_documents = JSONStore('rag_documents.json')


# Export singleton instance
stores = Stores()
