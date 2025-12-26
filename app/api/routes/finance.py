"""
Finance API endpoints for ZivAgent.
"""

from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import Optional
from datetime import datetime

from app.config import get_settings
from app.core.finance.service import finance_service
from app.models.transaction import TransactionCreate, TransactionUpdate

settings = get_settings()
router = APIRouter()


@router.get("/transactions")
async def list_transactions(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 100
):
    """
    List transactions.
    """
    user_id = settings.default_user_id

    if start_date and end_date:
        transactions = finance_service.get_by_date_range(
            user_id,
            datetime.fromisoformat(start_date),
            datetime.fromisoformat(end_date)
        )
    elif category:
        transactions = finance_service.get_by_category(user_id, category)
    else:
        transactions = finance_service.get_all(user_id)

    # Sort by date descending
    transactions.sort(key=lambda t: t.transaction_date, reverse=True)
    transactions = transactions[:limit]

    return {
        "count": len(transactions),
        "transactions": [
            {
                "id": t.id,
                "amount": t.amount,
                "currency": t.currency,
                "description": t.description,
                "category": t.category_name,
                "merchant": t.merchant,
                "transaction_type": t.transaction_type.value,
                "transaction_date": t.transaction_date.isoformat()
            }
            for t in transactions
        ]
    }


@router.post("/transactions")
async def create_transaction(data: TransactionCreate):
    """
    Create a new transaction.
    """
    transaction = finance_service.create(data, settings.default_user_id)

    return {
        "success": True,
        "transaction": {
            "id": transaction.id,
            "amount": transaction.amount,
            "description": transaction.description
        }
    }


@router.get("/transactions/{transaction_id}")
async def get_transaction(transaction_id: str):
    """
    Get a specific transaction.
    """
    transaction = finance_service.get_by_id(transaction_id)

    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")

    return {
        "id": transaction.id,
        "amount": transaction.amount,
        "currency": transaction.currency,
        "description": transaction.description,
        "category": transaction.category_name,
        "merchant": transaction.merchant,
        "transaction_type": transaction.transaction_type.value,
        "transaction_date": transaction.transaction_date.isoformat(),
        "source": transaction.source.value,
        "tags": transaction.tags,
        "notes": transaction.notes,
        "auto_categorized": transaction.auto_categorized,
        "user_corrected": transaction.user_corrected,
        "created_at": transaction.created_at.isoformat()
    }


@router.put("/transactions/{transaction_id}")
async def update_transaction(transaction_id: str, updates: TransactionUpdate):
    """
    Update a transaction.
    """
    transaction = finance_service.update(transaction_id, updates)

    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")

    return {
        "success": True,
        "transaction": {
            "id": transaction.id,
            "amount": transaction.amount,
            "category": transaction.category_name
        }
    }


@router.delete("/transactions/{transaction_id}")
async def delete_transaction(transaction_id: str):
    """
    Delete a transaction.
    """
    deleted = finance_service.delete(transaction_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Transaction not found")

    return {"success": True, "message": "Transaction deleted"}


@router.post("/import")
async def import_transactions(file: UploadFile = File(...)):
    """
    Import transactions from a CSV file.
    """
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    content = await file.read()
    csv_content = content.decode('utf-8')

    result = finance_service.import_from_csv(
        settings.default_user_id,
        csv_content
    )

    return result


@router.get("/summary")
async def get_summary(period: str = "monthly"):
    """
    Get financial summary.

    Period options: weekly, monthly, yearly
    """
    summary = finance_service.get_summary(settings.default_user_id, period)

    return {
        "period": period,
        "period_start": summary.period_start.isoformat(),
        "period_end": summary.period_end.isoformat(),
        "total_income": summary.total_income,
        "total_expenses": summary.total_expenses,
        "net_savings": summary.net_savings,
        "expenses_by_category": summary.expenses_by_category,
        "top_merchants": summary.top_merchants
    }


@router.get("/categories")
async def get_categories():
    """
    Get all transaction categories.
    """
    categories = finance_service.get_categories(settings.default_user_id)

    return {
        "count": len(categories),
        "categories": categories
    }


@router.get("/spending-by-category")
async def get_spending_by_category(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
):
    """
    Get spending breakdown by category.
    """
    start = datetime.fromisoformat(start_date) if start_date else None
    end = datetime.fromisoformat(end_date) if end_date else None

    spending = finance_service.get_spending_by_category(
        settings.default_user_id,
        start,
        end
    )

    return {
        "spending_by_category": spending,
        "total": sum(spending.values())
    }


@router.get("/monthly-trend")
async def get_monthly_trend(months: int = 6):
    """
    Get monthly income/expense trend.
    """
    trend = finance_service.get_monthly_trend(settings.default_user_id, months)

    return {
        "months": months,
        "trend": trend
    }


@router.get("/stats")
async def get_finance_stats():
    """
    Get finance statistics.
    """
    stats = finance_service.get_stats(settings.default_user_id)
    return stats
