#!/usr/bin/env python3
"""
Display database contents for verification.
"""
import sqlite3
import json
from datetime import datetime

db = sqlite3.connect("c:/Users/HP/OneDrive/Desktop/decision-log/backend/decisions.db")
db.row_factory = sqlite3.Row

print("=" * 80)
print("📊 DATABASE CONTENTS")
print("=" * 80)

# Users table
print("\n👥 USERS TABLE:")
print("-" * 80)
rows = db.execute("SELECT * FROM users").fetchall()
for row in rows:
    print(f"  ID: {row['id']}")
    print(f"  Email: {row['email']}")
    print(f"  Name: {row['name']}")
    print(f"  Role: {row['role']}")
    print(f"  Created: {row['created_at']}")
    print()

# Decisions table
print("\n📋 DECISIONS TABLE:")
print("-" * 80)
rows = db.execute("SELECT * FROM decisions").fetchall()
if rows:
    for row in rows:
        print(f"  ID: {row['id']}")
        print(f"  Title: {row['title']}")
        print(f"  Status: {row['status']}")
        if 'created_by' in row.keys():
            print(f"  Created by: {row['created_by']}")
        print(f"  Created: {row['created_at']}")
        print()
else:
    print("  (no decisions yet)")

# Audit log table
print("\n📝 AUDIT LOG TABLE:")
print("-" * 80)
rows = db.execute("SELECT * FROM audit_log").fetchall()
if rows:
    for row in rows:
        print(f"  Timestamp: {row['timestamp']}")
        print(f"  User ID: {row['user_id']}")
        print(f"  Action: {row['action']}")
        print(f"  Details: {row['details']}")
        print()
else:
    print("  (no audit log entries yet)")

db.close()
print("=" * 80)
