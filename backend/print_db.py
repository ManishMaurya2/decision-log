"""Utility: print all rows from decisions.db in full JSON format.

Usage:
    python print_db.py            # prints all rows
    python print_db.py --id 3     # prints a single row by id
"""
import sqlite3
import json
import argparse
import os


def get_db_path():
    # prefer explicit DB in cwd, fall back to app config location
    candidate = os.path.join(os.path.dirname(__file__), 'decisions.db')
    if os.path.exists(candidate):
        return candidate
    return os.path.join(os.getcwd(), 'decisions.db')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--id', type=int, help='Show only row with this id')
    args = p.parse_args()

    db = get_db_path()
    if not os.path.exists(db):
        print('No database found at', db)
        return

    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    if args.id:
        cur.execute('SELECT * FROM decisions WHERE id = ?', (args.id,))
    else:
        cur.execute('SELECT * FROM decisions ORDER BY id')

    rows = cur.fetchall()
    if not rows:
        print('No records found')
        return

    for row in rows:
        print(json.dumps(dict(row), indent=2, ensure_ascii=False))
        print('-' * 80)


if __name__ == '__main__':
    main()
