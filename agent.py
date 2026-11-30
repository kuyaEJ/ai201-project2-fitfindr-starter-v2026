"""
The FitFindr planning loop.

This is the file that makes FitFindr an agent rather than a script. It decides
which tool to run next based on what the last one returned.

If your loop calls all three tools no matter what comes back, you have a list
of function calls. A loop looks at the last result before it picks the next
step. **That branch is the graded part of this unit.**

Build and test your three tools in `tools.py` first. Then come here.

    python agent.py          runs both example paths below
"""

import config
import trace
import audit
from tools import search_listings, suggest_outfit, create_fit_card
from generate import ModelUnavailable
import re


# ── session state ─────────────────────────────────────────────────────────────

def new_session(query: str, wardrobe: dict) -> dict:
    """
    A fresh session for one user interaction.

    The session is the single source of truth for a run. Every tool result goes
    in here, and the next tool reads it back out.

    You could pass values straight from one call to the next. It would work,
    and you would not be able to test it — you can't print a variable you have
    already overwritten. Going through the session is what makes the state
    visible, and unit 4 has you write a criterion about exactly that.

    Add fields if you need them.
    """
    return {
        "query": query,              # what the user typed
        "parsed": {},                # description / size / max_price you pulled out of it
        "search_results": [],        # everything search_listings returned
        "selected_item": None,       # the one you chose — goes into suggest_outfit
        "wardrobe": wardrobe,        # the user's wardrobe
        "outfit_suggestion": None,   # what suggest_outfit returned
        "fit_card": None,            # what create_fit_card returned
        "error": None,               # set when the run ended early
    }

# Helper query parser using regex (no additional LLM latency required)
def parse_query(query: str) -> dict:
    query_lower = query.lower()
    
    price_pattern = re.compile(r'\$\s*\d+(?:\.\d{2})?')
    size_pattern = re.compile(
        r'\b(?:extra\s+small|extra\s+large|small|medium|large|one\s+size|'
        r'(?:x{1,3}[sl]|[sml]|\d+xl)/(?:x{1,3}[sl]|[sml]|\d+xl)|'
        r'(?:x{1,3}[sl]|[sml]|\d+xl)|w\d{2})\b', 
        re.IGNORECASE
    )
    
    # Extract max price (e.g., "under $30", "under 30", "max $25")
    price_match = re.search(price_pattern, query_lower)
    price_match = price_match.group() if price_match else 0.0
    price_match = price_match.replace("$", "").strip() if price_match else 0.0
    max_price = float(price_match) if price_match else None
    
    # Extract common clothing sizes
    size_match = re.search(size_pattern, query_lower)
    size = size_match.group().strip() if size_match else ""
    # Clean description by stripping price and size patterns
    desc = query_lower
    if price_match:
        desc = desc.replace("$", "")
        desc = desc.replace(price_match, "")
    if size_match:
        desc = desc.replace(size_match.group(0), "")
    desc = re.sub(r'\b(in|under|below|size|max)\b', '', desc).strip()
    return {
        "description": desc,
        "size": size,
        "max_price": max_price
    }


# ── planning loop ─────────────────────────────────────────────────────────────

def run_agent(query: str, wardrobe: dict) -> dict:
    """
    Run the loop once and return the finished session.

    Args:
        query:    what the user asked for, in plain language
                  (e.g. "vintage graphic tee under $30, size M").
        wardrobe: a wardrobe dict — get_example_wardrobe() or
                  get_empty_wardrobe() from utils/data_loader.py.

    Returns:
        The session dict. **Check session["error"] first** — if it isn't None,
        the run ended early and the later fields will still be None.

    ─────────────────────────────────────────────────────────────────────────
    TODO — build this, following the branch rule you wrote in Milestone 2.

      1. Start a session with new_session().

      2. Count the times round the loop, and call trace.check_iterations(count)
         on each one before you go again. It raises when the count passes
         MAX_ITERATIONS in config.py — see trace.py.

      3. Parse the query into a description, a size, and a max_price. Regex,
         string splitting, or asking the model are all fine — say which you
         chose in your README. Put the result in session["parsed"].

      4. Call search_listings() with what you parsed.
         Put the results in session["search_results"].

         ⚠️ THIS IS THE BRANCH. If nothing came back:
              - put a message in session["error"] saying what the user could
                change — "No results" is not that message
              - return the session
              - do NOT call suggest_outfit with nothing

      5. Choose an item — the first result is fine. Put it in
         session["selected_item"].

      6. Call suggest_outfit() with the selected item and the wardrobe.
         Put the result in session["outfit_suggestion"].

      7. Call create_fit_card() with the outfit and the item.
         Put the result in session["fit_card"].

      8. Return the session.

      python -c "from agent import run_agent; from utils.data_loader import get_example_wardrobe, load_listings; print(run_agent('', get_example_wardrobe()))"

    ─────────────────────────────────────────────────────────────────────────
    IN UNIT 4 you come back and add two things:

      • Trace calls. One per step. `trace.step("search_listings", inputs=...,
        returned=...)` — see trace.py. Your README needs the output.

      • A handler for ModelUnavailable, so a bad key produces a message rather
        than a stack trace. The import is already at the top of this file.
    """
    session = new_session(query, wardrobe)
    iteration_count = 0

    try:
        # Step 1: Iteration Check
        iteration_count += 1
        trace.check_iterations(iteration_count)

        # Step 2: Parse Query
        session["parsed"] = parse_query(query)
        trace.step("parse_query", inputs={"query": query}, returned=session["parsed"])


        # Step 3: Search Listings
        # Extract parsed components for search_listings(query, size_filter, max_price)
        search_query = session["parsed"].get("description")
        size_filter = session["parsed"].get("size")
        max_price = session["parsed"].get("max_price")
        if not search_query:
            session["error"] = (
                f"No items matching search for empty query"
                f"\nPlease enter a non-empty search requirement"
            )
            return session
        
        from mcp_client import call_tool
        results = audit.call_tool(
            "search_listings",
            {"description": search_query, "size": size_filter, "max_price": max_price},
            lambda: call_tool("search_listings", {
                "description": search_query,
                "size": size_filter,
                "max_price": max_price,
            }),
            lambda found: {
                "result_count": len(found),
                "item_ids": [item.get("id") for item in found if isinstance(item, dict)],
            },
        )


        session["search_results"] = results

        trace.step(
            "search_listings", 
            inputs={"query": search_query, "size_filter": size_filter, "max_price": max_price}, 
            returned=f"Found {len(results)} items"
        )

        # Step 4: THE BRANCH (Guard against empty search results)
        if not results:
            price_msg = f" under ${max_price:.2f}" if max_price is not None else ""
            size_msg = f" in size {size_filter}" if size_filter else ""
            session["error"] = (
                f"No items matched your search for '{search_query}'{size_msg}{price_msg}. "
                f"Try loosening your price cap, broadening your search terms, or checking for other sizes."
            )
            return session

        # Step 5: Select Item (Grab top listing dict directly)
        first_result = session["search_results"][0]

        session["selected_item"] = first_result

        # Trace step
        item_title = session["selected_item"].get("title", "Unknown Item")
        item_price = session["selected_item"].get("price", 0.0)
        item_platform = session["selected_item"].get("platform", "")
        item_size = session["selected_item"].get("size", "")

        trace.step(
            "select_item",
            inputs={"results_count": len(results)},
            returned=f"{item_title} (${item_price}, {item_size}, {item_platform})"
        )

        # Step 6: Suggest Outfit
        wardrobe_items = wardrobe.get("items", [])
        session["outfit_suggestion"] = audit.call_tool(
            "suggest_outfit",
            {
                "item_id": session["selected_item"].get("id"),
                "item_title": session["selected_item"].get("title"),
                "wardrobe_items": len(wardrobe_items)
                if isinstance(wardrobe_items, list)
                else None,
            },
            lambda: suggest_outfit(session["selected_item"], wardrobe),
            lambda suggestion: {"characters": len(suggestion)},
        )
        outfit = session["outfit_suggestion"]
        trace.step("suggest_outfit", inputs={"item_id": session["selected_item"].get("id")}, returned=outfit[:50] + "...")
        
        
        title_session = session["selected_item"].get("title", "")
        price_session = session["selected_item"].get("price", 0)
        platform_session = session["selected_item"].get("platform", "")
        size_session = session["selected_item"].get("size", "")
        if item_title + str(item_price) + item_size + item_platform != title_session + str(price_session) + size_session + platform_session:
            session["error"] = (
                "Failed acceptance criteria 3 this run. "
                "Session item metadata fields isn't matching with the first result. "
                "Try verifying that the session[\"selected_item\"] was updated."
            )
            return session

        # Step 7: Create Fit Card
        session["fit_card"] = audit.call_tool(
            "create_fit_card",
            {
                "item_id": session["selected_item"].get("id"),
                "item_title": session["selected_item"].get("title"),
                "item_price": session["selected_item"].get("price"),
                "platform": session["selected_item"].get("platform"),
                "outfit_characters": len(outfit),
            },
            lambda: create_fit_card(outfit, session["selected_item"]),
            lambda card: {
                "characters": len(card),
                "includes_item_title": session["selected_item"].get("title", "").casefold()
                in card.casefold(),
                "includes_price": str(session["selected_item"].get("price", "")) in card,
                "includes_platform": session["selected_item"].get("platform", "").casefold()
                in card.casefold(),
            },
        )

        fit_card = session["fit_card"]
        trace.step("create_fit_card", inputs={"item_id": session["selected_item"].get("id")}, returned=fit_card[:50] + "...")

    except ModelUnavailable as e:
        # Gracefully capture network or API issues without crashing the process
        session["error"] = f"Model service unavailable: {e}"
        trace.step("model_error", inputs={"query": query}, returned=str(e))

    return session


# ── running it directly ───────────────────────────────────────────────────────

def _show(session: dict) -> None:
    if session["error"]:
        print(f"  stopped: {session['error']}")
        print(f"  fit_card is {session['fit_card']!r} — it should still be None here")
        return

    item = session["selected_item"] or {}
    print(f"  found:    {item.get('title')} — ${item.get('price')} on {item.get('platform')}")
    print(f"  outfit:   {session['outfit_suggestion']}")
    print(f"  fit card: {session['fit_card']}")


if __name__ == "__main__":
    from utils.data_loader import get_example_wardrobe

    print("=== A query the data can match ===")
    _show(run_agent(
        query="looking for a vintage graphic tee under $30",
        wardrobe=get_example_wardrobe(),
    ))

    print("\n=== A query it can't ===")
    _show(run_agent(
        query="designer ballgown size XXS under $5",
        wardrobe=get_example_wardrobe(),
    ))

    print(
        "\nThe second one should stop before the fit card. If both paths look "
        "the same,\nthe branch isn't doing anything yet."
    )
