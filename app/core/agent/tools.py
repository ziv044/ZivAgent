"""
Tool definitions for the Claude agent.
These are the capabilities the agent can use.
"""

from typing import List, Dict, Any

# Tool definitions in Claude's format
AGENT_TOOLS: List[Dict[str, Any]] = [
    # ============ RAG Tools ============
    {
        "name": "save_user_info",
        "description": "Save information about the user to long-term memory. Use when the user shares personal facts, preferences, or important context that should be remembered.",
        "input_schema": {
            "type": "object",
            "properties": {
                "content": {
                    "type": "string",
                    "description": "The information to save as a clear statement"
                },
                "document_type": {
                    "type": "string",
                    "enum": ["user_fact", "preference", "context", "goal_context", "finance_insight"],
                    "description": "Type of information being saved"
                },
                "entities": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Named entities mentioned (people, places, things)"
                },
                "topics": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Relevant topics for retrieval"
                },
                "importance_score": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "description": "How important is this info (0-1)"
                }
            },
            "required": ["content", "document_type"]
        }
    },
    {
        "name": "search_user_knowledge",
        "description": "Search the knowledge base for information about the user. Use before answering questions about the user's life, preferences, or history.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "What to search for"
                },
                "top_k": {
                    "type": "integer",
                    "default": 5,
                    "description": "Number of results to return"
                }
            },
            "required": ["query"]
        }
    },

    # ============ Reminder Tools ============
    {
        "name": "create_reminder",
        "description": "Create a new reminder for the user. For recurring tasks, always ask about frequency first.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Reminder title"
                },
                "description": {
                    "type": "string",
                    "description": "Additional details"
                },
                "scheduled_at": {
                    "type": "string",
                    "description": "When to remind (ISO datetime format)"
                },
                "reminder_type": {
                    "type": "string",
                    "enum": ["one_time", "recurring", "maintenance"],
                    "default": "one_time",
                    "description": "Type of reminder"
                },
                "recurrence_frequency": {
                    "type": "string",
                    "enum": ["daily", "weekly", "monthly", "yearly"],
                    "description": "For recurring reminders, how often"
                },
                "recurrence_interval": {
                    "type": "integer",
                    "default": 1,
                    "description": "Interval for recurrence (e.g., every 2 weeks)"
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tags for categorization"
                }
            },
            "required": ["title", "scheduled_at"]
        }
    },
    {
        "name": "list_reminders",
        "description": "List the user's reminders",
        "input_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "enum": ["all", "active", "upcoming", "completed"],
                    "default": "active",
                    "description": "Which reminders to show"
                },
                "limit": {
                    "type": "integer",
                    "default": 10,
                    "description": "Maximum number to return"
                }
            }
        }
    },
    {
        "name": "complete_reminder",
        "description": "Mark a reminder as completed",
        "input_schema": {
            "type": "object",
            "properties": {
                "reminder_id": {
                    "type": "string",
                    "description": "ID of the reminder to complete"
                }
            },
            "required": ["reminder_id"]
        }
    },
    {
        "name": "delete_reminder",
        "description": "Delete a reminder",
        "input_schema": {
            "type": "object",
            "properties": {
                "reminder_id": {
                    "type": "string",
                    "description": "ID of the reminder to delete"
                }
            },
            "required": ["reminder_id"]
        }
    },

    # ============ Goal Tools ============
    {
        "name": "create_goal",
        "description": "Create a new goal after discussing targets with the user",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Goal title"
                },
                "description": {
                    "type": "string",
                    "description": "Goal description"
                },
                "goal_type": {
                    "type": "string",
                    "enum": ["reduction", "increase", "habit", "milestone"],
                    "description": "Type of goal"
                },
                "metric": {
                    "type": "string",
                    "description": "What we're measuring (e.g., 'cigarettes per day')"
                },
                "initial_value": {
                    "type": "number",
                    "description": "Starting value"
                },
                "target_value": {
                    "type": "number",
                    "description": "Target to reach"
                },
                "unit": {
                    "type": "string",
                    "description": "Unit of measurement"
                },
                "target_date": {
                    "type": "string",
                    "description": "Target date (ISO format, optional)"
                },
                "check_in_frequency": {
                    "type": "string",
                    "enum": ["daily", "weekly"],
                    "default": "daily",
                    "description": "How often to check in"
                },
                "motivation": {
                    "type": "string",
                    "description": "User's motivation for this goal"
                }
            },
            "required": ["title", "goal_type", "metric", "initial_value", "target_value", "unit"]
        }
    },
    {
        "name": "log_goal_progress",
        "description": "Log progress for a goal",
        "input_schema": {
            "type": "object",
            "properties": {
                "goal_id": {
                    "type": "string",
                    "description": "ID of the goal"
                },
                "value": {
                    "type": "number",
                    "description": "Current value"
                },
                "notes": {
                    "type": "string",
                    "description": "Notes about this progress"
                },
                "mood": {
                    "type": "string",
                    "description": "How the user is feeling"
                }
            },
            "required": ["goal_id", "value"]
        }
    },
    {
        "name": "get_goal_status",
        "description": "Get current status of goals",
        "input_schema": {
            "type": "object",
            "properties": {
                "goal_id": {
                    "type": "string",
                    "description": "Specific goal ID, or omit for all active goals"
                }
            }
        }
    },

    # ============ Finance Tools ============
    {
        "name": "add_transaction",
        "description": "Add a financial transaction",
        "input_schema": {
            "type": "object",
            "properties": {
                "amount": {
                    "type": "number",
                    "description": "Transaction amount"
                },
                "description": {
                    "type": "string",
                    "description": "Description of the transaction"
                },
                "category": {
                    "type": "string",
                    "description": "Category name"
                },
                "transaction_type": {
                    "type": "string",
                    "enum": ["income", "expense", "transfer"],
                    "description": "Type of transaction"
                },
                "merchant": {
                    "type": "string",
                    "description": "Merchant name if applicable"
                },
                "transaction_date": {
                    "type": "string",
                    "description": "Date of transaction (ISO format)"
                }
            },
            "required": ["amount", "description", "transaction_type"]
        }
    },
    {
        "name": "get_spending_summary",
        "description": "Get a summary of spending",
        "input_schema": {
            "type": "object",
            "properties": {
                "period": {
                    "type": "string",
                    "enum": ["weekly", "monthly", "yearly"],
                    "default": "monthly",
                    "description": "Time period for summary"
                },
                "category": {
                    "type": "string",
                    "description": "Filter by category (optional)"
                }
            }
        }
    },
    {
        "name": "categorize_transaction",
        "description": "Categorize or re-categorize a transaction",
        "input_schema": {
            "type": "object",
            "properties": {
                "transaction_id": {
                    "type": "string",
                    "description": "ID of the transaction"
                },
                "category": {
                    "type": "string",
                    "description": "New category name"
                }
            },
            "required": ["transaction_id", "category"]
        }
    },

    # ============ Calendar Tools ============
    {
        "name": "create_calendar_event",
        "description": "Create a calendar event",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Event title"
                },
                "start_time": {
                    "type": "string",
                    "description": "Start time (ISO format)"
                },
                "end_time": {
                    "type": "string",
                    "description": "End time (ISO format)"
                },
                "description": {
                    "type": "string",
                    "description": "Event description"
                },
                "event_type": {
                    "type": "string",
                    "enum": ["reminder", "goal_check_in", "appointment", "task", "other"],
                    "default": "other"
                }
            },
            "required": ["title", "start_time"]
        }
    },
    {
        "name": "get_calendar_events",
        "description": "Get upcoming calendar events",
        "input_schema": {
            "type": "object",
            "properties": {
                "days_ahead": {
                    "type": "integer",
                    "default": 7,
                    "description": "Number of days to look ahead"
                }
            }
        }
    }
]


def get_tool_names() -> List[str]:
    """Get list of all tool names."""
    return [tool["name"] for tool in AGENT_TOOLS]


def get_tool_by_name(name: str) -> Dict[str, Any]:
    """Get a specific tool definition by name."""
    for tool in AGENT_TOOLS:
        if tool["name"] == name:
            return tool
    return None
