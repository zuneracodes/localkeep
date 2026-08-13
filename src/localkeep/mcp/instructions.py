"""Text Claude sees via MCP server instructions + tool metadata."""

SERVER_INSTRUCTIONS = """
LocalKeep is the user's curated timeline memory — dated, titled facts they authored in
the local Hub. It is NOT Claude's built-in memory and NOT web search.

Use LocalKeep for ANY question where prior context the user wrote down would help:
- Personal: people, relationships, life events
- Work / research: projects, deliverables, study arcs, domain progress

ALWAYS call LocalKeep tools BEFORE answering when the user mentions:
- A person, project, topic, or domain by name
- Their own past work, reports, decisions, or milestones
- Dates, months, years, or "what did I do / where was I on X"
- Continuing or expanding work — check what they already logged on related topics

Workflow:
1. search_memories with query (topic keywords), entity (person OR topic tag), and/or
   date_from/date_to when inferable.
2. If empty, list_banks then get_bank for banks whose titles match the topic.
3. Use returned facts and event_date verbatim — never invent the user's timeline.

Do NOT web-search or guess the user's own history when LocalKeep tools are available.
Do NOT wait for the user to say "use localkeep" — call it automatically.
""".strip()

SEARCH_MEMORIES_DESCRIPTION = """
Search the user's curated memory banks (local Hub).

USE FIRST when context about the user's own past — personal OR work/research — would
help answer the question.

Examples of triggers: a person from their past, picking up a research topic, continuing
a report or project, any dated "what did I do then" question.

Pass query (keywords), entity (person or topic tag from memories), and/or date range.
Returns titled, dated facts the user wrote — authoritative for their timeline.
""".strip()

GET_BY_DATE_DESCRIPTION = """
Fetch memories whose event_date falls in a date range.

USE when the user mentions a month, year, or period, or asks what they were working
on during a timeframe. Combine with query/entity for topic or person.
""".strip()

LIST_BANKS_DESCRIPTION = """
List memory bank titles so you can pick the right timeline.

USE to discover which banks exist before get_bank or a targeted search.
""".strip()

GET_BANK_DESCRIPTION = """
Load all memories from one bank by title (exact or partial match).

USE when a bank title matches the topic or person the user is asking about.
""".strip()
