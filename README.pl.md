# dotacjoner-db

Baza SQLite z naborami dotacji w Polsce. Każdy termin ma cytat ze źródła. Z bazy korzysta [Dotacjoner](https://dotacjoner.pl). Klient API to osobny projekt: [dotacjoner-api](https://github.com/allenstein-computing/dotacjoner-api). Wersja angielska: [README.md](README.md).

## Pełna baza, stan z 2026-12-24

| | |
|---|---|
| Nabory | 1692: 906 otwartych, 768 zapowiedzianych, 18 zakończonych |
| Nabory z dniem terminu | 1482 |
| Nabory z cytatem | 1691 |
| Nabory połączone z instytucją | 1674 |
| Zbieracze | 34 |
| Instytucje z oficjalnym kontaktem | 165 |

Repozytorium zawiera schemat, program budujący i próbkę: 1 nabór z każdego z 34 zbieraczy. Repozytorium nie zawiera pełnej bazy.

## Uruchomienie

Program wymaga Pythona w wersji co najmniej 3.11. Program nie ma zależności.

```sh
git clone https://github.com/allenstein-computing/dotacjoner-db && cd dotacjoner-db
python3 build.py
sqlite3 dist/dotacjoner.sqlite
```

Przykładowe zapytania i opis tabel zawiera [README.md](README.md). Opis każdej kolumny zawiera [schema.sql](schema.sql).

## Kontrola jakości

Program `build.py` nie zapisuje bazy, jeżeli co najmniej 1 nabór spełnia co najmniej 1 warunek:

- identyfikator naboru powtarza się;
- termin nie jest datą;
- termin nie ma cytatu;
- termin minął, a nabór ma status „otwarty” albo status „zapowiedziany”;
- adres strony naboru nie zaczyna się od `http`;
- cytat zawiera adres e-mail lub numer telefonu.

Poprzednia baza zostaje bez zmian.

## Licencja

Licencja [MIT](LICENSE) obejmuje kod, autor: Maciej Szulia. Pełna baza nie jest publiczna. Dostęp do pełnej bazy daje [API](https://dotacjoner.pl/klucze-api). Dotacjoner jest serwisem prywatnym, nie urzędem.
