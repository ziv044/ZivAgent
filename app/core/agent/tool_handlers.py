"""
Tool execution handlers for agent tools.
"""

from typing import Any, Dict
from datetime import datetime
from dateutil import parser as date_parser

from app.storage.repositories import (
    reminder_repository,
    goal_repository,
    transaction_repository,
    rag_document_repository,
)
from app.models import (
    ReminderCreate, ReminderType, RecurrencePattern,
    GoalCreate, GoalType, GoalTarget, GoalProgressCreate,
    TransactionCreate, TransactionType,
    RAGDocumentCreate,
)
from app.storage.json_store import stores


async def execute_tool(tool_name: str, arguments: Dict[str, Any], user_id: str) -> Any:
    """
    Execute a tool and return the result.

    Args:
        tool_name: Name of the tool to execute
        arguments: Tool arguments
        user_id: User ID for context

    Returns:
        Tool execution result
    """
    handlers = {
        # RAG tools
        "save_user_info": handle_save_user_info,
        "search_user_knowledge": handle_search_user_knowledge,

        # Reminder tools
        "create_reminder": handle_create_reminder,
        "list_reminders": handle_list_reminders,
        "complete_reminder": handle_complete_reminder,
        "delete_reminder": handle_delete_reminder,

        # Goal tools
        "create_goal": handle_create_goal,
        "log_goal_progress": handle_log_goal_progress,
        "get_goal_status": handle_get_goal_status,

        # Finance tools
        "add_transaction": handle_add_transaction,
        "get_spending_summary": handle_get_spending_summary,
        "categorize_transaction": handle_categorize_transaction,

        # Calendar tools
        "create_calendar_event": handle_create_calendar_event,
        "get_calendar_events": handle_get_calendar_events,
    }

    handler = handlers.get(tool_name)
    if handler:
        return await handler(arguments, user_id)
    else:
        return {"error": f"Unknown tool: {tool_name}"}


# ============ RAG Handlers ============

async def handle_save_user_info(args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Save user information to RAG."""
    doc_create = RAGDocumentCreate(
        content=args["content"],
        document_type=args["document_type"],
        entities=args.get("entities", []),
        topics=args.get("topics", []),
        importance_score=args.get("importance_score", 0.5)
    )

    doc = rag_document_repository.create(doc_create, user_id)

    return {
        "success": True,
        "message": f"Saved: {args['content'][:50]}...",
        "document_id": doc.id
    }


async def handle_search_user_knowledge(args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Search user's knowledge base."""
    query = args["query"]
    top_k = args.get("top_k", 5)

    # Simple text search for now (ChromaDB will be integrated for semantic search)
    results = rag_document_repository.search_by_content(user_id, query)[:top_k]

    if not results:
        return {
            "found": False,
            "message": "No relevant information found.",
            "results": []
        }

    return {
        "found": True,
        "results": [
            {
                "content": doc.content,
                "type": doc.document_type,
                "topics": doc.topics
            }
            for doc in results
        ]
    }


# ============ Reminder Handlers ============

async def handle_create_reminder(args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Create a new reminder."""
    scheduled_at = date_parser.parse(args["scheduled_at"])

    recurrence = None
    if args.get("recurrence_frequency"):
        recurrence = RecurrencePattern(
            frequency=args["recurrence_frequency"],
            interval=args.get("recurrence_interval", 1)
        )

    reminder_create = ReminderCreate(
        title=args["title"],
        description=args.get("description"),
        scheduled_at=scheduled_at,
        reminder_type=ReminderType(args.get("reminder_type", "one_time")),
        recurrence=recurrence,
        tags=args.get("tags", [])
    )

    reminder = reminder_repository.create(reminder_create, user_id)

    return {
        "success": True,
        "message": f"Created reminder: {reminder.title}",
        "reminder_id": reminder.id,
        "scheduled_at": reminder.scheduled_at.isoformat()
    }


async def handle_list_reminders(args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """List reminders."""
    filter_type = args.get("filter", "active")
    limit = args.get("limit", 10)

    if filter_type == "active":
        reminders = reminder_repository.get_active(user_id)
    elif filter_type == "upcoming":
        reminders = reminder_repository.get_upcoming(user_id, hours=168)  # 1 week
    else:
        reminders = reminder_repository.get_all(user_id)

    reminders = reminders[:limit]

    return {
        "count": len(reminders),
        "reminders": [
            {
                "id": r.id,
                "title": r.title,
                "scheduled_at": r.scheduled_at.isoformat(),
                "type": r.reminder_type.value,
                "is_completed": r.is_completed
            }
            for r in reminders
        ]
    }


async def handle_complete_reminder(args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Complete a reminder."""
    reminder_id = args["reminder_id"]
    reminder = reminder_repository.complete(reminder_id)

    if reminder:
        return {
            "success": True,
            "message": f"Completed: {reminder.title}"
        }
    return {"success": False, "error": "Reminder not found"}


async def handle_delete_reminder(args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Delete a reminder."""
    deleted = reminder_repository.delete(args["reminder_id"])
    return {
        "success": deleted,
        "message": "Reminder deleted" if deleted else "Reminder not found"
    }


# ============ Goal Handlers ============

async def handle_create_goal(args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Create a new goal."""
    target = GoalTarget(
        metric=args["metric"],
        target_value=args["target_value"],
        current_value=args["initial_value"],
        unit=args["unit"],
        direction="decrease" if args["goal_type"] == "reduction" else "increase"
    )

    target_date = None
    if args.get("target_date"):
        target_date = date_parser.parse(args["target_date"])

    goal_create = GoalCreate(
        title=args["title"],
        description=args.get("description"),
        goal_type=GoalType(args["goal_type"]),
        target=target,
        initial_value=args["initial_value"],
        target_date=target_date,
        check_in_frequency=args.get("check_in_frequency", "daily"),
        motivation=args.get("motivation")
    )

    goal = goal_repository.create(goal_create, user_id)

    return {
        "success": True,
        "message": f"Created goal: {goal.title}",
        "goal_id": goal.id,
        "starting_at": goal.target.current_value,
        "target": goal.target.target_value,
        "unit": goal.target.unit
    }


async def handle_log_goal_progress(args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Log progress for a goal."""
    progress_create = GoalProgressCreate(
        value=args["value"],
        notes=args.get("notes"),
        mood=args.get("mood")
    )

    progress = goal_repository.log_progress(args["goal_id"], progress_create)
    goal = goal_repository.get_by_id(args["goal_id"])

    return {
        "success": True,
        "message": f"Progress logged: {args['value']} {goal.target.unit if goal else ''}",
        "current_streak": goal.current_streak if goal else 0,
        "progress_towards_goal": (
            (goal.initial_value - args["value"]) / (goal.initial_value - goal.target.target_value) * 100
            if goal and goal.target.direction == "decrease" else
            (args["value"] - goal.initial_value) / (goal.target.target_value - goal.initial_value) * 100
            if goal else 0
        )
    }


async def handle_get_goal_status(args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Get goal status."""
    goal_id = args.get("goal_id")

    if goal_id:
        goal = goal_repository.get_by_id(goal_id)
        if not goal:
            return {"error": "Goal not found"}
        goals = [goal]
    else:
        goals = goal_repository.get_active(user_id)

    return {
        "count": len(goals),
        "goals": [
            {
                "id": g.id,
                "title": g.title,
                "type": g.goal_type.value,
                "current_value": g.target.current_value,
                "target_value": g.target.target_value,
                "unit": g.target.unit,
                "streak": g.current_streak,
                "best_streak": g.best_streak,
                "status": g.status.value
            }
            for g in goals
        ]
    }


# ============ Finance Handlers ============

async def handle_add_transaction(args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Add a transaction."""
    transaction_date = datetime.now()
    if args.get("transaction_date"):
        transaction_date = date_parser.parse(args["transaction_date"])

    tx_create = TransactionCreate(
        amount=args["amount"],
        description=args["description"],
        transaction_type=TransactionType(args["transaction_type"]),
        category_name=args.get("category"),
        merchant=args.get("merchant"),
        transaction_date=transaction_date
    )

    tx = transaction_repository.create(tx_create, user_id)

    return {
        "success": True,
        "message": f"Added {args['transaction_type']}: {args['amount']}",
        "transaction_id": tx.id
    }


async def handle_get_spending_summary(args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Get spending summary."""
    period = args.get("period", "monthly")
    summary = transaction_repository.get_summary(user_id, period)

    return {
        "period": period,
        "total_income": summary.total_income,
        "total_expenses": summary.total_expenses,
        "net_savings": summary.net_savings,
        "expenses_by_category": summary.expenses_by_category,
        "top_merchants": summary.top_merchants[:5]
    }


async def handle_categorize_transaction(args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Categorize a transaction."""
    from app.models.transaction import TransactionUpdate

    tx = transaction_repository.update(
        args["transaction_id"],
        TransactionUpdate(category_name=args["category"])
    )

    if tx:
        return {
            "success": True,
            "message": f"Categorized as: {args['category']}"
        }
    return {"success": False, "error": "Transaction not found"}


# ============ Calendar Handlers ============

async def handle_create_calendar_event(args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Create a calendar event."""
    from app.models.calendar_event import CalendarEvent, EventType

    start_time = date_parser.parse(args["start_time"])
    end_time = None
    if args.get("end_time"):
        end_time = date_parser.parse(args["end_time"])

    event = CalendarEvent(
        user_id=user_id,
        title=args["title"],
        start_time=start_time,
        end_time=end_time,
        description=args.get("description"),
        event_type=EventType(args.get("event_type", "other"))
    )

    stores.calendar_events.create(event.model_dump())

    return {
        "success": True,
        "message": f"Created event: {args['title']}",
        "event_id": event.id,
        "start_time": start_time.isoformat()
    }


async def handle_get_calendar_events(args: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """Get upcoming calendar events."""
    from datetime import timedelta
    from app.models.calendar_event import CalendarEvent

    days_ahead = args.get("days_ahead", 7)
    now = datetime.now()
    cutoff = now + timedelta(days=days_ahead)

    all_events = stores.calendar_events.find(lambda x: x.get("user_id") == user_id)
    events = []

    for e in all_events:
        event = CalendarEvent(**e)
        if event.start_time >= now and event.start_time <= cutoff:
            events.append(event)

    events.sort(key=lambda x: x.start_time)

    return {
        "count": len(events),
        "events": [
            {
                "id": e.id,
                "title": e.title,
                "start_time": e.start_time.isoformat(),
                "type": e.event_type.value
            }
            for e in events[:20]
        ]
    }
