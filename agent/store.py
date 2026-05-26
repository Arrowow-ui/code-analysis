"""MySQL 对话历史存储。

使用 pymysql 连接 MySQL，每个 session_id 对应一个 MySQLChatMessageHistory 实例。
启动时调用 init_db() 自动建表。  这是一个新增的模块，专门负责与 MySQL 交互，实现对话历史的持久化存储和管理。
"""

from __future__ import annotations

import pymysql
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import HumanMessage, AIMessage


def _get_connection():
    import config

    return pymysql.connect(
        host=config.MYSQL_HOST,
        port=config.MYSQL_PORT,
        user=config.MYSQL_USER,
        password=config.MYSQL_PASSWORD,
        database=config.MYSQL_DATABASE,
        charset="utf8mb4",
    )


def init_db():
    """初始化数据库表（启动时调用一次）。"""
    conn = _get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """CREATE TABLE IF NOT EXISTS sessions (
                    id VARCHAR(128) PRIMARY KEY,
                    title VARCHAR(255) DEFAULT '',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        ON UPDATE CURRENT_TIMESTAMP
                )"""
            )
            cur.execute(
                """CREATE TABLE IF NOT EXISTS messages (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY,
                    session_id VARCHAR(128) NOT NULL,
                    role ENUM('user', 'assistant') NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_session (session_id)
                )"""
            )
        conn.commit()
    finally:
        conn.close()


class MySQLChatMessageHistory(BaseChatMessageHistory):
    """MySQL 对话历史存储，每个 session_id 对应一个实例。"""

    def __init__(self, session_id: str):
        self.session_id = session_id
        conn = _get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT IGNORE INTO sessions (id) VALUES (%s)", (session_id,)
                )
            conn.commit()
        finally:
            conn.close()

    @property
    def messages(self) -> list:
        conn = _get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT role, content FROM messages WHERE session_id = %s"
                    " ORDER BY created_at ASC",
                    (self.session_id,),
                )
                rows = cur.fetchall()
        finally:
            conn.close()

        result = []
        for role, content in rows:
            if role == "user":
                result.append(HumanMessage(content=content))
            else:
                result.append(AIMessage(content=content))
        return result

    def add_message(self, message) -> None:
        role = "user" if isinstance(message, HumanMessage) else "assistant"
        conn = _get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO messages (session_id, role, content) VALUES (%s, %s, %s)",
                    (self.session_id, role, message.content),
                )
            conn.commit()
        finally:
            conn.close()

    def clear(self) -> None:
        conn = _get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM messages WHERE session_id = %s", (self.session_id,)
                )
            conn.commit()
        finally:
            conn.close()


def list_sessions() -> list[dict]:
    conn = _get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT s.id,
                   COALESCE(
                       (SELECT LEFT(m.content, 30)
                        FROM messages m
                        WHERE m.session_id = s.id AND m.role = 'user'
                        ORDER BY m.created_at ASC
                        LIMIT 1),
                       ''
                   ) as title
                FROM sessions s
                ORDER BY s.updated_at DESC"""
            )
            rows = cur.fetchall()
    finally:
        conn.close()

    result = []
    for sid, title in rows:
        result.append({
            "id": sid,
            "title": title + "..." if len(title) == 30 else title,
        })
    return result


def delete_session(session_id: str) -> bool:
    conn = _get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM messages WHERE session_id = %s", (session_id,))
            cur.execute("DELETE FROM sessions WHERE id = %s", (session_id,))
            deleted = cur.rowcount > 0
        conn.commit()
        return deleted
    finally:
        conn.close()
