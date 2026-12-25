"""Soruları ve usta kayıtlarını PostgreSQL'de saklar."""

from uuid import UUID

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

SCHEMA = """
create table if not exists questions (
    id uuid primary key default gen_random_uuid(),
    machine_id text not null,
    text text not null,
    found boolean not null,
    answer jsonb not null,
    asked_at timestamptz not null default now()
);
create table if not exists records (
    id uuid primary key default gen_random_uuid(),
    question_id uuid not null references questions (id),
    check_index integer,  -- listeden işe yarayan adım
    own_step text,        -- listede olmayan, ustanın kendi yazdığı adım
    note text,
    created_at timestamptz not null default now(),
    -- İkisi de boşsa yarım kayıttır: arıza yaşandı ama çözümü yazılmadı.
    check (check_index is null or own_step is null)
);
"""


class Store:
    def __init__(self, url: str):
        self.pool = ConnectionPool(url, open=False, max_size=5, kwargs={"row_factory": dict_row})

    def open(self) -> None:
        self.pool.open(wait=True, timeout=5)
        with self.pool.connection() as db:
            db.execute(SCHEMA)

    def close(self) -> None:
        self.pool.close()

    def add_question(self, machine_id: str, text: str, answer: dict) -> UUID:
        with self.pool.connection() as db:
            row = db.execute(
                "insert into questions (machine_id, text, found, answer)"
                " values (%s, %s, %s, %s) returning id",
                (machine_id, text, answer["found"], Jsonb(answer)),
            ).fetchone()
        return row["id"]

    def get_question(self, question_id: UUID) -> dict | None:
        with self.pool.connection() as db:
            return db.execute("select * from questions where id = %s", (question_id,)).fetchone()

    def add_record(
        self, question_id: UUID, check_index: int | None = None, own_step: str | None = None
    ) -> UUID:
        with self.pool.connection() as db:
            row = db.execute(
                "insert into records (question_id, check_index, own_step)"
                " values (%s, %s, %s) returning id",
                (question_id, check_index, own_step),
            ).fetchone()
        return row["id"]

    def set_note(self, record_id: UUID, note: str | None) -> bool:
        with self.pool.connection() as db:
            query = "update records set note = %s where id = %s"
            return db.execute(query, (note, record_id)).rowcount == 1

    def delete_record(self, record_id: UUID) -> bool:
        with self.pool.connection() as db:
            return db.execute("delete from records where id = %s", (record_id,)).rowcount == 1
