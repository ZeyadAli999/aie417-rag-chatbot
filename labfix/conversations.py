"""Local chat history. Each connection owns a short, parameterized transaction."""
from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3
from time import time
from uuid import uuid4


class ChatStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.execute('PRAGMA journal_mode = WAL')
            db.executescript("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY, title TEXT NOT NULL, updated REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS messages (
                    number INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL,
                    conversation TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                    role TEXT NOT NULL CHECK (role IN ('user','assistant')),
                    content TEXT NOT NULL, metadata TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS messages_by_conversation ON messages(conversation, number);
                PRAGMA user_version = 1;
            """)

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=3)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys = ON')
        try:
            with db:
                yield db
        finally:
            db.close()

    def recent(self, search=''):
        with self.connection() as db:
            return [dict(row) for row in db.execute("""
                SELECT id,title,updated FROM conversations AS c
                WHERE instr(lower(c.title), lower(?)) > 0 OR EXISTS (
                    SELECT 1 FROM messages AS m WHERE m.conversation = c.id AND instr(lower(m.content), lower(?)) > 0
                ) OR ? = ''
                ORDER BY updated DESC LIMIT 100
            """, (search, search, search))]

    def create(self):
        row = {'id': uuid4().hex, 'title': 'New conversation', 'updated': time()}
        with self.connection() as db:
            db.execute('INSERT INTO conversations VALUES (:id,:title,:updated)', row)
        return row

    def rename(self, chat_id, title):
        with self.connection() as db:
            return db.execute('UPDATE conversations SET title=? WHERE id=?', (title, chat_id)).rowcount != 0

    def delete(self, chat_id):
        with self.connection() as db:
            return db.execute('DELETE FROM conversations WHERE id=?', (chat_id,)).rowcount != 0

    def get(self, chat_id):
        with self.connection() as db:
            chat = db.execute('SELECT * FROM conversations WHERE id=?', (chat_id,)).fetchone()
            if chat is None:
                return None
            messages = []
            for row in db.execute(
                'SELECT number,id,role,content,metadata FROM messages WHERE conversation=? ORDER BY number', (chat_id,)
            ):
                message = dict(row)
                message['metadata'] = json.loads(message['metadata'])
                messages.append(message)
            return {**dict(chat), 'messages': messages}

    def begin(self, chat_id, content, regenerate):
        chat = self.get(chat_id)
        if chat is None:
            raise KeyError(chat_id)
        history = chat['messages']
        if regenerate:
            for index in range(len(history) - 1, -1, -1):
                if history[index]['role'] == 'user':
                    return history[index], history[:index]
            raise ValueError('There is no message to regenerate.')
        message_id = uuid4().hex
        title = ' '.join(content.split())[:64] if not history and chat['title'] == 'New conversation' else chat['title']
        with self.connection() as db:
            cursor = db.execute(
                'INSERT INTO messages (id,conversation,role,content,metadata) VALUES (?,?,?,?,?)',
                (message_id, chat_id, 'user', content, '{}'),
            )
            db.execute('UPDATE conversations SET title=?,updated=? WHERE id=?', (title, time(), chat_id))
        return {'number': cursor.lastrowid, 'id': message_id, 'role': 'user', 'content': content, 'metadata': {}}, history

    def finish(self, chat_id, turn_number, content, metadata):
        message_id = uuid4().hex
        with self.connection() as db:
            db.execute('DELETE FROM messages WHERE conversation=? AND number>?', (chat_id, turn_number))
            cursor = db.execute(
                'INSERT INTO messages (id,conversation,role,content,metadata) VALUES (?,?,?,?,?)',
                (message_id, chat_id, 'assistant', content, json.dumps(metadata, ensure_ascii=False)),
            )
            db.execute('UPDATE conversations SET updated=? WHERE id=?', (time(), chat_id))
        return {'number': cursor.lastrowid, 'id': message_id, 'role': 'assistant', 'content': content, 'metadata': metadata}
