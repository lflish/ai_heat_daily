// AI Heat Daily - Frontend Application
const API_BASE = window.location.origin;

// State
let keywords = [];
let tweets = [];
let tasks = [];

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    console.log('🔥 AI Heat Daily initialized');
    loadDashboardStats();
    loadKeywords();
    loadTweets();
    loadTasks();

    // Auto-refresh every 30 seconds
    setInterval(() => {
        loadDashboardStats();
        loadTweets();
    }, 30000);
});

// ==================== API Functions ====================

async function apiGet(endpoint) {
    try {
        const response = await fetch(`${API_BASE}${endpoint}`);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return await response.json();
    } catch (error) {
        console.error(`API Error (GET ${endpoint}):`, error);
        showNotification(`Failed to load data: ${error.message}`, 'error');
        return null;
    }
}

async function apiPost(endpoint, data) {
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return await response.json();
    } catch (error) {
        console.error(`API Error (POST ${endpoint}):`, error);
        showNotification(`Operation failed: ${error.message}`, 'error');
        return null;
    }
}

async function apiDelete(endpoint) {
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
            method: 'DELETE'
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return true;
    } catch (error) {
        console.error(`API Error (DELETE ${endpoint}):`, error);
        showNotification(`Delete failed: ${error.message}`, 'error');
        return false;
    }
}

// ==================== Dashboard ====================

async function loadDashboardStats() {
    const tweetsData = await apiGet('/api/tweets?limit=1000');
    const keywordsData = await apiGet('/api/keywords');
    const tasksData = await apiGet('/api/tasks/status');

    if (tweetsData) {
        document.getElementById('stat-total-tweets').textContent = tweetsData.length;

        const avgScore = tweetsData.length > 0
            ? (tweetsData.reduce((sum, t) => sum + (t.ai_analysis?.importance_score || 0), 0) / tweetsData.length).toFixed(1)
            : '0.0';
        document.getElementById('stat-avg-score').textContent = avgScore;
    }

    if (keywordsData) {
        const activeKeywords = keywordsData.filter(k => k.enabled).length;
        document.getElementById('stat-keywords').textContent = activeKeywords;
    }

    if (tasksData && tasksData.latest_task) {
        const lastScanTime = new Date(tasksData.latest_task.created_at);
        document.getElementById('stat-last-scan').textContent = formatTime(lastScanTime);
    }
}

// ==================== Keywords ====================

async function loadKeywords() {
    keywords = await apiGet('/api/keywords');
    if (!keywords) return;

    const container = document.getElementById('keywords-container');
    const filterSelect = document.getElementById('filter-keyword');

    // Render keywords
    container.innerHTML = keywords.map(k => `
        <div class="glow-card p-4">
            <div class="flex justify-between items-start mb-2">
                <div>
                    <h3 class="text-lg font-bold text-cyan-400 font-mono">${escapeHtml(k.keyword)}</h3>
                    <div class="text-xs text-gray-400 mt-1">${escapeHtml(k.category)}</div>
                </div>
                <span class="status-badge ${k.enabled ? 'active' : 'inactive'}">
                    <span class="status-indicator"></span>
                    ${k.enabled ? 'Active' : 'Inactive'}
                </span>
            </div>
            <div class="flex gap-2 mt-4">
                <button onclick="toggleKeyword(${k.id}, ${!k.enabled})" class="text-xs px-3 py-1 rounded border border-cyan-400 text-cyan-400 hover:bg-cyan-400 hover:text-black transition-colors">
                    ${k.enabled ? 'Disable' : 'Enable'}
                </button>
                <button onclick="deleteKeyword(${k.id})" class="text-xs px-3 py-1 rounded border border-red-400 text-red-400 hover:bg-red-400 hover:text-black transition-colors">
                    Delete
                </button>
            </div>
        </div>
    `).join('');

    // Update filter dropdown
    filterSelect.innerHTML = '<option value="">All Keywords</option>' +
        keywords.map(k => `<option value="${k.id}">${escapeHtml(k.keyword)}</option>`).join('');
}

async function addKeyword() {
    const keyword = document.getElementById('new-keyword').value.trim();
    const category = document.getElementById('new-category').value.trim() || '未分类';

    if (!keyword) {
        showNotification('Please enter a keyword', 'error');
        return;
    }

    const data = { keyword, category, enabled: true };
    const result = await apiPost('/api/keywords/', data);

    if (result) {
        showNotification('Keyword added successfully', 'success');
        closeAddKeyword();
        loadKeywords();
    }
}

async function toggleKeyword(id, enabled) {
    const result = await fetch(`${API_BASE}/api/keywords/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ enabled })
    });

    if (result.ok) {
        showNotification(`Keyword ${enabled ? 'enabled' : 'disabled'}`, 'success');
        loadKeywords();
    }
}

async function deleteKeyword(id) {
    if (!confirm('Are you sure you want to delete this keyword?')) return;

    const success = await apiDelete(`/api/keywords/${id}`);
    if (success) {
        showNotification('Keyword deleted', 'success');
        loadKeywords();
    }
}

function showAddKeyword() {
    document.getElementById('new-keyword').value = '';
    document.getElementById('new-category').value = '';
    document.getElementById('add-keyword-modal').classList.remove('hidden');
    document.getElementById('add-keyword-modal').classList.add('flex');
}

function closeAddKeyword() {
    document.getElementById('add-keyword-modal').classList.add('hidden');
    document.getElementById('add-keyword-modal').classList.remove('flex');
}

// ==================== Tweets ====================

async function loadTweets() {
    const keywordFilter = document.getElementById('filter-keyword').value;
    const scoreFilter = document.getElementById('filter-score').value;

    let endpoint = `/api/tweets?limit=50&important_only=true&min_score=${scoreFilter}`;
    if (keywordFilter) {
        endpoint += `&keyword_id=${keywordFilter}`;
    }

    tweets = await apiGet(endpoint);
    if (!tweets) return;

    const container = document.getElementById('tweets-container');

    if (tweets.length === 0) {
        container.innerHTML = `
            <div class="text-center py-12 text-gray-400">
                <div class="text-6xl mb-4">🔍</div>
                <div class="text-xl font-mono">No tweets found</div>
                <div class="text-sm mt-2">Try adjusting your filters or trigger a new scan</div>
            </div>
        `;
        return;
    }

    container.innerHTML = tweets.map(t => {
        const analysis = t.ai_analysis || {};
        const scorePercent = (analysis.importance_score || 0) * 10;

        return `
            <div class="tweet-card">
                <div class="flex justify-between items-start mb-3">
                    <div class="flex items-center gap-3">
                        <div class="w-12 h-12 bg-gradient-to-br from-cyan-400 to-magenta-500 rounded-full flex items-center justify-center text-xl">
                            👤
                        </div>
                        <div>
                            <div class="font-bold text-white">${escapeHtml(t.author)}</div>
                            ${t.author_handle ? `<div class="text-xs text-gray-400">@${escapeHtml(t.author_handle)}</div>` : ''}
                        </div>
                    </div>
                    <div class="text-right">
                        <div class="text-2xl font-mono font-bold text-cyan-400">${(analysis.importance_score || 0).toFixed(1)}</div>
                        <div class="text-xs text-gray-400 font-mono">SCORE</div>
                    </div>
                </div>

                <p class="text-gray-200 mb-3 leading-relaxed">${escapeHtml(t.content)}</p>

                ${analysis.summary ? `
                    <div class="bg-black bg-opacity-30 border-l-2 border-cyan-400 p-3 mb-3">
                        <div class="text-xs text-gray-400 font-mono mb-1">AI SUMMARY</div>
                        <div class="text-sm text-gray-200">${escapeHtml(analysis.summary)}</div>
                    </div>
                ` : ''}

                ${analysis.tags && analysis.tags.length > 0 ? `
                    <div class="mb-3">
                        ${analysis.tags.map(tag => `<span class="tag">${escapeHtml(tag)}</span>`).join('')}
                    </div>
                ` : ''}

                <div class="score-bar mb-3">
                    <div class="score-fill" style="width: ${scorePercent}%"></div>
                </div>

                <div class="flex justify-between items-center text-sm">
                    <div class="flex gap-4 text-gray-400">
                        <span>❤️ ${formatNumber(t.likes)}</span>
                        <span>🔄 ${formatNumber(t.retweets)}</span>
                        <span>💬 ${formatNumber(t.replies)}</span>
                    </div>
                    <a href="${t.url}" target="_blank" class="text-cyan-400 hover:text-magenta-400 transition-colors font-mono text-xs">
                        VIEW TWEET →
                    </a>
                </div>
            </div>
        `;
    }).join('');
}

// ==================== Tasks ====================

async function loadTasks() {
    tasks = await apiGet('/api/tasks/history?limit=10');
    if (!tasks) return;

    const container = document.getElementById('tasks-container');

    if (tasks.length === 0) {
        container.innerHTML = '<div class="text-center text-gray-400 py-8">No tasks yet</div>';
        return;
    }

    container.innerHTML = `
        <table class="w-full">
            <thead>
                <tr class="text-left text-xs font-mono text-gray-400 border-b border-gray-700">
                    <th class="pb-2">ID</th>
                    <th class="pb-2">Status</th>
                    <th class="pb-2">Tweets Found</th>
                    <th class="pb-2">Started</th>
                    <th class="pb-2">Duration</th>
                </tr>
            </thead>
            <tbody>
                ${tasks.map(task => {
                    const duration = task.completed_at
                        ? Math.round((new Date(task.completed_at) - new Date(task.started_at)) / 1000)
                        : '--';

                    return `
                        <tr class="border-b border-gray-800 hover:bg-gray-900 transition-colors">
                            <td class="py-3 font-mono text-cyan-400">#${task.id}</td>
                            <td class="py-3">
                                <span class="status-badge ${task.status === 'completed' ? 'active' : 'inactive'}">
                                    ${task.status}
                                </span>
                            </td>
                            <td class="py-3 text-gray-300">${task.tweets_found}</td>
                            <td class="py-3 text-gray-400 text-sm">${formatDateTime(task.started_at)}</td>
                            <td class="py-3 text-gray-400 text-sm">${duration}s</td>
                        </tr>
                    `;
                }).join('')}
            </tbody>
        </table>
    `;
}

async function triggerScrape() {
    showNotification('Triggering scan...', 'info');

    const result = await apiPost('/api/tasks/trigger', {});

    if (result) {
        showNotification(`Scan triggered for ${result.triggered_keywords.length} keywords`, 'success');
        setTimeout(() => {
            loadTasks();
            loadDashboardStats();
        }, 2000);
    }
}

// ==================== Utility Functions ====================

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatNumber(num) {
    if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
    if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
    return num.toString();
}

function formatTime(date) {
    return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
}

function formatDateTime(dateString) {
    if (!dateString) return '--';
    const date = new Date(dateString);
    return date.toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' });
}

function showNotification(message, type = 'info') {
    console.log(`[${type.toUpperCase()}] ${message}`);

    // Create notification element
    const notification = document.createElement('div');
    notification.className = `fixed top-4 right-4 px-6 py-4 rounded-lg border-2 z-50 font-mono text-sm`;

    if (type === 'success') {
        notification.classList.add('bg-green-900', 'border-green-400', 'text-green-200');
        notification.textContent = '✓ ' + message;
    } else if (type === 'error') {
        notification.classList.add('bg-red-900', 'border-red-400', 'text-red-200');
        notification.textContent = '✗ ' + message;
    } else {
        notification.classList.add('bg-cyan-900', 'border-cyan-400', 'text-cyan-200');
        notification.textContent = '→ ' + message;
    }

    document.body.appendChild(notification);

    setTimeout(() => {
        notification.style.transition = 'opacity 0.3s ease';
        notification.style.opacity = '0';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Filter change handlers
document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('filter-keyword')?.addEventListener('change', loadTweets);
    document.getElementById('filter-score')?.addEventListener('change', loadTweets);
});
