"""Soruları, usta kayıtlarını, belgeleri ve arıza haritasını PostgreSQL'de saklar."""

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
alter table records add column if not exists minutes integer;

create table if not exists documents (
    id uuid primary key default gen_random_uuid(),
    machine_id text not null,
    title text not null,
    pdf bytea not null,
    page_count integer not null,
    status text not null default 'new',  -- new, reading, ready, failed
    created_at timestamptz not null default now()
);
create table if not exists faults (
    id uuid primary key default gen_random_uuid(),
    machine_id text not null,
    document uuid references documents (id) on delete cascade,  -- boşsa usta anlattı
    symptom text not null,
    body jsonb not null,  -- nedenler, sorular, çözümler ve kaynakları
    approved boolean not null default false,
    position serial
);
-- sunucu okurken kapandıysa belge yarım kalmıştır
update documents set status = 'failed' where status = 'reading';
"""

FAULT = "id, machine_id, document, symptom, body, approved"
DOCUMENT = "id, title, page_count, status"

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

    def add_record(
        self,
        question_id: UUID,
        step: dict | None,
        fix_id: UUID | None = None,
        review: dict | None = None,
    ) -> UUID:
        record_id = uuid4()
        with self.pool.connection() as db:
            db.execute(
                "insert into records (id, question_id, fix_id, step, review)"
                " values (%s, %s, %s, %s, %s)",
                (
                    record_id,
                    question_id,
                    fix_id or record_id,
                    Jsonb(step) if step else None,
                    Jsonb(review) if review else None,
                ),
            )
        return record_id

    def past_fixes(self, machine_id: str) -> list[dict]:
        """Makinedeki çözümler, en yenisi başta."""
        with self.pool.connection() as db:
            return db.execute(
                "select r.fix_id as id, count(*) as count,"
                " (array_agg(r.step order by r.created_at))[1] as step,"
                " (array_agg(r.review) filter (where r.review is not null))[1] as review,"
                " array_agg(distinct q.text) || array_remove("
                "  array_agg(distinct q.answer->'diagnosis'->>'symptom'), null) as faults"
                " from records r join questions q on q.id = r.question_id"
                " where q.machine_id = %s"
                " group by r.fix_id order by max(r.created_at) desc limit %s",
                (machine_id, HISTORY_LIMIT),
            ).fetchall()

    def get_record(self, record_id: UUID) -> dict | None:
        with self.pool.connection() as db:
            return db.execute(
                "select r.fix_id, r.step, r.review, q.text as fault, q.machine_id"
                " from records r join questions q on q.id = r.question_id where r.id = %s",
                (record_id,),
            ).fetchone()

    def set_review(self, fix_id: UUID, review: dict) -> None:
        with self.pool.connection() as db:
            query = "update records set review = %s where fix_id = %s"
            db.execute(query, (Jsonb(review), fix_id))

    def set_minutes(self, record_id: UUID, minutes: int | None) -> bool:
        with self.pool.connection() as db:
            query = "update records set minutes = %s where id = %s"
            return db.execute(query, (minutes, record_id)).rowcount == 1

    def summary(self, machine_id: str, days: int) -> list[dict]:
        """Son günlerde kaydedilen arızalar. Aynı belirti tek satırda toplanır.

        Kılavuzla çelişen, güvenliğe aykırı veya karşılaştırılmamış kayıt "son çözüm" olmaz.
        Tekrarlanan kaydın sonucu ilk kayıtta durduğu için fix_id üzerinden bakılır.
        """
        with self.pool.connection() as db:
            return db.execute(
                "select coalesce(min(q.answer->'diagnosis'->>'symptom'), min(q.text)) as text,"
                " count(*) as count, avg(r.minutes)::int as average_minutes,"
                " sum(r.minutes)::int as total_minutes, count(r.minutes) as timed,"
                " (array_agg(r.step->>'text' order by r.created_at desc)"
                "  filter (where coalesce("
                "   (select f.review->>'relation' from records f"
                "    where f.fix_id = r.fix_id and f.review is not null limit 1),"
                "   case when jsonb_array_length(r.step->'sources') > 0 then 'supports' end"
                "  ) in ('supports', 'absent')))[1] as last_fix"
                " from records r join questions q on q.id = r.question_id"
                " where q.machine_id = %s and r.created_at > now() - make_interval(days => %s)"
                " group by lower(coalesce(q.answer->'diagnosis'->>'symptom', q.text))"
                " order by count(*) desc, sum(r.minutes) desc nulls last",
                (machine_id, days),
            ).fetchall()

    def set_note(self, record_id: UUID, note: str | None) -> bool:
        with self.pool.connection() as db:
            query = "update records set note = %s where id = %s"
            return db.execute(query, (note, record_id)).rowcount == 1

    def delete_record(self, record_id: UUID) -> bool:
        with self.pool.connection() as db:
            return db.execute("delete from records where id = %s", (record_id,)).rowcount == 1

    def documents(self, machine_id: str) -> list[dict]:
        with self.pool.connection() as db:
            return db.execute(
                f"select {DOCUMENT} from documents where machine_id = %s order by created_at, id",
                (machine_id,),
            ).fetchall()

    def has_document(self, document_id: UUID) -> bool:
        with self.pool.connection() as db:
            query = "select 1 from documents where id = %s"
            return db.execute(query, (document_id,)).fetchone() is not None

    def add_document(
        self, machine_id: str, title: str, pdf: bytes, page_count: int, id: UUID | None = None
    ) -> UUID:
        document_id = id or uuid4()
        with self.pool.connection() as db:
            db.execute(
                "insert into documents (id, machine_id, title, pdf, page_count)"
                " values (%s, %s, %s, %s, %s)",
                (document_id, machine_id, title, pdf, page_count),
            )
        return document_id

    def get_pdf(self, document_id: UUID) -> bytes | None:
        with self.pool.connection() as db:
            query = "select pdf from documents where id = %s"
            row = db.execute(query, (document_id,)).fetchone()
        return row and row["pdf"]

    def start_reading(self, document_id: UUID) -> dict | None:
        """Aynı belge iki kez okunmasın diye yalnızca haritası olmayan belgede başlar."""
        with self.pool.connection() as db:
            return db.execute(
                "update documents set status = 'reading' where id = %s"
                f" and status in ('new', 'failed') returning {DOCUMENT}",
                (document_id,),
            ).fetchone()

    def set_status(self, document_id: UUID, status: str) -> None:
        with self.pool.connection() as db:
            db.execute("update documents set status = %s where id = %s", (status, document_id))

    def save_map(self, document_id: UUID, faults: list[tuple[str, dict]]) -> None:
        with self.pool.connection() as db:
            for symptom, body in faults:
                db.execute(
                    "insert into faults (machine_id, document, symptom, body)"
                    " select machine_id, id, %s, %s from documents where id = %s",
                    (symptom, Jsonb(body), document_id),
                )
            db.execute("update documents set status = 'ready' where id = %s", (document_id,))

    def delete_document(self, document_id: UUID) -> bool:
        with self.pool.connection() as db:
            query = "delete from documents where id = %s"
            return db.execute(query, (document_id,)).rowcount == 1

    def faults(self, machine_id: str) -> list[dict]:
        with self.pool.connection() as db:
            return db.execute(
                f"select {FAULT} from faults where machine_id = %s order by position",
                (machine_id,),
            ).fetchall()

    def get_fault(self, fault_id: UUID) -> dict | None:
        with self.pool.connection() as db:
            query = f"select {FAULT} from faults where id = %s"
            return db.execute(query, (fault_id,)).fetchone()

    def add_told_faults(self, machine_id: str, faults: list[tuple[str, dict]]) -> list[UUID]:
        ids = [uuid4() for _ in faults]
        with self.pool.connection() as db:
            for fault_id, (symptom, body) in zip(ids, faults):
                db.execute(
                    "insert into faults (id, machine_id, symptom, body) values (%s, %s, %s, %s)",
                    (fault_id, machine_id, symptom, Jsonb(body)),
                )
        return ids

    def update_fault(self, fault_id: UUID, body: dict, approved: bool = False) -> None:
        with self.pool.connection() as db:
            query = "update faults set body = %s, approved = approved or %s where id = %s"
            db.execute(query, (Jsonb(body), approved, fault_id))

    def delete_fault(self, fault_id: UUID) -> bool:
        with self.pool.connection() as db:
            return db.execute("delete from faults where id = %s", (fault_id,)).rowcount == 1
