# Campus Connect — Alumni Referral Network

A small web app that helps a student find the shortest path to a referral:
*"Who do I already know — directly, or through a mutual connection — who
works at the company I want to join, and shares a skill with me?"*

Built for the Wexa AI take-home assignment, using **CognoDB** as the graph
database layer.

---

## Why a graph database?

A referral network is, at its core, a set of **paths through relationships**
— that's exactly what a graph database is built for.

Consider the main question this app answers: *"Find people up to 2
connections away from me who work at Company X and share a skill with me."*

In a relational database, that query needs:
- A `people` table
- A `connections` table (self-referencing, to represent who knows who)
- A **self-join on `connections`, once per hop** — so a 2-hop query needs
  two joins, a 3-hop query needs three, and so on. The query gets longer,
  slower, and harder to read the deeper the relationship goes.
- Separate joins again to bring in `works_at` and `skills` data, then
  filtering and de-duplicating the combined result.

In Cypher (the graph query language CognoDB speaks), the same question is
one readable pattern:

```cypher
MATCH (me:Person {name: $my_name})-[:KNOWS*1..2]-(connection:Person)
MATCH (connection)-[:WORKS_AT]->(c:Company {name: $target_company})
MATCH (me)-[:HAS_SKILL]->(shared:Skill)<-[:HAS_SKILL]-(connection)
RETURN DISTINCT connection.name, c.name, collect(shared.name)
```

`*1..2` just means "follow this relationship 1 or 2 times" — no matter how
many hops deep you go, the query barely changes. This is the exact kind of
query relational databases handle poorly and graph databases handle natively.

The app also answers *"how am I connected to this specific person?"* using
`shortestPath()` — finding the shortest chain of connections between two
people, of *any* length. This needs a recursive query in SQL; in Cypher,
it's a single built-in function.

---

## Data model

**Nodes:**
- `Person` — `name`, `role` (student/alumni), `batch_year`
- `Company` — `name`
- `Skill` — `name`

**Relationships:**
- `(Person)-[:KNOWS]-(Person)` — undirected, real-world connections
- `(Person)-[:WORKS_AT]->(Company)`
- `(Person)-[:HAS_SKILL]->(Skill)`

```
        KNOWS                    KNOWS
  Cherry ─────── Hemanth ─────── Sindhu ────── WORKS_AT ──► AICines
     │                                             │
  HAS_SKILL                                    HAS_SKILL
     │                                             │
     ▼                                             ▼
  Python ◄──────────── HAS_SKILL ─────────────── FastAPI
```

Every relationship is typed and directed where direction is meaningful
(`WORKS_AT`, `HAS_SKILL`), and undirected where it isn't (`KNOWS` —
knowing someone goes both ways).

---

## Project structure

```
wexa-assignment/
├── app/
│   ├── main.py          # FastAPI routes — the web pages
│   ├── db.py             # CognoDB connection handling
│   ├── queries.py        # All Cypher queries (parameterised)
│   ├── seed_data.py      # Populates the database with sample data
│   ├── templates/         # HTML pages (Jinja2)
│   └── static/            # CSS
├── requirements.txt
├── .env.example
└── README.md
```

`main.py` stays "thin" — it never writes Cypher directly. It calls a
function from `queries.py` and passes the result to a template. This keeps
each file focused on one job, and makes it easy to test the queries on
their own.

---

## Setup & run instructions

### 1. Create your CognoDB instance
1. Sign up free at [console.cognodb.com](https://console.cognodb.com/signup) — no credit card needed.
2. Create a free (c0) instance, pick a region. Takes under a minute.
3. Copy the connection URI (`bolt+s://...`) and the generated password for
   user `cognodb` — **the password is shown only once**.

### 2. Configure your local environment
```bash
git clone <this-repo-url>
cd wexa-assignment
python -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# open .env and paste in your COGNODB_URI and COGNODB_PASSWORD
```

### 3. Seed the database with sample data
```bash
python -m app.seed_data
```
This clears any existing data and creates 8 sample people, 6 companies,
7 skills, and the relationships between them — enough to demonstrate every
query meaningfully.

### 4. Run the app
```bash
uvicorn app.main:app --reload
```
Open **http://localhost:8000** in your browser.

---

## The main queries, explained

All queries live in `app/queries.py`, and every one uses `$parameters`
instead of pasting values into the query string directly — this is a
**parameterised query**, and it's what prevents Cypher injection (the same
class of attack as SQL injection), since the driver safely substitutes
values instead of interpreting them as part of the query.

| Function | What it does | Hops |
|---|---|---|
| `get_person_profile()` | One person's skills + workplace | 1 |
| `find_referral_paths()` | The core feature — people up to 2 connections away who work at a target company and share a skill | 2 (multi-hop) |
| `find_connection_path()` | Shortest path of any length between two people | variable |

---

## Error handling

If CognoDB is unreachable (wrong credentials, instance paused, network
issue), the app doesn't crash — `db.py`'s `verify_connection()` checks the
connection once at startup, and every route wraps its query call in a
try/except, showing a clear error page (`error.html`) instead of a stack
trace.

---

## Screenshots

**Homepage — the referral finder and full network**
![Homepage](screenshots/01-homepage.png)

**The core feature: multi-hop referral search**
Searching "Cherry → EY" finds Nikhil (an alumnus 2 hops away) who works at EY and shares the skill Python — the exact `KNOWS*1..2` traversal described above, running live.
![Referral results](screenshots/02-referral-results.png)

**Connection path — `shortestPath()` in action**
![Connection path](screenshots/03-connection-path.png)

**A person's profile — skills and workplace**
![Profile page](screenshots/04-profile-page.png)

## Demo

**Live app:** https://cognodb-alumni-referral-network.onrender.com

Note: this runs on Render's free tier, which spins down after periods of inactivity — the first request after a while may take 30-50 seconds to wake up.
