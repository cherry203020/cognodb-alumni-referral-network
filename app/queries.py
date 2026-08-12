"""
queries.py

Every Cypher query the app runs lives here, in one place.
Why keep queries separate from main.py?
  - Easier to read and explain (each function = one clear question we're asking the graph)
  - Easier to test independently
  - Keeps main.py focused only on "what happens when a webpage is visited"

IMPORTANT: every query below uses $parameters (like $name) instead of
pasting user input directly into the query string. This is called a
"parameterised query" - it stops malicious input from being interpreted
as part of the query itself (a "Cypher injection" attack, same idea as
SQL injection). The Neo4j driver safely substitutes the values for us.
"""

from app.db import get_driver


def get_all_people():
    """Returns every person in the graph, for the dropdown/search on the homepage."""
    query = """
    MATCH (p:Person)
    RETURN p.name AS name, p.role AS role, p.batch_year AS batch_year
    ORDER BY p.name
    """
    with get_driver().session() as session:
        result = session.run(query)
        return [record.data() for record in result]


def get_person_profile(name):
    """
    Given one person's name, return their skills and where they work.
    This is a 1-hop query - simple, but shows the basic pattern every
    other query builds on.
    """
    query = """
    MATCH (p:Person {name: $name})
    OPTIONAL MATCH (p)-[:HAS_SKILL]->(s:Skill)
    OPTIONAL MATCH (p)-[:WORKS_AT]->(c:Company)
    RETURN p.name AS name, p.role AS role, p.batch_year AS batch_year,
           collect(DISTINCT s.name) AS skills,
           collect(DISTINCT c.name) AS companies
    """
    with get_driver().session() as session:
        result = session.run(query, name=name)
        record = result.single()
        return record.data() if record else None


def find_referral_paths(my_name, target_company):
    """
    THE MULTI-HOP QUERY (this is the core 'why graph database' showcase).

    Question: "Starting from me, who do I know (directly, or through
    a mutual connection - i.e. up to 2 hops away) who works at this
    target company, AND shares at least one skill with me?"

    In a relational (table-based) database, this would require multiple
    self-joins on a 'connections' table, one join per hop, and the query
    gets messier and slower the more hops you add. In Cypher, we just
    describe the shape of the path directly - it reads almost like
    the question itself.

    *1..2  means "follow the KNOWS relationship 1 or 2 times" - this is
    the multi-hop traversal the assignment specifically asks for.
    """
    query = """
    MATCH (me:Person {name: $my_name})-[:KNOWS*1..2]-(connection:Person)
    MATCH (connection)-[:WORKS_AT]->(c:Company {name: $target_company})
    MATCH (me)-[:HAS_SKILL]->(shared:Skill)<-[:HAS_SKILL]-(connection)
    RETURN DISTINCT connection.name AS connection_name,
           connection.role AS role,
           c.name AS company,
           collect(DISTINCT shared.name) AS shared_skills
    ORDER BY size(shared_skills) DESC
    """
    with get_driver().session() as session:
        result = session.run(query, my_name=my_name, target_company=target_company)
        return [record.data() for record in result]


def find_connection_path(my_name, other_name):
    """
    'How am I connected to this person?' - finds the SHORTEST path of
    KNOWS relationships between two people, however many hops it takes.

    This is the query type SQL is genuinely bad at: 'find any path,
    of any length, between two rows' needs recursive queries in SQL
    that get complicated fast. In Cypher, shortestPath() does it directly.
    """
    query = """
    MATCH path = shortestPath(
        (a:Person {name: $my_name})-[:KNOWS*..6]-(b:Person {name: $other_name})
    )
    RETURN [node IN nodes(path) | node.name] AS path_names,
           length(path) AS hops
    """
    with get_driver().session() as session:
        result = session.run(query, my_name=my_name, other_name=other_name)
        record = result.single()
        return record.data() if record else None


def get_all_companies():
    """Returns every company name, for the target-company dropdown."""
    query = "MATCH (c:Company) RETURN c.name AS name ORDER BY c.name"
    with get_driver().session() as session:
        result = session.run(query)
        return [record["name"] for record in result]
