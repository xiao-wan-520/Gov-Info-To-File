// ===== Global State =====
const state = {
    currentPage: 'dashboard',
    theme: localStorage.getItem('theme') || 'dark',
    searchResults: [],
    selectedItems: new Set(),
    currentUser: null
};

// ===== Theme Management =====
function initTheme() {
    if (state.theme === 'light') {
        document.body.classList.add('light-mode');
    }
}

function toggleTheme() {
    state.theme = state.theme === 'dark' ? 'light' : 'dark';
    localStorage.setItem('theme', state.theme);
    document.body.classList.toggle('light-mode');

    // Animate the toggle
    const toggle = document.querySelector('.theme-toggle');
    if (toggle) {
        toggle.style.transform = 'rotate(360deg)';
        setTimeout(() => {
            toggle.style.transform = 'rotate(0deg)';
        }, 300);
    }
}

// ===== Utility Functions =====
function showLoading() {
    const overlay = document.createElement('div');
    overlay.className = 'loading-overlay';
    overlay.id = 'loading-overlay';
    overlay.innerHTML = '<div class="spinner"></div>';
    document.body.appendChild(overlay);
}

function hideLoading() {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) {
        overlay.remove();
    }
}

function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} fade-in`;
    alertDiv.innerHTML = `
        <span>${getAlertIcon(type)}</span>
        <span>${message}</span>
    `;

    const container = document.querySelector('.main-content');
    if (container) {
        container.insertBefore(alertDiv, container.firstChild);
        setTimeout(() => {
            alertDiv.style.opacity = '0';
            setTimeout(() => alertDiv.remove(), 300);
        }, 3000);
    }
}

function getAlertIcon(type) {
    const icons = {
        success: '✓',
        error: '✕',
        info: 'ℹ',
        warning: '⚠'
    };
    return icons[type] || icons.info;
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// ===== API Functions =====
async function apiRequest(url, options = {}) {
    try {
        const response = await fetch(url, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        });

        const data = await response.json();
        return data;
    } catch (error) {
        console.error('API Error:', error);
        throw error;
    }
}

// ===== Search Functions =====
async function performSearch(keyword) {
    if (!keyword.trim()) {
        showAlert('请输入搜索关键词', 'warning');
        return;
    }

    showLoading();

    try {
        const data = await apiRequest('/api/search', {
            method: 'POST',
            body: JSON.stringify({ keyword })
        });

        hideLoading();

        if (data.success) {
            state.searchResults = data.results || [];
            displaySearchResults(state.searchResults);
            showAlert(`找到 ${state.searchResults.length} 条结果`, 'success');
        } else {
            showAlert(data.message || '搜索失败', 'error');
        }
    } catch (error) {
        hideLoading();
        showAlert('搜索请求失败，请稍后重试', 'error');
    }
}

function displaySearchResults(results) {
    const container = document.getElementById('search-results');
    if (!container) return;

    if (results.length === 0) {
        container.innerHTML = '<div class="text-center" style="padding: 2rem; color: var(--text-secondary);">暂无搜索结果</div>';
        return;
    }

    container.innerHTML = results.map((result, index) => `
        <div class="card fade-in" style="animation-delay: ${index * 0.05}s;">
            <div class="flex justify-between items-center mb-md">
                <h3 style="font-size: var(--font-size-lg); font-weight: 600; color: var(--text-primary);">
                    ${result.title}
                </h3>
                <input type="checkbox" class="result-checkbox" data-index="${index}" 
                       onchange="toggleResultSelection(${index})">
            </div>
            <div class="mb-sm">
                <span class="badge badge-primary">${result.source || '未知来源'}</span>
                ${result.publish_time ? `<span class="badge badge-success" style="margin-left: 0.5rem;">${result.publish_time}</span>` : ''}
            </div>
            <p style="color: var(--text-secondary); margin-bottom: var(--spacing-sm);">
                ${result.abstract || '暂无摘要'}
            </p>
            <div class="flex gap-sm">
                <a href="${result.link}" target="_blank" class="btn btn-sm btn-outline">
                    查看原文 →
                </a>
                <button class="btn btn-sm btn-primary" onclick="saveResult(${index})">
                    保存
                </button>
            </div>
        </div>
    `).join('');
}

function toggleResultSelection(index) {
    if (state.selectedItems.has(index)) {
        state.selectedItems.delete(index);
    } else {
        state.selectedItems.add(index);
    }
    updateBatchActions();
}

function updateBatchActions() {
    const batchBtn = document.getElementById('batch-save-btn');
    if (batchBtn) {
        batchBtn.disabled = state.selectedItems.size === 0;
        batchBtn.textContent = `批量保存 (${state.selectedItems.size})`;
    }
}

async function saveResult(index) {
    const result = state.searchResults[index];
    if (!result) return;

    try {
        const data = await apiRequest('/api/save_result', {
            method: 'POST',
            body: JSON.stringify({
                keyword: result.keyword,
                title: result.title,
                link: result.link,
                abstract: result.abstract || '',
                cover_url: result.cover_url || '',
                source: result.source || '',
                publish_time: result.publish_time || ''
            })
        });

        if (data.success) {
            showAlert('保存成功', 'success');
        } else {
            showAlert(data.message || '保存失败', 'error');
        }
    } catch (error) {
        showAlert('保存请求失败', 'error');
    }
}

async function batchSaveResults() {
    if (state.selectedItems.size === 0) {
        showAlert('请先选择要保存的结果', 'warning');
        return;
    }

    const selectedResults = Array.from(state.selectedItems).map(index => state.searchResults[index]);

    showLoading();

    try {
        const data = await apiRequest('/api/save_result', {
            method: 'POST',
            body: JSON.stringify(selectedResults)
        });

        hideLoading();

        if (data.success) {
            showAlert(data.message || '批量保存成功', 'success');
            state.selectedItems.clear();
            updateBatchActions();

            // Uncheck all checkboxes
            document.querySelectorAll('.result-checkbox').forEach(cb => cb.checked = false);
        } else {
            showAlert(data.message || '批量保存失败', 'error');
        }
    } catch (error) {
        hideLoading();
        showAlert('批量保存请求失败', 'error');
    }
}

// ===== Data Warehouse Functions =====
async function loadDataWarehouse(page = 1, filters = {}) {
    showLoading();

    const params = new URLSearchParams({
        page: page,
        ...filters
    });

    try {
        const data = await apiRequest(`/api/data_warehouse?${params}`);

        hideLoading();

        if (data.success) {
            displayDataWarehouse(data.results, data.pagination, data.stats);
        } else {
            showAlert(data.message || '加载数据失败', 'error');
        }
    } catch (error) {
        hideLoading();
        showAlert('加载数据请求失败', 'error');
    }
}

function displayDataWarehouse(results, pagination, stats) {
    // Update stats
    if (stats) {
        updateStats(stats);
    }

    // Display table
    const tbody = document.getElementById('data-table-body');
    if (!tbody) return;

    if (results.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center" style="padding: 2rem;">暂无数据</td></tr>';
        return;
    }

    tbody.innerHTML = results.map(item => `
        <tr>
            <td><input type="checkbox" class="data-checkbox" data-id="${item.id}"></td>
            <td><span class="badge badge-primary">${item.keyword}</span></td>
            <td>${item.title}</td>
            <td><a href="${item.link}" target="_blank" class="btn btn-sm btn-outline">查看</a></td>
            <td>${formatDate(item.search_time)}</td>
            <td>
                <button class="btn btn-sm btn-danger" onclick="deleteData(${item.id})">删除</button>
            </td>
        </tr>
    `).join('');

    // Update pagination
    displayPagination(pagination);
}

function updateStats(stats) {
    const totalEl = document.getElementById('stat-total');
    const todayEl = document.getElementById('stat-today');
    const keywordsEl = document.getElementById('stat-keywords');

    if (totalEl) totalEl.textContent = stats.total_count || 0;
    if (todayEl) todayEl.textContent = stats.today_count || 0;
    if (keywordsEl) keywordsEl.textContent = stats.unique_keywords || 0;
}

function displayPagination(pagination) {
    const container = document.getElementById('pagination');
    if (!container) return;

    const { current_page, total_pages } = pagination;

    let html = '';

    // Previous button
    html += `<button class="pagination-btn" ${current_page === 1 ? 'disabled' : ''} 
             onclick="loadDataWarehouse(${current_page - 1})">上一页</button>`;

    // Page numbers
    for (let i = 1; i <= total_pages; i++) {
        if (i === 1 || i === total_pages || (i >= current_page - 2 && i <= current_page + 2)) {
            html += `<button class="pagination-btn ${i === current_page ? 'active' : ''}" 
                     onclick="loadDataWarehouse(${i})">${i}</button>`;
        } else if (i === current_page - 3 || i === current_page + 3) {
            html += '<span style="padding: 0 0.5rem; color: var(--text-secondary);">...</span>';
        }
    }

    // Next button
    html += `<button class="pagination-btn" ${current_page === total_pages ? 'disabled' : ''} 
             onclick="loadDataWarehouse(${current_page + 1})">下一页</button>`;

    container.innerHTML = html;
}

async function deleteData(id) {
    if (!confirm('确定要删除这条数据吗？')) return;

    try {
        const data = await apiRequest(`/api/data_warehouse/${id}`, {
            method: 'DELETE'
        });

        if (data.success) {
            showAlert('删除成功', 'success');
            loadDataWarehouse(); // Reload current page
        } else {
            showAlert(data.message || '删除失败', 'error');
        }
    } catch (error) {
        showAlert('删除请求失败', 'error');
    }
}

// Expose to global scope for inline onclick handlers
window.deleteData = deleteData;


// ===== Sidebar Toggle (Mobile) =====
function toggleSidebar() {
    const sidebar = document.querySelector('.sidebar');
    if (sidebar) {
        sidebar.classList.toggle('open');
    }
}

// ===== Initialize =====
document.addEventListener('DOMContentLoaded', () => {
    initTheme();

    // Setup theme toggle
    const themeToggle = document.querySelector('.theme-toggle');
    if (themeToggle) {
        themeToggle.addEventListener('click', toggleTheme);
    }

    // Setup search form
    const searchForm = document.getElementById('search-form');
    if (searchForm) {
        searchForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const keyword = document.getElementById('search-input').value;
            performSearch(keyword);
        });
    }

    // Setup batch save button
    const batchSaveBtn = document.getElementById('batch-save-btn');
    if (batchSaveBtn) {
        batchSaveBtn.addEventListener('click', batchSaveResults);
    }

    // Load data if on data warehouse page
    if (document.getElementById('data-table-body')) {
        loadDataWarehouse();
    }
});
