"""
Daily Log Node - Task Management Sub-Agent.

This module implements the Draft Lifecycle for task management:
1. CREATE: Initialize new draft from user input
2. REFINE: Update draft based on corrections
3. COMMIT: Persist to MockDB (INSERT or UPDATE)
4. CANCEL: Discard draft and release lock

Also handles Recall & Hydrate for editing existing records.
"""

from pathlib import Path

from langchain_core.messages import HumanMessage

from ..core import AtomicUnit
from ..state import AgentState, clear_draft_state
from ..schemas.intents import DraftAction
from ..schemas.daily_log import TaskExtraction, TaskRefinement, TaskDraft
from ..mock_db import db


# Prompts directory
prompts_dir = Path(__file__).parent.parent / "prompts"

# Create AtomicUnits for daily log operations
task_extractor = AtomicUnit(
    template_name="task_extraction.j2",
    output_schema=TaskExtraction,
    temperature=0.3,
    prompts_dir=prompts_dir,
)

task_refiner = AtomicUnit(
    template_name="task_refinement.j2",
    output_schema=TaskRefinement,
    temperature=0.3,
    prompts_dir=prompts_dir,
)

draft_action_detector = AtomicUnit(
    template_name="draft_action.j2",
    output_schema=DraftAction,
    temperature=0.2,
    prompts_dir=prompts_dir,
)


def daily_log_node(state: AgentState) -> dict:
    """
    Daily Log Sub-Agent: Implements the Draft Lifecycle.
    
    Flow:
    1. Detect action (create/refine/commit/cancel)
    2. Execute action
    3. Return confirmation or updated state
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state dict
    """
    # Extract the last user message
    messages = state.get("messages", [])
    if not messages:
        return {"final_response": "What task do you want to log?"}
    
    last_message = messages[-1]
    if not isinstance(last_message, HumanMessage):
        return {}
    
    user_message = last_message.content
    active_draft = state.get("active_draft")
    record_id = state.get("record_id")
    
    print(f"\n📝 [DAILY LOG] Processing message...")
    print(f"   Has Draft: {active_draft is not None}")
    print(f"   Record ID: {record_id}")
    
    # Priority check: If we have an edit_query (from orchestrator) and no active draft, trigger Recall
    edit_query = state.get("edit_query")
    if edit_query and not active_draft:
        return recall_and_hydrate(state, edit_query)
        
    # Detect what action user wants
    action = _detect_action(user_message, active_draft, record_id)
    print(f"   Detected Action: {action.action}")
    
    # Execute the action
    if action.action == "create":
        return _handle_create(user_message)
    
    elif action.action == "refine":
        return _handle_refine(user_message, active_draft, record_id)
    
    elif action.action == "commit":
        return _handle_commit(active_draft, record_id)
    
    elif action.action == "cancel":
        return _handle_cancel()
        
    elif action.action == "list":
        return _handle_list()
    
    # Fallback
    return {"final_response": "I don't understand. Do you want to create a new task or edit the current one?"}


def _detect_action(user_message: str, active_draft: dict | None, record_id: str | None) -> DraftAction:
    """Detect what action the user wants to take."""
    
    # Quick keyword checks for common actions (avoid LLM call)
    msg_lower = user_message.lower().strip()
    
    # Commit keywords
    commit_keywords = ["done", "ok", "save", "confirm", "yes", "finish"]
    if any(msg_lower == kw or msg_lower.startswith(kw + " ") for kw in commit_keywords):
        return DraftAction(action="commit", extracted_fields={}, user_confirmation="")
    
    # Cancel keywords
    cancel_keywords = ["cancel", "stop", "discard", "abort", "no", "exit"]
    if any(msg_lower == kw or msg_lower.startswith(kw + " ") for kw in cancel_keywords):
        return DraftAction(action="cancel", extracted_fields={}, user_confirmation="")
    
    # List keywords
    list_keywords = ["list", "show", "view", "display"]
    if any(msg_lower == kw or msg_lower.startswith(kw + " ") for kw in list_keywords):
        return DraftAction(action="list", extracted_fields={}, user_confirmation="")
    
    # If no draft exists, it's a create
    if not active_draft:
        return DraftAction(action="create", extracted_fields={}, user_confirmation="")
    
    # If draft exists, use LLM to distinguish between Refine, Commit, or Cancel
    # (since keywords might miss semantic variations like "Don't do it anymore")
    print("   → Detecting action via LLM...")
    try:
        return draft_action_detector.run({
            "user_message": user_message,
            "draft": active_draft,
        })
    except Exception as e:
        print(f"   ⚠️ Action detection error: {e}, falling back to refine")
        return DraftAction(action="refine", extracted_fields={}, user_confirmation="")


def _handle_create(user_message: str) -> dict:
    """Handle CREATE action: Initialize new draft."""
    print("   → Creating new draft...")
    
    try:
        # Extract task info using AtomicUnit
        extraction = task_extractor.run({"user_message": user_message})
        
        # Create draft
        draft = TaskDraft(
            title=extraction.title,
            priority=extraction.priority or "normal",
            notes=extraction.notes,
            tags=extraction.tags,
        )
        
        # Format confirmation message
        response = _format_draft_confirmation(draft, is_new=True)
        
        return {
            "active_intent": "daily_log",  # Keep locked
            "active_draft": draft.to_dict(),
            "record_id": None,  # New record
            "final_response": response,
        }
    
    except Exception as e:
        print(f"   ⚠️ Extraction error: {e}")
        return {
            "final_response": f"Sorry, I didn't catch that. Could you be more specific?\nExample: 'Log task: Review PR for auth feature'",
        }


def _handle_refine(user_message: str, active_draft: dict, record_id: str | None) -> dict:
    """Handle REFINE action: Update existing draft."""
    print("   → Refining draft...")
    
    try:
        # Get refinement using AtomicUnit
        refinement = task_refiner.run({
            "user_message": user_message,
            "draft": active_draft,
        })
        
        # Apply updates
        updated_draft = {**active_draft, **refinement.updated_fields}
        draft = TaskDraft.from_dict(updated_draft)
        
        # Format confirmation
        response = _format_draft_confirmation(draft, is_new=False, changes=refinement.summary)
        
        return {
            "active_intent": "daily_log",
            "active_draft": draft.to_dict(),
            "record_id": record_id,
            "final_response": response,
        }
    
    except Exception as e:
        print(f"   ⚠️ Refinement error: {e}")
        return {
            "final_response": "Sorry, I didn't understand the change. What do you want to update?\nExample: 'Change priority to high'",
        }


def _handle_commit(active_draft: dict | None, record_id: str | None) -> dict:
    """Handle COMMIT action: Save to MockDB."""
    print("   → Committing draft...")
    
    if not active_draft:
        return {
            "final_response": "⚠️ No draft to save. You need to create a task first.",
        }
    
    try:
        if record_id:
            # UPDATE existing record
            db.update("tasks", record_id, active_draft)
            response = f"💾 Task updated successfully!\n  - ID: {record_id}\n  - Title: {active_draft.get('title', 'N/A')}"
            print(f"   → Updated record: {record_id}")
        else:
            # INSERT new record
            new_id = db.insert("tasks", active_draft)
            response = f"💾 Task saved successfully!\n  - ID: {new_id}\n  - Title: {active_draft.get('title', 'N/A')}"
            print(f"   → Inserted new record: {new_id}")
        
        # Clear state after commit
        return {
            **clear_draft_state(None),
            "final_response": response + "\n\nAnything else?",
        }
    
    except Exception as e:
        print(f"   ⚠️ Commit error: {e}")
        return {
            "final_response": f"⚠️ Error saving task: {e}",
        }


def _handle_cancel() -> dict:
    """Handle CANCEL action: Discard draft."""
    print("   → Cancelling draft...")
    
    return {
        **clear_draft_state(None),
        "final_response": "❌ Cancelled. Draft discarded, nothing saved.\n\nAnything else?",
    }


def _handle_list() -> dict:
    """Handle LIST action: Show recent tasks."""
    print("   → Listing tasks...")
    
    tasks = db.list_recent("tasks", limit=10)
    
    if not tasks:
        return {
            "final_response": "📭 No tasks found.",
        }
        
    lines = ["📋 Recent tasks:"]
    for i, task in enumerate(tasks, 1):
        status_icon = "✅" if task.get("status") == "completed" else "⏳"
        lines.append(f"{i}. {status_icon} [{task['id']}] {task.get('title')} ({task.get('priority')})")
        
    lines.append("\nDo you want to view details or edit any task?")
    
    return {
        "active_intent": "daily_log", # Keep sticky
        "final_response": "\n".join(lines),
    }


def _format_draft_confirmation(draft: TaskDraft, is_new: bool, changes: str = None) -> str:
    """Format a draft confirmation message."""
    
    emoji = "✅" if is_new else "📝"
    action = "Task recorded" if is_new else "Updated"
    
    lines = [
        f"{emoji} {action}:",
        f"  - Title: {draft.title}",
        f"  - Priority: {draft.priority.capitalize()}",
        f"  - Status: {draft.status.capitalize()}",
    ]
    
    if draft.notes:
        lines.append(f"  - Notes: {draft.notes}")
    
    if draft.tags:
        lines.append(f"  - Tags: {', '.join(draft.tags)}")
    
    if changes:
        lines.append(f"\n📌 Changes: {changes}")
    
    lines.append("\nSay 'done' to save, or continue editing.")
    
    return "\n".join(lines)


def recall_and_hydrate(state: AgentState, query: str) -> dict:
    """
    Recall & Hydrate: Load existing record into draft for editing.
    
    Args:
        state: Current agent state
        query: Search query to find the record
        
    Returns:
        Updated state with hydrated draft
    """
    print(f"\n🔍 [DAILY LOG] Recall & Hydrate: {query}")
    
    # Search for matching records
    results = db.search("tasks", query)
    
    # Also try getting most recent if no match
    if not results:
        results = db.list_recent("tasks", limit=1)
    
    if not results:
        return {
            "final_response": "🔍 No matching task found. Do you want to create a new one?",
            "edit_query": None,  # CLEAR QUERY
        }
    
    # Take the first/most relevant result
    record = results[0]
    record_id = record["id"]
    
    # Hydrate: Load into active_draft
    draft_data = {
        "title": record.get("title", ""),
        "priority": record.get("priority", "normal"),
        "status": record.get("status", "pending"),
        "notes": record.get("notes"),
        "tags": record.get("tags", []),
    }
    
    print(f"   → Hydrated record: {record_id}")
    
    response = f"🔍 Found task:\n  - ID: {record_id}\n  - Title: {draft_data['title']}\n  - Priority: {draft_data['priority'].capitalize()}\n\nOpen for editing. What do you want to change?"
    
    return {
        "active_intent": "daily_log",
        "active_draft": draft_data,
        "record_id": record_id,
        "final_response": response,
        "edit_query": None,  # CLEAR QUERY
    }
