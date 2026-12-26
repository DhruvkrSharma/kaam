"""Kaam agent logic: parse LLM responses, execute tools, manage state."""
import json
import re
import uuid
import urllib.parse
from errors import ParseError
from normalize import iso_only
from prompts import get_system_prompt

# Tool definitions for Sarvam API
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "add_task",
            "description": "Create a new task",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Task title"},
                    "due": {"type": "string", "description": "Due date in ISO YYYY-MM-DD"},
                },
                "required": ["title", "due"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_task",
            "description": "Update an existing task",
            "parameters": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "description": "Task ID"},
                    "changes": {
                        "type": "object",
                        "description": "Fields to update (title, due, done)",
                    },
                },
                "required": ["id", "changes"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_tasks",
            "description": "List all current tasks",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "draft_message",
            "description": "Draft a message for WhatsApp",
            "parameters": {
                "type": "object",
                "properties": {
                    "contact": {"type": "string", "description": "Recipient name"},
                    "body": {"type": "string", "description": "Message content"},
                },
                "required": ["contact", "body"],
            },
        },
    },
]


def parse_calls(resp: dict) -> list:
    """Extract tool calls from LLM response."""
    try:
        msg = resp["choices"][0]["message"]
    except (KeyError, IndexError, TypeError) as e:
        raise ParseError(f"malformed response: {str(resp)[:200]}") from e

    # Native tool calls
    out = []
    for c in msg.get("tool_calls") or []:
        try:
            fn = c["function"]
            a = fn.get("arguments")
            out.append({
                "tool": fn["name"],
                "args": json.loads(a) if isinstance(a, str) else (a or {}),
            })
        except (KeyError, TypeError, ValueError) as e:
            raise ParseError(f"bad tool_call: {str(c)[:200]}") from e

    if out:
        return out

    # JSON fallback (if model didn't use tool calling)
    txt = (msg.get("content") or "").strip()
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        # A plain answer (greeting, question) is fine. A tool call written out as
        # text is not: showing it would look like the action had happened.
        if txt and not re.search(r"\b(add_task|update_task|list_tasks|draft_message)\s*\(", txt):
            return [{"tool": "reply", "args": {"text": txt}}]
        raise ParseError(txt[:200] or "no tool call")

    try:
        j = json.loads(m.group(0))
    except ValueError as e:
        raise ParseError(f"bad JSON: {txt[:200]}") from e

    return j if isinstance(j, list) else [j]


def wa_link(body: str) -> str:
    """Generate WhatsApp link with message body."""
    return "https://wa.me/?text=" + urllib.parse.quote(body, safe="")


def run_agent(text: str, version: str, iso: str, tasks: list, chat_fn):
    """
    Run agent on user input.
    Returns (calls, updated_tasks, messages, latency_ms, usage)
    """
    store = [dict(t) for t in tasks]

    messages = [
        {"role": "system", "content": get_system_prompt(version, iso, store)},
        {"role": "user", "content": text},
    ]

    resp, ms = chat_fn(messages, TOOLS)
    calls = parse_calls(resp)
    messages_out = []

    for c in calls:
        n = c.get("tool")
        a = c.get("args") or {}

        if n == "add_task":
            if not isinstance(a.get("title"), str) or not a["title"].strip():
                raise ParseError("empty title")
            if not iso_only(a.get("due", "")):
                raise ParseError(f"non-ISO due: {a.get('due')}")

            store.append({
                "id": "t" + uuid.uuid4().hex[:6],
                "title": a["title"].strip(),
                "due": str(a["due"]).strip(),
                "done": False,
            })

        elif n == "update_task":
            tgt = next((t for t in store if t["id"] == a.get("id")), None)
            if tgt is None:
                raise ParseError(f"unknown task id: {a.get('id')}")

            ch = {k: v for k, v in (a.get("changes") or {}).items() if k != "id"}
            if "due" in ch and not iso_only(ch["due"]):
                raise ParseError(f"non-ISO due: {ch['due']}")
            if "done" in ch and not isinstance(ch["done"], bool):
                raise ParseError("done must be a real boolean")

            tgt.update(ch)

        elif n == "list_tasks":
            # Current store is always returned in the response payload
            pass

        elif n == "reply":
            # Text for the user; tasks and drafts stay as they are
            pass

        elif n == "draft_message":
            contact = a.get("contact", "")
            body = a.get("body", "")
            if not isinstance(contact, str) or not contact.strip():
                raise ParseError("empty contact")
            if not isinstance(body, str) or not body.strip():
                raise ParseError("empty message body")
            messages_out.append({
                "id": "m" + uuid.uuid4().hex[:6],
                "contact": contact.strip(),
                "body": body.strip(),
                "wa_link": wa_link(body.strip()),
                "status": "pending",
            })

        else:
            raise ParseError(f"unknown tool: {n}")

    return calls, store, messages_out, ms, resp.get("usage", {})
