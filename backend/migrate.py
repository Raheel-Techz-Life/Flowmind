import sqlite3

conn = sqlite3.connect('flowmind.db')

try:
    conn.execute('ALTER TABLE activity_logs ADD COLUMN session_type TEXT DEFAULT "normal"')
    print('Added session_type')
except Exception as e:
    print(f'session_type: {e}')

try:
    conn.execute('ALTER TABLE activity_logs ADD COLUMN participant_id TEXT DEFAULT NULL')
    print('Added participant_id')
except Exception as e:
    print(f'participant_id: {e}')

conn.commit()
conn.close()
print('Migration done')