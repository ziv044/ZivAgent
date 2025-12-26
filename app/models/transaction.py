"""
Transaction model for ZivAgent finance tracking.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel, Field
import uuid


class TransactionType(str, Enum):
    """Types of transactions."""
    INCOME = "income"
    EXPENSE = "expense"
    TRANSFER = "transfer"


class TransactionSource(str, Enum):
    """Source of transaction data."""
    MANUAL = "manual"
    BANK_IMPORT = "bank_import"
    CREDIT_IMPORT = "credit_import"
    RECURRING = "recurring"


class Category(BaseModel):
    """Transaction category."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    parent_id: Optional[str] = None  # For subcategories
    icon: Optional[str] = None
    budget_limit: Optional[float] = None
    user_id: str


class Transaction(BaseModel):
    """Transaction model."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str

    # Core transaction data
    amount: float
    currency: str = "ILS"
    transaction_type: TransactionType

    # Categorization
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    subcategory: Optional[str] = None

    # Description
    description: str
    merchant: Optional[str] = None

    # Timing
    transaction_date: datetime
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    # Source
    source: TransactionSource = TransactionSource.MANUAL
    source_account: Optional[str] = None

    # Metadata
    tags: List[str] = Field(default_factory=list)
    notes: Optional[str] = None
    is_recurring: bool = False
    recurring_id: Optional[str] = None

    # AI features
    auto_categorized: bool = False
    confidence_score: Optional[float] = None
    user_corrected: bool = False


class TransactionCreate(BaseModel):
    """Schema for creating a transaction."""
    amount: float
    currency: str = "ILS"
    transaction_type: TransactionType
    category_name: Optional[str] = None
    description: str
    merchant: Optional[str] = None
    transaction_date: datetime
    tags: List[str] = Field(default_factory=list)
    notes: Optional[str] = None


class TransactionUpdate(BaseModel):
    """Schema for updating a transaction."""
    amount: Optional[float] = None
    category_name: Optional[str] = None
    description: Optional[str] = None
    merchant: Optional[str] = None
    transaction_date: Optional[datetime] = None
    tags: Optional[List[str]] = None
    notes: Optional[str] = None


class FinancialSummary(BaseModel):
    """Financial summary for a period."""
    user_id: str
    period: str  # monthly, weekly, yearly
    period_start: datetime
    period_end: datetime

    total_income: float = 0.0
    total_expenses: float = 0.0
    net_savings: float = 0.0

    expenses_by_category: Dict[str, float] = Field(default_factory=dict)
    top_merchants: List[Dict[str, Any]] = Field(default_factory=list)

    # Trends
    vs_previous_period: Dict[str, float] = Field(default_factory=dict)
    projected_month_end: Optional[float] = None
