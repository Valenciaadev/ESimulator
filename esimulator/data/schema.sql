PRAGMA foreign_keys = ON;

CREATE TABLE area (
    code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    section TEXT NOT NULL CHECK (section IN ('disciplinar', 'transversal'))
);
CREATE TABLE source (
    code TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    url TEXT NOT NULL
);
CREATE TABLE topic (
    code TEXT PRIMARY KEY,
    area_code TEXT NOT NULL REFERENCES area,
    name TEXT NOT NULL,
    quota INTEGER NOT NULL CHECK (quota > 0)
);
CREATE TABLE passage (
    id TEXT PRIMARY KEY,
    topic_code TEXT NOT NULL REFERENCES topic,
    title TEXT NOT NULL,
    body TEXT NOT NULL
);
CREATE TABLE question (
    id TEXT PRIMARY KEY,
    topic_code TEXT NOT NULL REFERENCES topic,
    skill TEXT NOT NULL,
    format TEXT NOT NULL CHECK (format IN ('directo', 'completamiento', 'ordenamiento', 'multirreactivo')),
    passage_id TEXT REFERENCES passage,
    stem TEXT NOT NULL,
    answer TEXT NOT NULL,
    distractor_one TEXT NOT NULL,
    distractor_two TEXT NOT NULL,
    explanation TEXT NOT NULL,
    source_code TEXT NOT NULL REFERENCES source,
    origin TEXT NOT NULL CHECK (origin IN ('original', 'variante')),
    CHECK (answer <> distractor_one AND answer <> distractor_two AND distractor_one <> distractor_two),
    CHECK ((format = 'multirreactivo') = (passage_id IS NOT NULL))
);
CREATE INDEX question_by_topic ON question (topic_code, passage_id);
CREATE UNIQUE INDEX unique_question ON question (ifnull(passage_id, ''), stem);
