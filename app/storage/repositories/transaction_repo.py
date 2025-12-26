"""
Transaction repository for data access.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from collections import defaultdict

from app.storage.json_store import stores
from app.models.transaction import (
    Transaction, TransactionCreate, TransactionUpdate,
    TransactionType, FinancialSummary
)


class TransactionRepository:
    """Repository for Transaction entity."""

    def __init__(self):
        self.store = stores.transactions

    def get_by_id(self, id: str) -> Optional[Transaction]:
        """Get transaction by ID."""
        data = self.store.get_by_id(id)
        return Transaction(**data) if data else None

    def get_all(self, user_id: str) -> List[Transaction]:
        """Get all transactions for a user."""
        data = self.store.find(lambda x: x.get('user_id') == user_id)
        return [Transaction(**item) for item in data]

    def get_by_date_range(
        self,
        user_id: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[Transaction]:
        """Get transactions within a date range."""
        data = self.store.find(lambda x: x.get('user_id') == user_id)
        transactions = [Transaction(**item) for item in data]
        return [
            t for t in transactions
            if start_date <= t.transaction_date <= end_date
        ]

    def get_by_category(self, user_id: str, category_name: str) -> List[Transaction]:
        """Get transactions by category."""
        data = self.store.find(
            lambda x: x.get('user_id') == user_id and
                      x.get('category_name') == category_name
        )
        return [Transaction(**item) for item in data]

    def create(self, data: TransactionCreate, user_id: str) -> Transaction:
        """Create a new transaction."""
        transaction = Transaction(user_id=user_id, **data.model_dump())
        self.store.create(transaction.model_dump())
        return transaction

    def create_many(self, transactions: List[TransactionCreate], user_id: str) -> List[Transaction]:
        """Create multiple transactions (for imports)."""
        created = []
        for data in transactions:
            transaction = Transaction(user_id=user_id, **data.model_dump())
            self.store.create(transaction.model_dump())
            created.append(transaction)
        return created

    def update(self, id: str, updates: TransactionUpdate) -> Optional[Transaction]:
        """Update a transaction."""
        update_data = {k: v for k, v in updates.model_dump().items() if v is not None}
        update_data['updated_at'] = datetime.now()

        # Mark as user-corrected if category changed
        if 'category_name' in update_data:
            update_data['user_corrected'] = True

        result = self.store.update(id, update_data)
        return Transaction(**result) if result else None

    def delete(self, id: str) -> bool:
        """Delete a transaction."""
        return self.store.delete(id)

    def get_summary(
        self,
        user_id: str,
        period: str = "monthly",
        start_date: Optional[datetime] = None
    ) -> FinancialSummary:
        """Get financial summary for a period."""
        now = datetime.now()

        # Determine date range
        if start_date is None:
            if period == "weekly":
                start_date = now - timedelta(days=7)
            elif period == "monthly":
                start_date = now.replace(day=1)
            elif period == "yearly":
                start_date = now.replace(month=1, day=1)
            else:
                start_date = now - timedelta(days=30)

        end_date = now

        transactions = self.get_by_date_range(user_id, start_date, end_date)

        # Calculate totals
        total_income = sum(
            t.amount for t in transactions
            if t.transaction_type == TransactionType.INCOME
        )
        total_expenses = sum(
            t.amount for t in transactions
            if t.transaction_type == TransactionType.EXPENSE
        )

        # Expenses by category
        expenses_by_category: Dict[str, float] = defaultdict(float)
        for t in transactions:
            if t.transaction_type == TransactionType.EXPENSE:
                category = t.category_name or "Uncategorized"
                expenses_by_category[category] += t.amount

        # Top merchants
        merchant_totals: Dict[str, float] = defaultdict(float)
        for t in transactions:
            if t.merchant and t.transaction_type == TransactionType.EXPENSE:
                merchant_totals[t.merchant] += t.amount

        top_merchants = sorted(
            [{"name": k, "total": v} for k, v in merchant_totals.items()],
            key=lambda x: x["total"],
            reverse=True
        )[:10]

        return FinancialSummary(
            user_id=user_id,
            period=period,
            period_start=start_date,
            period_end=end_date,
            total_income=total_income,
            total_expenses=total_expenses,
            net_savings=total_income - total_expenses,
            expenses_by_category=dict(expenses_by_category),
            top_merchants=top_merchants
        )

    def get_categories(self, user_id: str) -> List[str]:
        """Get unique categories used by user."""
        data = self.store.find(lambda x: x.get('user_id') == user_id)
        categories = set()
        for item in data:
            if item.get('category_name'):
                categories.add(item['category_name'])
        return sorted(list(categories))

    def count(self, user_id: str) -> int:
        """Count transactions for a user."""
        return self.store.count(lambda x: x.get('user_id') == user_id)


# Singleton instance
transaction_repository = TransactionRepository()
