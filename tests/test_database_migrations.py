import sqlite3

from app.core.database import init_db


def _create_legacy_database(path, transaction_count=672):
    conn = sqlite3.connect(path)
    try:
        conn.executescript(
            """
            CREATE TABLE accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                balance REAL NOT NULL DEFAULT 0.0,
                type TEXT NOT NULL DEFAULT 'checking'
            );
            CREATE TABLE transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                date TEXT NOT NULL,
                created TEXT DEFAULT (datetime('now')),
                account_id INTEGER
            );
            CREATE TABLE budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL UNIQUE,
                limit_amt REAL NOT NULL
            );
            CREATE TABLE goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                target_amount REAL NOT NULL,
                current_amount REAL NOT NULL DEFAULT 0,
                target_date TEXT,
                category TEXT NOT NULL DEFAULT 'Savings',
                created TEXT DEFAULT (datetime('now'))
            );
            """
        )
        conn.execute(
            "INSERT INTO accounts (name, balance) VALUES (?, ?)",
            ("Main account", 1250.0),
        )
        conn.executemany(
            """
            INSERT INTO transactions
                (type, amount, description, category, date, account_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                ("expense", 10.0, f"Legacy transaction {i}", "Food", "2026-01-01", 1)
                for i in range(transaction_count)
            ],
        )
        conn.execute(
            "INSERT INTO budgets (category, limit_amt) VALUES (?, ?)",
            ("Food", 500.0),
        )
        conn.execute(
            """
            INSERT INTO goals (name, target_amount, current_amount)
            VALUES (?, ?, ?)
            """,
            ("Emergency fund", 5000.0, 250.0),
        )
        conn.commit()
    finally:
        conn.close()


def test_init_db_migrates_legacy_database_without_losing_transactions(
    tmp_path, monkeypatch
):
    db_path = tmp_path / "legacy-finance.db"
    _create_legacy_database(db_path)

    monkeypatch.setenv("DB_PATH", str(db_path))
    monkeypatch.delenv("DATABASE_URL", raising=False)

    init_db()

    conn = sqlite3.connect(db_path)
    try:
        transaction_count = conn.execute(
            "SELECT COUNT(*) FROM transactions"
        ).fetchone()[0]
        assert transaction_count == 672

        for table in ("transactions", "accounts", "budgets", "goals"):
            columns = {
                row[1] for row in conn.execute(f"PRAGMA table_info({table})")
            }
            assert "user_id" in columns

        indexes = {
            row[1] for row in conn.execute("PRAGMA index_list(transactions)")
        }
        assert {
            "idx_transactions_date",
            "idx_transactions_category",
            "idx_transactions_account",
            "idx_transactions_user_id",
            "idx_transactions_created",
            "idx_transactions_recurring_occurrence",
        }.issubset(indexes)

        assert conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM budgets").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM goals").fetchone()[0] == 1
    finally:
        conn.close()


def test_init_db_initializes_a_fresh_database(tmp_path, monkeypatch):
    db_path = tmp_path / "fresh-finance.db"
    monkeypatch.setenv("DB_PATH", str(db_path))
    monkeypatch.delenv("DATABASE_URL", raising=False)

    init_db()

    conn = sqlite3.connect(db_path)
    try:
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert {"accounts", "transactions", "budgets", "goals", "ai_conversations", "ai_messages"}.issubset(tables)
        transaction_columns = {
            row[1] for row in conn.execute("PRAGMA table_info(transactions)")
        }
        assert "user_id" in transaction_columns
    finally:
        conn.close()
