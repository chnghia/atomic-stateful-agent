"""
MockDB - In-Memory Database for Testing and Demonstration.

This module provides a simple in-memory store that simulates database operations:
- insert(): Create new record with auto-generated ID
- update(): Modify existing record by ID
- get(): Retrieve single record by ID
- search(): Find records by text query
- list_recent(): Get most recent records

Data persists only within a single process lifecycle.
"""

import uuid
from datetime import datetime
from typing import Any


class MockDB:
    """
    In-Memory Dictionary Store for simulating database operations.
    
    This is used to demonstrate the Draft-Commit Protocol and
    INSERT vs UPDATE logic without requiring a real database.
    
    Example:
        db = MockDB()
        record_id = db.insert("tasks", {"title": "Review PR", "priority": "high"})
        db.update("tasks", record_id, {"priority": "urgent"})
        task = db.get("tasks", record_id)
    """
    
    def __init__(self):
        """Initialize empty stores for each collection."""
        self._stores: dict[str, dict[str, dict]] = {}
    
    def _ensure_collection(self, collection: str) -> None:
        """Ensure a collection exists."""
        if collection not in self._stores:
            self._stores[collection] = {}
    
    def insert(self, collection: str, data: dict[str, Any]) -> str:
        """
        Insert a new record into a collection.
        
        Args:
            collection: Name of the collection (e.g., "tasks")
            data: Record data to insert
            
        Returns:
            Generated record ID
        """
        self._ensure_collection(collection)
        
        record_id = f"{collection[:4]}-{uuid.uuid4().hex[:8]}"
        now = datetime.now().isoformat()
        
        record = {
            "id": record_id,
            "created_at": now,
            "updated_at": now,
            **data,
        }
        
        self._stores[collection][record_id] = record
        return record_id
    
    def update(self, collection: str, record_id: str, data: dict[str, Any]) -> bool:
        """
        Update an existing record.
        
        Args:
            collection: Name of the collection
            record_id: ID of the record to update
            data: Fields to update (merged with existing)
            
        Returns:
            True if record was found and updated, False otherwise
        """
        self._ensure_collection(collection)
        
        if record_id not in self._stores[collection]:
            return False
        
        record = self._stores[collection][record_id]
        record.update(data)
        record["updated_at"] = datetime.now().isoformat()
        
        return True
    
    def get(self, collection: str, record_id: str) -> dict | None:
        """
        Get a single record by ID.
        
        Args:
            collection: Name of the collection
            record_id: ID of the record
            
        Returns:
            Record data or None if not found
        """
        self._ensure_collection(collection)
        return self._stores[collection].get(record_id)
    
    def search(self, collection: str, query: str) -> list[dict]:
        """
        Search records by text query using simple token matching.
        """
        self._ensure_collection(collection)
        
        query_lower = query.lower().strip()
        query_tokens = query_lower.split()
        
        results = []
        for record in self._stores[collection].values():
            record_str = " ".join(str(v).lower() for v in record.values())
            if all(token in record_str for token in query_tokens):
                results.append(record)
        
        return results
    
    def list_recent(self, collection: str, limit: int = 5) -> list[dict]:
        """
        Get most recent records.
        
        Args:
            collection: Name of the collection
            limit: Maximum number of records to return
            
        Returns:
            List of records sorted by created_at descending
        """
        self._ensure_collection(collection)
        
        records = list(self._stores[collection].values())
        records.sort(key=lambda r: r.get("created_at", ""), reverse=True)
        
        return records[:limit]
    
    def delete(self, collection: str, record_id: str) -> bool:
        """
        Delete a record by ID.
        
        Args:
            collection: Name of the collection
            record_id: ID of the record to delete
            
        Returns:
            True if record was found and deleted, False otherwise
        """
        self._ensure_collection(collection)
        
        if record_id in self._stores[collection]:
            del self._stores[collection][record_id]
            return True
        return False
    
    def clear(self, collection: str | None = None) -> None:
        """
        Clear all records from a collection or all collections.
        
        Args:
            collection: Specific collection to clear, or None for all
        """
        if collection:
            self._stores[collection] = {}
        else:
            self._stores = {}
    
    def count(self, collection: str) -> int:
        """Get the number of records in a collection."""
        self._ensure_collection(collection)
        return len(self._stores[collection])


# Global instance for the application
db = MockDB()
