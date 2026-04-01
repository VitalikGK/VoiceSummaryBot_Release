import sqlite3
from datetime import datetime
from typing import Optional


class Database:
    def __init__(self, db_path: str = "bot_data.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._create_tables()

    def _create_tables(self):
        with self.conn:
            # Таблица пользователей
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    ai_provider TEXT DEFAULT 'Qwen Chat',
                    ai_model TEXT DEFAULT 'qwen-max',
                    ai_token TEXT,
                    total_tokens INTEGER DEFAULT 0,
                    total_messages INTEGER DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_active DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Таблица сообщений
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    role TEXT,
                    content TEXT,
                    tokens INTEGER DEFAULT 0,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Таблица сессий (для группировки сообщений в одну "беседу")
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_message_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    message_count INTEGER DEFAULT 0,
                    is_active INTEGER DEFAULT 1
                )
            """)

    # === Пользователи ===
    def add_or_update_user(self, user_id: int, username: str = None, 
                           first_name: str = None, last_name: str = None):
        with self.conn:
            self.conn.execute("""
                INSERT INTO users (user_id, username, first_name, last_name, last_active)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id) DO UPDATE SET
                    username = COALESCE(?, username),
                    first_name = COALESCE(?, first_name),
                    last_name = COALESCE(?, last_name),
                    last_active = CURRENT_TIMESTAMP
            """, (user_id, username, first_name, last_name, 
                  username, first_name, last_name))

    def get_user(self, user_id: int) -> Optional[dict]:
        cursor = self.conn.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        )
        row = cursor.fetchone()
        if row:
            return {
                "user_id": row[0], "username": row[1], "first_name": row[2],
                "last_name": row[3], "ai_provider": row[4], "ai_model": row[5],
                "ai_token": row[6], "total_tokens": row[7], 
                "total_messages": row[8], "created_at": row[9],
                "last_active": row[10]
            }
        return None

    def set_ai_config(self, user_id: int, provider: str, model: str, token: str = None):
        """Сохраняет настройки AI для пользователя"""
        with self.conn:
            self.conn.execute("""
                INSERT INTO users (user_id, ai_provider, ai_model, ai_token)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    ai_provider = ?,
                    ai_model = ?,
                    ai_token = COALESCE(?, ai_token)
            """, (user_id, provider, model, token, provider, model, token))

    def get_ai_config(self, user_id: int) -> dict:
        """Получает настройки AI пользователя"""
        user = self.get_user(user_id)
        if user:
            return {
                "provider": user["ai_provider"],
                "model": user["ai_model"],
                "token": user["ai_token"]
            }
        return {"provider": "Qwen Chat", "model": "qwen-max", "token": None}

    def get_all_users(self) -> list:
        cursor = self.conn.execute(
            "SELECT * FROM users ORDER BY last_active DESC"
        )
        return [
            {
                "user_id": row[0], "username": row[1], "first_name": row[2],
                "last_name": row[3], "ai_provider": row[4], "ai_model": row[5],
                "total_tokens": row[7], "total_messages": row[8], 
                "created_at": row[9], "last_active": row[10]
            }
            for row in cursor.fetchall()
        ]

    def update_tokens(self, user_id: int, count: int):
        with self.conn:
            self.conn.execute("""
                UPDATE users SET total_tokens = total_tokens + ?
                WHERE user_id = ?
            """, (count, user_id))

    def increment_messages(self, user_id: int):
        with self.conn:
            self.conn.execute("""
                UPDATE users SET total_messages = total_messages + 1
                WHERE user_id = ?
            """, (user_id,))

    # === Сообщения ===
    def add_message(self, user_id: int, role: str, content: str, tokens: int = 0):
        with self.conn:
            self.conn.execute(
                "INSERT INTO messages (user_id, role, content, tokens) VALUES (?, ?, ?, ?)",
                (user_id, role, content, tokens)
            )

    def get_context(self, user_id: int, limit: int = 6) -> list:
        cursor = self.conn.execute(
            """SELECT role, content FROM messages 
               WHERE user_id = ? 
               ORDER BY timestamp DESC LIMIT ?""",
            (user_id, limit)
        )
        return [{"role": r, "content": c} for r, c in reversed(cursor.fetchall())]

    def get_user_messages(self, user_id: int, limit: int = 50) -> list:
        cursor = self.conn.execute(
            """SELECT role, content, tokens, timestamp FROM messages 
               WHERE user_id = ? ORDER BY timestamp DESC LIMIT ?""",
            (user_id, limit)
        )
        return [
            {"role": r, "content": c, "tokens": t, "timestamp": ts}
            for r, c, t, ts in cursor.fetchall()
        ]

    # === Статистика ===
    def get_stats(self) -> dict:
        total_users = self.conn.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]
        
        total_tokens = self.conn.execute(
            "SELECT COALESCE(SUM(total_tokens), 0) FROM users"
        ).fetchone()[0]
        
        total_messages = self.conn.execute(
            "SELECT COUNT(*) FROM messages"
        ).fetchone()[0]
        
        active_today = self.conn.execute(
            """SELECT COUNT(DISTINCT user_id) FROM messages 
               WHERE DATE(timestamp) = DATE('now')"""
        ).fetchone()[0]
        
        top_users = self.conn.execute(
            """SELECT user_id, first_name, username, total_tokens 
               FROM users ORDER BY total_tokens DESC LIMIT 10"""
        ).fetchall()
        
        return {
            "total_users": total_users,
            "total_tokens": total_tokens,
            "total_messages": total_messages,
            "active_today": active_today,
            "top_users": [
                {"user_id": r[0], "first_name": r[1], "username": r[2], "tokens": r[3]}
                for r in top_users
            ]
        }


# Глобальный экземпляр
db = Database()
