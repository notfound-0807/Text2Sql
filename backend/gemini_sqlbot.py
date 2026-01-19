from __future__ import annotations

import json
import os
import re
import sqlite3
import traceback
from dataclasses import dataclass
from typing import Any, Dict, List, Sequence, Tuple

from langchain_community.utilities import SQLDatabase
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI


def _coerce_key_env() -> None:
    if os.environ.get("GOOGLE_API_KEY"):
        return
    if os.environ.get("GEMINI_API_KEY"):
        os.environ["GOOGLE_API_KEY"] = os.environ["GEMINI_API_KEY"]


def _extract_sql(text: str) -> str:
    s = (text or "").strip()

    # If JSON was returned, try to extract a field.
    if s.startswith("{") and s.endswith("}"):
        try:
            obj = json.loads(s)
            for k in ("sql", "query", "SQL", "SQLQuery"):
                if k in obj and isinstance(obj[k], str):
                    s = obj[k].strip()
                    break
        except Exception:
            pass

    # Remove common leading labels.
    s = re.sub(r"^(SQLQuery|SQL|Query)\s*:\s*", "", s, flags=re.IGNORECASE).strip()

    # Remove fenced code blocks.
    s = re.sub(r"^```(?:sql)?\s*", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\s*```$", "", s)

    # Remove trailing commentary after the first statement.
    # Keep only the first statement if multiple are present.
    # (sqlite3.execute can only run one statement.)
    parts = [p.strip() for p in s.split(";") if p.strip()]
    if not parts:
        return ""
    s = parts[0] + ";"
    return s


def _is_safe_sql(sql: str) -> bool:
    """Allow only read-only queries."""
    head = sql.strip().lower()
    return head.startswith("select") or head.startswith("with")


@dataclass
class GeminiSQLBot:
    db_path: str = "backend/GeoQuery.db"
    model: str = "gemini-2.5-flash-lite"
    temperature: float = 0.0
    top_k: int = 20

    def __post_init__(self) -> None:
        _coerce_key_env()
        # Allow model override via env (useful in Colab)
        self.model = os.environ.get("GEMINI_MODEL", self.model)

        self.db = SQLDatabase.from_uri(f"sqlite:///{self.db_path}")
        self.llm = ChatGoogleGenerativeAI(model=self.model, temperature=self.temperature)

        self.sql_prompt = ChatPromptTemplate.from_template(
            """You are a senior data analyst.

SQLite database schema:
{table_info}

Write ONE syntactically-correct SQLite query that answers the user's question.

Rules:
- Output ONLY the SQL (no markdown, no backticks, no explanations).
- Use only tables/columns in the schema.
- Prefer LIMIT {top_k} unless the question explicitly asks for all rows.
- Do not use ILIKE or TOP; use SQLite-compatible syntax.

User question: {question}
SQL:"""
        )

        self.answer_prompt = ChatPromptTemplate.from_template(
            """You are a helpful assistant.

User question: {question}
SQL executed: {sql}
Returned rows (sample): {rows}

Write a concise human-friendly answer. If rows is empty, say you couldn't find matching records.
"""
        )

    def run(self, question: str) -> Dict[str, Any]:
        table_info = self.db.get_table_info()

        # 1) Generate SQL
        try:
            msg = self.llm.invoke(
                self.sql_prompt.format_messages(
                    table_info=table_info,
                    top_k=self.top_k,
                    question=question,
                )
            )
            raw = getattr(msg, "content", str(msg))
        except Exception as e:
            return {
                "sql": "",
                "rows": [],
                "answer": f"Gemini error while generating SQL: {e}",
                "error": "llm_sql_error",
                "trace": traceback.format_exc(),
            }
        sql = _extract_sql(raw)

        if not sql:
            return {
                "sql": raw,
                "rows": [],
                "answer": "I couldn't produce a valid SQL query for that question.",
                "error": "empty_sql",
            }

        if not _is_safe_sql(sql):
            return {
                "sql": sql,
                "rows": [],
                "answer": "Blocked: only read-only SELECT queries are allowed.",
                "error": "unsafe_sql",
            }

        # 2) Execute SQL
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()
            cur.execute(sql)
            rows = cur.fetchall()
        except sqlite3.Error as e:
            return {
                "sql": sql,
                "rows": [],
                "answer": f"SQL error: {e}",
                "error": f"sqlite_error: {e}",
            }
        finally:
            try:
                conn.close()
            except Exception:
                pass

        # 3) Summarize (sample rows to keep it small)
        rows_sample = rows[: self.top_k]
        try:
            ans_msg = self.llm.invoke(
                self.answer_prompt.format_messages(
                    question=question,
                    sql=sql,
                    rows=rows_sample,
                )
            )
            answer = getattr(ans_msg, "content", str(ans_msg))
        except Exception as e:
            return {
                "sql": sql,
                "rows": rows_sample,
                "answer": f"Gemini error while summarizing results: {e}",
                "error": "llm_answer_error",
                "trace": traceback.format_exc(),
            }

        return {"sql": sql, "rows": rows_sample, "answer": answer}
