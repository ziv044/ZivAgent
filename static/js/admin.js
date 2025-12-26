// Admin functionality for ZivAgent

// Dashboard
async function loadDashboard() {
    try {
        // Load stats
        const statsResponse = await fetch('/api/admin/stats');
        const stats = await statsResponse.json();

        document.getElementById('reminder-count').textContent = stats.reminders.active;
        document.getElementById('goal-count').textContent = stats.goals.active;
        document.getElementById('rag-count').textContent = stats.rag.total_documents;

        const net = stats.finance.monthly_summary?.net || 0;
        document.getElementById('monthly-net').textContent = formatCurrency(net);

        // Load dashboard data
        const dashResponse = await fetch('/api/admin/dashboard');
        const dashboard = await dashResponse.json();

        // Upcoming reminders
        const remindersDiv = document.getElementById('upcoming-reminders');
        if (dashboard.upcoming_reminders.length === 0) {
            remindersDiv.innerHTML = '<p class="empty-state">No upcoming reminders</p>';
        } else {
            remindersDiv.innerHTML = dashboard.upcoming_reminders.map(r => `
                <div class="list-item">
                    <div>
                        <div class="list-item-title">${r.title}</div>
                        <div class="list-item-meta">${formatDate(r.scheduled_at)}</div>
                    </div>
                </div>
            `).join('');
        }

        // Active goals
        const goalsDiv = document.getElementById('active-goals');
        if (dashboard.active_goals.length === 0) {
            goalsDiv.innerHTML = '<p class="empty-state">No active goals</p>';
        } else {
            goalsDiv.innerHTML = dashboard.active_goals.map(g => `
                <div class="list-item">
                    <div>
                        <div class="list-item-title">${g.title}</div>
                        <div class="goal-progress">
                            <div class="goal-progress-bar" style="width: ${Math.min(100, Math.max(0, g.progress))}%"></div>
                        </div>
                    </div>
                    <span>${Math.round(g.progress)}%</span>
                </div>
            `).join('');
        }

        // Recent transactions
        const txDiv = document.getElementById('recent-transactions');
        if (dashboard.recent_transactions.length === 0) {
            txDiv.innerHTML = '<p class="empty-state">No transactions</p>';
        } else {
            txDiv.innerHTML = dashboard.recent_transactions.map(t => `
                <div class="list-item">
                    <div>
                        <div class="list-item-title">${t.description}</div>
                    </div>
                    <span class="${t.type === 'income' ? 'text-success' : 'text-danger'}">
                        ${t.type === 'income' ? '+' : '-'}${formatCurrency(t.amount)}
                    </span>
                </div>
            `).join('');
        }

    } catch (error) {
        console.error('Error loading dashboard:', error);
    }
}

// Reminders
async function loadReminders() {
    const filter = document.getElementById('reminder-filter')?.value || 'active';

    try {
        const response = await fetch(`/api/reminders?filter=${filter}`);
        const data = await response.json();

        const tbody = document.getElementById('reminders-body');

        if (data.reminders.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No reminders found</td></tr>';
            return;
        }

        tbody.innerHTML = data.reminders.map(r => `
            <tr>
                <td>${r.title}</td>
                <td>${formatDate(r.scheduled_at)}</td>
                <td>${r.reminder_type}</td>
                <td>
                    <span class="status ${r.is_completed ? 'status-completed' : 'status-active'}">
                        ${r.is_completed ? 'Completed' : 'Active'}
                    </span>
                </td>
                <td>
                    ${!r.is_completed ? `
                        <button class="btn btn-secondary" onclick="completeReminder('${r.id}')">Complete</button>
                    ` : ''}
                    <button class="btn btn-danger" onclick="deleteReminder('${r.id}')">Delete</button>
                </td>
            </tr>
        `).join('');

    } catch (error) {
        console.error('Error loading reminders:', error);
    }
}

async function completeReminder(id) {
    await fetch(`/api/reminders/${id}/complete`, { method: 'POST' });
    loadReminders();
}

async function deleteReminder(id) {
    if (!confirm('Delete this reminder?')) return;
    await fetch(`/api/reminders/${id}`, { method: 'DELETE' });
    loadReminders();
}

// Goals
async function loadGoals() {
    const filter = document.getElementById('goal-filter')?.value || 'active';

    try {
        const url = filter ? `/api/goals?status=${filter}` : '/api/goals';
        const response = await fetch(url);
        const data = await response.json();

        const grid = document.getElementById('goals-grid');

        if (data.goals.length === 0) {
            grid.innerHTML = '<p class="empty-state">No goals found</p>';
            return;
        }

        grid.innerHTML = data.goals.map(g => {
            const progress = calculateProgress(g);
            return `
                <div class="goal-card">
                    <h4>${g.title}</h4>
                    <div class="goal-progress">
                        <div class="goal-progress-bar" style="width: ${progress}%"></div>
                    </div>
                    <div class="goal-stats">
                        <span>${g.current_value} / ${g.target_value} ${g.unit}</span>
                        <span>Streak: ${g.streak} days</span>
                    </div>
                    <div style="margin-top: 1rem; display: flex; gap: 0.5rem;">
                        <button class="btn btn-primary" onclick="showLogProgressModal('${g.id}', ${g.current_value})">Log Progress</button>
                        <button class="btn btn-danger" onclick="deleteGoal('${g.id}')">Delete</button>
                    </div>
                </div>
            `;
        }).join('');

    } catch (error) {
        console.error('Error loading goals:', error);
    }
}

function calculateProgress(goal) {
    if (goal.goal_type === 'reduction') {
        return Math.min(100, Math.max(0,
            ((goal.initial_value || goal.target_value) - goal.current_value) /
            ((goal.initial_value || goal.target_value) - goal.target_value) * 100
        ));
    }
    return Math.min(100, Math.max(0,
        (goal.current_value - (goal.initial_value || 0)) /
        (goal.target_value - (goal.initial_value || 0)) * 100
    ));
}

async function deleteGoal(id) {
    if (!confirm('Delete this goal?')) return;
    await fetch(`/api/goals/${id}`, { method: 'DELETE' });
    loadGoals();
}

// Finance
async function loadFinance() {
    try {
        // Load summary
        const summaryResponse = await fetch('/api/finance/summary?period=monthly');
        const summary = await summaryResponse.json();

        document.getElementById('total-income').textContent = formatCurrency(summary.total_income);
        document.getElementById('total-expenses').textContent = formatCurrency(summary.total_expenses);
        document.getElementById('net-savings').textContent = formatCurrency(summary.net_savings);

        // Load transactions
        const txResponse = await fetch('/api/finance/transactions?limit=50');
        const txData = await txResponse.json();

        const tbody = document.getElementById('transactions-body');

        if (txData.transactions.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No transactions</td></tr>';
            return;
        }

        tbody.innerHTML = txData.transactions.map(t => `
            <tr>
                <td>${formatDate(t.transaction_date)}</td>
                <td>${t.description}</td>
                <td>${t.category || '-'}</td>
                <td class="${t.transaction_type === 'income' ? 'text-success' : 'text-danger'}">
                    ${t.transaction_type === 'income' ? '+' : '-'}${formatCurrency(t.amount)}
                </td>
                <td>
                    <button class="btn btn-danger" onclick="deleteTransaction('${t.id}')">Delete</button>
                </td>
            </tr>
        `).join('');

    } catch (error) {
        console.error('Error loading finance:', error);
    }
}

async function deleteTransaction(id) {
    if (!confirm('Delete this transaction?')) return;
    await fetch(`/api/finance/transactions/${id}`, { method: 'DELETE' });
    loadFinance();
}

// RAG Documents
async function loadDocuments() {
    const typeFilter = document.getElementById('type-filter')?.value || '';

    try {
        const url = typeFilter
            ? `/api/admin/rag/documents?document_type=${typeFilter}`
            : '/api/admin/rag/documents';
        const response = await fetch(url);
        const data = await response.json();

        const list = document.getElementById('documents-list');

        if (data.documents.length === 0) {
            list.innerHTML = '<p class="empty-state">No documents found</p>';
            return;
        }

        list.innerHTML = data.documents.map(d => `
            <div class="document-card">
                <div class="doc-type">${d.document_type}</div>
                <div class="doc-content">${d.content}</div>
                <div class="doc-meta">
                    <span>Created: ${formatDate(d.created_at)}</span>
                    <button class="btn btn-danger" style="float: right; padding: 0.25rem 0.5rem;"
                            onclick="deleteDocument('${d.id}')">Delete</button>
                </div>
            </div>
        `).join('');

    } catch (error) {
        console.error('Error loading documents:', error);
    }
}

// Utilities
function formatCurrency(amount) {
    return new Intl.NumberFormat('he-IL', {
        style: 'currency',
        currency: 'ILS'
    }).format(amount);
}

function formatDate(isoString) {
    const date = new Date(isoString);
    return date.toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function hideModal(id) {
    document.getElementById(id).classList.remove('show');
}

// Close modal on outside click
document.addEventListener('click', (e) => {
    if (e.target.classList.contains('modal')) {
        e.target.classList.remove('show');
    }
});
