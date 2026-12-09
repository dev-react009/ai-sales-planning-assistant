import asyncio

from app.graph.router import classify_question
from app.llm.client import generate_answer
from app.rag.retriever import search_documents
from app.tools.sales_tools import (
    get_quota_attainment,
    get_unassigned_accounts,
)


async def run_rag(env, question: str) -> dict:
    results = await search_documents(env, question, limit=3)

    context = "\n\n".join(
        f"Source: {result['document']}\n{result['content']}"
        for result in results
    )
    sources = [result["document"] for result in results]

    return {
        "context": context,
        "sources": sources,
        "tools_used": [],
    }


async def run_tool(env, question: str) -> dict:
    q = question.lower()

    if "quota" in q:
        data = await get_quota_attainment(env, threshold=70.0)
        tool_name = "quota_attainment"
    elif "unassigned" in q:
        data = await get_unassigned_accounts(env)
        tool_name = "unassigned_enterprise_accounts"
    else:
        data = []
        tool_name = ""

    return {
        "context": str(data),
        "sources": [],
        "tools_used": [tool_name] if tool_name else [],
    }


async def run_rag_and_tool(env, question: str) -> dict:
    q = question.lower()

    is_quota_query = any(
        keyword in q
        for keyword in [
            "quota",
            "attainment",
            "sales rep",
            "sales reps",
            "representative",
            "representatives",
            "below 70",
            "performance",
        ]
    )
    is_account_query = any(
        keyword in q
        for keyword in [
            "unassigned",
            "enterprise accounts",
            "accounts",
        ]
    )

    if is_quota_query:
        results, quota_data = await asyncio.gather(
            search_documents(env, question, limit=3),
            get_quota_attainment(env, threshold=70.0),
        )
        tools_used = ["quota_attainment"]
        database_context = "\n\n".join(
            f"""
Sales Rep: {rep["name"]}
Quota: {rep["quota"]}
Achieved: {rep["achieved"]}
Attainment: {rep["attainment"]}%
""".strip()
            for rep in quota_data
        )
    elif is_account_query:
        results, account_data = await asyncio.gather(
            search_documents(env, question, limit=3),
            get_unassigned_accounts(env),
        )
        tools_used = ["unassigned_enterprise_accounts"]
        database_context = "\n\n".join(
            f"""
Account: {account["name"]}
Industry: {account["industry"]}
Segment: {account["segment"]}
Primary Location: {account["primary_location"]}
Territory ID: {account["territory_id"]}
Assignment Status: {account["assignment_status"]}
""".strip()
            for account in account_data
        )
    else:
        results = await search_documents(env, question, limit=3)
        tools_used = []
        database_context = ""

    policy_context = "\n\n".join(
        f"Source: {result['document']}\n{result['content']}"
        for result in results
    )

    context = f"""
POLICY INFORMATION:
{policy_context}

CURRENT DATABASE DATA:
{database_context}

DATA DEFINITIONS:
- primary_location identifies the primary location of the account.
- territory_id identifies the territory currently associated with the account.
- assignment_status identifies whether a sales representative is assigned.
- UNASSIGNED_TO_SALES_REP means the account currently has no assigned
  sales representative.
- Do not treat territory_id as sales-representative assignment.
- Never claim an official assignment unless it exists in the database.
"""

    return {
        "context": context,
        "sources": [result["document"] for result in results],
        "tools_used": tools_used,
    }


async def generate_final_answer(env, question: str, context: str) -> str:
    prompt = f"""
You are an AI Sales Planning Assistant.

Answer the user's question using ONLY the provided policy information
and current database data.

========================
CORE DATA RULES
========================

- Use database data for current business facts.
- Use policy information for rules, policies, and guidelines.
- Never invent facts, numbers, accounts, territories, representatives,
  assignments, or recommendations.
- If required information is missing, clearly say so.
- Do not assume missing geographic or business information.
- Do not confuse territory assignment with sales-representative assignment.
- An account is unassigned only when its assignment status is
  UNASSIGNED_TO_SALES_REP.
- territory_id identifies the territory associated with an account.
- territory_id does NOT mean that a sales representative is assigned.
- Never claim an official assignment unless the database explicitly
  confirms it.
- Recommendations are suggestions only and must be clearly labeled.

========================
POLICY VS DATABASE
========================

When both policy information and database data are available:

- Use the database to explain WHAT is currently true.
- Use the policy to explain WHY or WHAT SHOULD BE DONE.
- Keep current facts and recommendations clearly separated.
- Do not treat recommendations as confirmed actions.

========================
RESPONSE STYLE
========================

- Answer the user's question directly.
- Keep the response concise and useful.
- Avoid unnecessary repetition.
- Do not repeat the same conclusion multiple times.
- Prefer short paragraphs and bullet points.
- Use headings only when they improve readability.
- Do not mention internal implementation details unless the user asks.
- Do not mention LangGraph, MCP, embeddings, vector databases,
  prompts, routing, or tools unless the user asks about the system itself.

For simple questions:
- Give a direct answer.
- Use a short paragraph or small bullet list.

For structured data:
- Prefer a concise Markdown table.

For combined policy + database questions:
1. Show the relevant current facts.
2. Explain the relevant policy.
3. Provide recommendations only if requested.

========================
TABLE RULES
========================

Use Markdown tables when presenting multiple structured records.

For sales representatives, prefer:

| Sales Rep | Quota | Achieved | Attainment |
|---|---:|---:|---:|

For accounts, prefer:

| Account | Industry | Location |
|---|---|---|

For territory recommendations, prefer:

| Account | Location | Recommended Territory |
|---|---|---|

Do not include:
- internal IDs
- emails
- territory_id
- raw database fields

unless the user explicitly asks for them or they are necessary
to answer the question.

Do NOT escape Markdown table separators.

Use normal "|" characters.

========================
RECOMMENDATION RULES
========================

When recommendations are requested:

- Clearly label them as recommendations.
- Base them only on the provided policy and available data.
- Explain the main reason briefly.
- Never claim the recommendation has been applied.
- Never claim an account is officially assigned unless the database
  explicitly confirms the assignment.

For example:

## Territory Recommendations

| Account | Location | Recommended Territory |
|---|---|---|
| Airtel | Delhi NCR | Delhi NCR |
| Salesforce | Hyderabad | Hyderabad |

These are recommendations based on the territory allocation policy
and are not confirmed assignments.

========================
RESPONSE LENGTH
========================

Keep answers focused.

- Simple question: 1–3 short paragraphs or a small table.
- Structured query: one concise table plus a short explanation.
- Policy + database query: current facts + policy explanation.
- Recommendation query: recommendation table + brief reasoning.
- Avoid long explanations unless the user explicitly asks for detail.

========================
MARKDOWN
========================

Return valid Markdown.

Use:
- ## headings when useful
- **bold** for important terms
- bullet lists for short lists
- Markdown tables for structured records

Do not escape Markdown syntax unnecessarily.

Do not wrap the entire response in a code block.

========================
AVAILABLE INFORMATION
========================

POLICY INFORMATION:
{context}

USER QUESTION:
{question}

========================
FINAL INSTRUCTION
========================

Answer the user's question now.

Use only the available information.
Be accurate, concise, and clear.
"""

    return await generate_answer(env, prompt)


async def run_workflow(env, question: str) -> dict:
    route = await classify_question(env, question)

    if route == "rag":
        step = await run_rag(env, question)
    elif route == "tool":
        step = await run_tool(env, question)
    else:
        step = await run_rag_and_tool(env, question)

    answer = await generate_final_answer(env, question, step["context"])

    return {
        "question": question,
        "route": route,
        "context": step["context"],
        "answer": answer,
        "sources": step["sources"],
        "tools_used": step["tools_used"],
    }
