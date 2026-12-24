PRAGMA foreign_keys = ON;

CREATE TABLE sources (
  id           TEXT PRIMARY KEY,
  name         TEXT NOT NULL,
  list_url     TEXT,              -- page or file that the collector read
  robots_txt   TEXT,              -- what robots.txt of the host said that day
  fetched_at   TEXT NOT NULL
) STRICT;

CREATE TABLE institutions (
  id           TEXT PRIMARY KEY,
  name         TEXT NOT NULL,
  kind         TEXT,
  voivodeship  TEXT,
  city         TEXT,
  address      TEXT,
  website      TEXT,
  source_url   TEXT NOT NULL,     -- official page the contact comes from
  fetched_at   TEXT NOT NULL
) STRICT;

CREATE TABLE contacts (           -- contacts of the institution, never of a person
  institution_id TEXT NOT NULL REFERENCES institutions(id),
  type         TEXT NOT NULL,     -- email, phone, facebook, linkedin, ...
  value        TEXT NOT NULL,
  purpose      TEXT,
  PRIMARY KEY (institution_id, type, value)
) STRICT, WITHOUT ROWID;

CREATE TABLE calls (
  id             TEXT PRIMARY KEY,
  title          TEXT NOT NULL,
  number         TEXT,            -- official number of the call
  funder         TEXT,            -- in the words of the source
  institution_id TEXT REFERENCES institutions(id),
  beneficiary    TEXT,            -- who may apply, in the words of the source
  amount         TEXT,
  amount_quote   TEXT,
  status         TEXT NOT NULL CHECK (status IN ('open', 'planned', 'closed')),
  starts_at      TEXT,
  deadline       TEXT,            -- NULL when the source gives no day
  closes_at      TEXT,            -- hour, Polish time
  period         TEXT,            -- planned month or quarter when there is no day
  end_period     TEXT,
  term           TEXT,            -- a rule instead of a day, for example a continuous call
  deadline_quote TEXT,            -- the words or the spreadsheet cell the deadline comes from
  url            TEXT NOT NULL,   -- page of the call
  source_id      TEXT NOT NULL REFERENCES sources(id),
  source_url     TEXT NOT NULL,   -- where the quote stands
  fetched_at     TEXT NOT NULL,
  changed_at     TEXT             -- NULL: no change since 2026-12-22, the first day of the log
) STRICT;

CREATE TABLE call_facets (
  call_id      TEXT NOT NULL REFERENCES calls(id),
  facet        TEXT NOT NULL CHECK (facet IN ('who', 'where', 'topic', 'activity', 'size', 'support')),
  value        TEXT NOT NULL,
  PRIMARY KEY (call_id, facet, value)
) STRICT, WITHOUT ROWID;

CREATE TABLE changes (            -- what the newest reading changed
  call_id      TEXT NOT NULL REFERENCES calls(id),
  field        TEXT NOT NULL,
  was          TEXT,
  changed_at   TEXT
) STRICT;

CREATE INDEX calls_by_deadline ON calls (status, deadline);
CREATE INDEX facets_by_value ON call_facets (facet, value);

CREATE VIRTUAL TABLE calls_search USING fts5 (
  title, beneficiary, funder, content = 'calls', tokenize = 'unicode61 remove_diacritics 2'
);
