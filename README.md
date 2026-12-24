# dotacjoner-db

A SQLite base of open and announced grant calls in Poland. Every deadline carries the words of the source it comes from. The base feeds [Dotacjoner](https://dotacjoner.pl); the API client is a separate project, [dotacjoner-api](https://github.com/allenstein-computing/dotacjoner-api). Polish version: [README.pl.md](README.pl.md).

## The full base on 2026-12-24

| | |
|---|---|
| Calls | 1692: 906 open, 768 announced, 18 closed |
| Calls with a day of the deadline | 1482 |
| Calls with a quote for the time | 1691 |
| Calls linked to the institution that runs them | 1674 |
| Collectors | 34 |
| Institutions with official contacts | 165 |

This repository holds the schema, the build program and a sample: one call from each of the 34 collectors. The full base is not here.

## Try it

You need Python 3.11 or newer. There are no dependencies.

```sh
git clone https://github.com/allenstein-computing/dotacjoner-db && cd dotacjoner-db
python3 build.py                      # sample -> dist/dotacjoner.sqlite
sqlite3 dist/dotacjoner.sqlite
```

Calls that a company may enter, the nearest deadline first:

```sql
SELECT c.deadline, c.title, c.url
FROM calls c JOIN call_facets f ON f.call_id = c.id AND f.facet = 'who' AND f.value = 'firmy'
WHERE c.status = 'open'
ORDER BY c.deadline IS NULL, c.deadline;
```

Where a deadline comes from:

```sql
SELECT title, deadline, deadline_quote, source_url FROM calls WHERE deadline IS NOT NULL LIMIT 5;
```

Search in the title, the applicant and the institution:

```sql
SELECT c.title, c.funder
FROM calls_search s JOIN calls c ON c.rowid = s.rowid
WHERE calls_search MATCH 'energia OR klimat' ORDER BY s.rank;
```

## Tables

| Table | One row is |
|---|---|
| `calls` | a call: title, number, amount, dates, quote, page |
| `call_facets` | who may apply, where, for what, line of business, company size, form of support |
| `institutions`, `contacts` | an institution and its official contacts, never a person |
| `sources` | a collector: what it read, when, and what `robots.txt` allowed |
| `changes` | a field that the newest reading changed, with the old value |
| `calls_search` | full-text index |

Each column is described in [schema.sql](schema.sql).

## What stops the build

[build.py](build.py) writes no file when any call has a repeated id, a deadline that is not a date, a deadline without a quote, a deadline in the past while it is listed as open, a page address that is not http, or an e-mail or phone number inside a quote. The previous base stays in place.

## Limits

- The base holds what institutions publish. Titles and conditions are in the language of the source.
- 210 calls have no day of the deadline, because the source gives a month, a rule or nothing. `period`, `end_period` and `term` hold what it does give.
- `who = 'wskazany'` marks a call for an applicant that the programme names in advance.
- Full-text search ignores Polish marks except `ł`.
- The collectors obey `robots.txt`, send one request per 2 seconds to a host and stop at a CAPTCHA, so institutions that block programs are missing.
- Sorting into `call_facets` happens in the private application; [export-facets.ts](export-facets.ts) copies its result.

## Tests

```sh
python3 -m unittest discover -s tests
```

## License

The code is under the [MIT](LICENSE) license, Maciej Szulia. The full base is not published; access to it goes through the [API](https://dotacjoner.pl/klucze-api). Dotacjoner is a private service, not a government site.
