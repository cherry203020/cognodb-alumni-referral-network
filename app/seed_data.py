"""
seed_data.py

Run this file ONCE after creating your CognoDB instance, to fill it with
sample data. Run it with:  python -m app.seed_data

What it does, step by step:
  1. Clears any existing data (safe to re-run)
  2. Creates Person, Company, and Skill nodes
  3. Creates the relationships between them (KNOWS, WORKS_AT, HAS_SKILL)

We use parameterised queries here too - even though this is our own
data (not user input), it's good habit and required for anything with
special characters or quotes in names.
"""

from app.db import get_driver

PEOPLE = [
    {"name": "Cherry", "role": "student", "batch_year": 2026},
    {"name": "Nikhil", "role": "alumni", "batch_year": 2023},
    {"name": "Uma", "role": "alumni", "batch_year": 2022},
    {"name": "Sathish", "role": "alumni", "batch_year": 2021},
    {"name": "Hemanth", "role": "student", "batch_year": 2026},
    {"name": "Sindhu", "role": "alumni", "batch_year": 2023},
    {"name": "Harsha", "role": "student", "batch_year": 2026},
    {"name": "Priya", "role": "alumni", "batch_year": 2020},
]

COMPANIES = ["EY", "Verisk", "Cognivance", "AICines", "TCS", "Infosys"]

SKILLS = ["Python", "FastAPI", "React", "SQL", "Machine Learning", "AWS", "Java"]

# Who knows who (undirected friendship/connection)
KNOWS = [
    ("Cherry", "Hemanth"),
    ("Cherry", "Harsha"),
    ("Hemanth", "Sindhu"),
    ("Harsha", "Nikhil"),
    ("Sindhu", "Uma"),
    ("Nikhil", "Sathish"),
    ("Uma", "Priya"),
    ("Sathish", "Priya"),
]

# Who works where
WORKS_AT = [
    ("Nikhil", "EY"),
    ("Uma", "Verisk"),
    ("Sathish", "Cognivance"),
    ("Sindhu", "AICines"),
    ("Priya", "TCS"),
]

# Who has which skills
HAS_SKILL = [
    ("Cherry", "Python"),
    ("Cherry", "FastAPI"),
    ("Cherry", "React"),
    ("Nikhil", "Python"),
    ("Nikhil", "SQL"),
    ("Uma", "Python"),
    ("Uma", "Machine Learning"),
    ("Sathish", "Java"),
    ("Sathish", "AWS"),
    ("Sindhu", "React"),
    ("Sindhu", "FastAPI"),
    ("Harsha", "Python"),
    ("Priya", "SQL"),
    ("Priya", "AWS"),
]


def clear_database(session):
    session.run("MATCH (n) DETACH DELETE n")
    print("Cleared existing data.")


def create_nodes(session):
    for person in PEOPLE:
        session.run(
            """
            MERGE (p:Person {name: $name})
            SET p.role = $role, p.batch_year = $batch_year
            """,
            name=person["name"], role=person["role"], batch_year=person["batch_year"]
        )
    print(f"Created {len(PEOPLE)} Person nodes.")

    for company in COMPANIES:
        session.run("MERGE (c:Company {name: $name})", name=company)
    print(f"Created {len(COMPANIES)} Company nodes.")

    for skill in SKILLS:
        session.run("MERGE (s:Skill {name: $name})", name=skill)
    print(f"Created {len(SKILLS)} Skill nodes.")


def create_relationships(session):
    for person1, person2 in KNOWS:
        session.run(
            """
            MATCH (a:Person {name: $person1}), (b:Person {name: $person2})
            MERGE (a)-[:KNOWS]-(b)
            """,
            person1=person1, person2=person2
        )
    print(f"Created {len(KNOWS)} KNOWS relationships.")

    for person, company in WORKS_AT:
        session.run(
            """
            MATCH (p:Person {name: $person}), (c:Company {name: $company})
            MERGE (p)-[:WORKS_AT]->(c)
            """,
            person=person, company=company
        )
    print(f"Created {len(WORKS_AT)} WORKS_AT relationships.")

    for person, skill in HAS_SKILL:
        session.run(
            """
            MATCH (p:Person {name: $person}), (s:Skill {name: $skill})
            MERGE (p)-[:HAS_SKILL]->(s)
            """,
            person=person, skill=skill
        )
    print(f"Created {len(HAS_SKILL)} HAS_SKILL relationships.")


def main():
    driver = get_driver()
    with driver.session() as session:
        clear_database(session)
        create_nodes(session)
        create_relationships(session)
    print("\nSeeding complete! Your graph now has sample alumni network data.")


if __name__ == "__main__":
    main()
