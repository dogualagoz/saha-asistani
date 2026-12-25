"""Soruları ve usta kayıtlarını PostgreSQL'de saklar."""

from uuid import UUID, uuid4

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
    fix_id uuid not null,  -- aynı çözüm tekrar işe yarayınca aynı kalır
    step jsonb,            -- boşsa yarım kayıttır: arıza yaşandı, çözümü yazılmadı
    note text,
    created_at timestamptz not null default now()
);
-- ustanın kendi yazdığı adımın kılavuzla karşılaştırması, boşsa henüz yapılmadı
alter table records add column if not exists review jsonb;
-- aynı konuşmadaki önceki soru
alter table questions add column if not exists previous_id uuid references questions (id);
"""

# Kayıtların hepsi modele verilir. Bu sayı aşılınca önce benzer kayıtları seçen bir arama
# gerekir. Denenen küçük dil modelleri ters arızaları karıştırdığı için tek başına yetmez.
HISTORY_LIMIT = 50


class Store:
    def __init__(self, url: str):
        self.pool = ConnectionPool(url, open=False, max_size=5, kwargs={"row_factory": dict_row})

    def open(self) -> None:
        self.pool.open(wait=True, timeout=5)
        with self.pool.connection() as db:
            db.execute(SCHEMA)

    def close(self) -> None:
        self.pool.close()

    def add_question(
        self, machine_id: str, text: str, answer: dict, previous_id: UUID | None = None
    ) -> UUID:
        with self.pool.connection() as db:
            row = db.execute(
                "insert into questions (machine_id, text, found, answer, previous_id)"
                " values (%s, %s, %s, %s, %s) returning id",
                (machine_id, text, answer["found"], Jsonb(answer), previous_id),
            ).fetchone()
        return row["id"]

    def get_question(self, question_id: UUID) -> dict | None:
        with self.pool.connection() as db:
            return db.execute("select * from questions where id = %s", (question_id,)).fetchone()

    def conversation(self, machine_id: str, last_id: UUID, limit: int = 4) -> list[dict]:
        """Bir soruyla biten konuşmanın son soruları, en eskisi başta."""
        with self.pool.connection() as db:
            return db.execute(
                "with recursive turns as ("
                " select q.*, 1 as age from questions q where id = %s and machine_id = %s"
                " union all select q.*, age + 1 from questions q"
                " join turns on q.id = turns.previous_id where age < %s"
                ") select text, answer from turns order by age desc",
                (last_id, machine_id, limit),
            ).fetchall()

    def open_questions(self, machine_id: str) -> list[dict]:
        """Ustaya sorulacaklar: cevabı bulunamamış ve henüz çözümü yazılmamış sorular.

        Güvenliğe aykırı kayıt çözüm sayılmaz, soru listede kalır.
        """
        with self.pool.connection() as db:
            return db.execute(
                "select (array_agg(q.id order by q.asked_at desc))[1] as question_id,"
                " (array_agg(q.text order by q.asked_at desc))[1] as text, count(*) as count"
                " from questions q left join records r on r.question_id = q.id"
                " and r.step is not null and r.review->>'relation' is distinct from 'unsafe'"
                " where q.machine_id = %s and not q.found"
                " group by lower(q.text) having count(r.id) = 0"
                " order by max(q.asked_at) desc",
                (machine_id,),
            ).fetchall()

    def add_record(self, question_id: UUID, step: dict | None, fix_id: UUID | None) -> UUID:
        record_id = uuid4()
        with self.pool.connection() as db:
            db.execute(
                "insert into records (id, question_id, fix_id, step) values (%s, %s, %s, %s)",
                (record_id, question_id, fix_id or record_id, Jsonb(step) if step else None),
            )
        return record_id

    def past_fixes(self, machine_id: str) -> list[dict]:
        """Makinedeki çözümler, en yenisi başta."""
        with self.pool.connection() as db:
            return db.execute(
                "select r.fix_id as id, count(*) as count,"
                " (array_agg(r.step order by r.created_at))[1] as step,"
                " (array_agg(r.review) filter (where r.review is not null))[1] as review,"
                " array_agg(distinct q.text) as faults"
                " from records r join questions q on q.id = r.question_id"
                " where q.machine_id = %s"
                " group by r.fix_id order by max(r.created_at) desc limit %s",
                (machine_id, HISTORY_LIMIT),
            ).fetchall()

    def get_record(self, record_id: UUID) -> dict | None:
        with self.pool.connection() as db:
            return db.execute(
                "select r.fix_id, r.step, r.review, q.text as fault"
                " from records r join questions q on q.id = r.question_id where r.id = %s",
                (record_id,),
            ).fetchone()

    def set_review(self, fix_id: UUID, review: dict) -> None:
        with self.pool.connection() as db:
            query = "update records set review = %s where fix_id = %s"
            db.execute(query, (Jsonb(review), fix_id))

    def set_note(self, record_id: UUID, note: str | None) -> bool:
        with self.pool.connection() as db:
            query = "update records set note = %s where id = %s"
            return db.execute(query, (note, record_id)).rowcount == 1

    def delete_record(self, record_id: UUID) -> bool:
        with self.pool.connection() as db:
            return db.execute("delete from records where id = %s", (record_id,)).rowcount == 1
