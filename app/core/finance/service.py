"""
Finance service for business logic.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import csv
import io

from app.storage.repositories import transaction_repository
from app.models.transaction import (
    Transaction, TransactionCreate, TransactionUpdate,
    TransactionType, TransactionSource, FinancialSummary
)


class FinanceService:
    """Business logic for finance management."""

    def __init__(self):
        self.repo = transaction_repository

    def get_all(self, user_id: str) -> List[Transaction]:
        """Get all transactions for a user."""
        return self.repo.get_all(user_id)

    def get_by_id(self, transaction_id: str) -> Optional[Transaction]:
        """Get a specific transaction."""
        return self.repo.get_by_id(transaction_id)

    def get_by_date_range(
        self,
        user_id: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[Transaction]:
        """Get transactions within a date range."""
        return self.repo.get_by_date_range(user_id, start_date, end_date)

    def get_by_category(self, user_id: str, category: str) -> List[Transaction]:
        """Get transactions by category."""
        return self.repo.get_by_category(user_id, category)

    def create(self, data: TransactionCreate, user_id: str) -> Transaction:
        """Create a new transaction."""
        return self.repo.create(data, user_id)

    def update(self, transaction_id: str, updates: TransactionUpdate) -> Optional[Transaction]:
        """Update a transaction."""
        return self.repo.update(transaction_id, updates)

    def delete(self, transaction_id: str) -> bool:
        """Delete a transaction."""
        return self.repo.delete(transaction_id)

    def get_summary(
        self,
        user_id: str,
        period: str = "monthly",
        start_date: Optional[datetime] = None
    ) -> FinancialSummary:
        """Get financial summary for a period."""
        return self.repo.get_summary(user_id, period, start_date)

    def get_categories(self, user_id: str) -> List[str]:
        """Get all categories used by the user."""
        return self.repo.get_categories(user_id)

    def import_from_csv(
        self,
        user_id: str,
        csv_content: str,
        source: TransactionSource = TransactionSource.BANK_IMPORT
    ) -> Dict[str, Any]:
        """
        Import transactions from CSV content.

        Expected columns: date, description, amount, type (optional), category (optional)
        """
        imported = 0
        errors = []
        duplicates = 0

        try:
            reader = csv.DictReader(io.StringIO(csv_content))

            for row_num, row in enumerate(reader, start=2):
                try:
                    # Parse date
                    date_str = row.get('date', row.get('Date', ''))
                    if not date_str:
                        errors.append(f"Row {row_num}: Missing date")
                        continue

                    try:
                        transaction_date = datetime.strptime(date_str, '%Y-%m-%d')
                    except ValueError:
                        try:
                            transaction_date = datetime.strptime(date_str, '%d/%m/%Y')
                        except ValueError:
                            errors.append(f"Row {row_num}: Invalid date format")
                            continue

                    # Parse amount
                    amount_str = row.get('amount', row.get('Amount', '0'))
                    amount = float(amount_str.replace(',', '').replace('$', '').replace('₪', ''))

                    # Parse description
                    description = row.get('description', row.get('Description', 'Unknown'))

                    # Determine transaction type
                    tx_type = TransactionType.EXPENSE
                    if amount > 0:
                        type_str = row.get('type', row.get('Type', '')).lower()
                        if 'income' in type_str or 'credit' in type_str:
                            tx_type = TransactionType.INCOME
                    else:
                        amount = abs(amount)

                    # Category
                    category = row.get('category', row.get('Category', None))

                    # Merchant
                    merchant = row.get('merchant', row.get('Merchant', None))

                    # Create transaction
                    tx_create = TransactionCreate(
                        amount=amount,
                        description=description,
                        transaction_type=tx_type,
                        category_name=category,
                        merchant=merchant,
                        transaction_date=transaction_date
                    )

                    tx = self.repo.create(tx_create, user_id)

                    # Update with source
                    self.repo.update(tx.id, TransactionUpdate())
                    imported += 1

                except Exception as e:
                    errors.append(f"Row {row_num}: {str(e)}")

        except Exception as e:
            errors.append(f"CSV parsing error: {str(e)}")

        return {
            "imported": imported,
            "duplicates": duplicates,
            "errors": errors
        }

    def categorize_transaction(
        self,
        transaction_id: str,
        category: str
    ) -> Optional[Transaction]:
        """Categorize or re-categorize a transaction."""
        return self.repo.update(
            transaction_id,
            TransactionUpdate(category_name=category)
        )

    def get_spending_by_category(
        self,
        user_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, float]:
        """Get spending breakdown by category."""
        if end_date is None:
            end_date = datetime.now()
        if start_date is None:
            start_date = end_date - timedelta(days=30)

        transactions = self.get_by_date_range(user_id, start_date, end_date)

        spending = {}
        for tx in transactions:
            if tx.transaction_type == TransactionType.EXPENSE:
                category = tx.category_name or "Uncategorized"
                spending[category] = spending.get(category, 0) + tx.amount

        return spending

    def get_monthly_trend(
        self,
        user_id: str,
        months: int = 6
    ) -> List[Dict[str, Any]]:
        """Get monthly income/expense trend."""
        now = datetime.now()
        trends = []

        for i in range(months - 1, -1, -1):
            # Calculate month start/end
            month_start = (now - timedelta(days=30 * i)).replace(day=1)
            if i == 0:
                month_end = now
            else:
                month_end = (now - timedelta(days=30 * (i - 1))).replace(day=1) - timedelta(days=1)

            transactions = self.get_by_date_range(user_id, month_start, month_end)

            income = sum(
                tx.amount for tx in transactions
                if tx.transaction_type == TransactionType.INCOME
            )
            expenses = sum(
                tx.amount for tx in transactions
                if tx.transaction_type == TransactionType.EXPENSE
            )

            trends.append({
                "month": month_start.strftime("%Y-%m"),
                "month_name": month_start.strftime("%B"),
                "income": income,
                "expenses": expenses,
                "net": income - expenses
            })

        return trends

    def get_stats(self, user_id: str) -> Dict[str, Any]:
        """Get finance statistics for a user."""
        all_tx = self.get_all(user_id)
        summary = self.get_summary(user_id, "monthly")

        return {
            "total_transactions": len(all_tx),
            "categories_used": len(self.get_categories(user_id)),
            "monthly_summary": {
                "income": summary.total_income,
                "expenses": summary.total_expenses,
                "net": summary.net_savings
            },
            "top_expense_categories": dict(
                sorted(
                    summary.expenses_by_category.items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:5]
            )
        }


# Singleton instance
finance_service = FinanceService()
