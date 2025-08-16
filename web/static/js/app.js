// AutoApply.AU Main JavaScript

// 全局变量
let socket = null;

// 初始化 Socket.IO 连接
function initSocket() {
    socket = io();
    
    socket.on('connect', function() {
        console.log('Connected to server');
    });
    
    socket.on('scrape_status', function(data) {
        showLoading(data.message);
    });
    
    socket.on('scrape_complete', function(data) {
        hideLoading();
        if (data.success) {
            showSuccess(data.message);
            // 刷新页面或更新数据
            setTimeout(() => {
                window.location.reload();
            }, 2000);
        } else {
            showError(data.message);
        }
    });
    
    socket.on('disconnect', function() {
        console.log('Disconnected from server');
    });
}

// 显示加载状态
function showLoading(message = '处理中...') {
    const modal = new bootstrap.Modal(document.getElementById('loadingModal'));
    document.getElementById('loadingMessage').textContent = message;
    modal.show();
}

// 隐藏加载状态
function hideLoading() {
    const modal = bootstrap.Modal.getInstance(document.getElementById('loadingModal'));
    if (modal) {
        modal.hide();
    }
}

// 显示成功消息
function showSuccess(message) {
    showAlert(message, 'success');
}

// 显示错误消息
function showError(message) {
    showAlert(message, 'danger');
}

// 显示警告消息
function showWarning(message) {
    showAlert(message, 'warning');
}

// 显示信息消息
function showInfo(message) {
    showAlert(message, 'info');
}

// 通用消息显示函数
function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    // 插入到页面顶部
    const container = document.querySelector('main .container-fluid') || document.querySelector('main .container');
    if (container) {
        container.insertBefore(alertDiv, container.firstChild);
        
        // 自动消失
        setTimeout(() => {
            const alert = bootstrap.Alert.getOrCreateInstance(alertDiv);
            alert.close();
        }, 5000);
    }
}

// API 请求函数
async function apiRequest(url, options = {}) {
    const defaultOptions = {
        headers: {
            'Content-Type': 'application/json',
        },
    };
    
    const finalOptions = { ...defaultOptions, ...options };
    
    try {
        const response = await fetch(url, finalOptions);
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.message || '请求失败');
        }
        
        return data;
    } catch (error) {
        console.error('API request failed:', error);
        throw error;
    }
}

// 格式化日期
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('zh-CN', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// 截断文本
function truncateText(text, maxLength = 100) {
    if (text.length <= maxLength) {
        return text;
    }
    return text.substring(0, maxLength) + '...';
}

// 防抖函数
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// 搜索功能
const searchJobs = debounce(function(keywords, location) {
    const params = new URLSearchParams();
    if (keywords) params.append('keywords', keywords);
    if (location) params.append('location', location);
    
    window.location.href = `/jobs?${params.toString()}`;
}, 500);

// 职位抓取
async function scrapeJobs(formData) {
    try {
        showLoading('正在抓取职位，请稍候...');
        
        // 获取选中的网站
        const selectedSites = [];
        document.querySelectorAll('input[name="sites"]:checked').forEach(checkbox => {
            selectedSites.push(checkbox.value);
        });
        
        if (selectedSites.length === 0) {
            showError('请至少选择一个网站');
            hideLoading();
            return;
        }
        
        // 添加网站信息到表单数据
        formData.sites = selectedSites;
        
        // 添加Selenium选项
        formData.use_selenium = document.getElementById('useSelenium').checked;
        
        const response = await apiRequest('/scrape', {
            method: 'POST',
            body: JSON.stringify(formData)
        });
        
        hideLoading();
        
        if (response.success) {
            showSuccess(response.message);
            // 延迟刷新页面
            setTimeout(() => {
                window.location.href = '/jobs';
            }, 2000);
        } else {
            showError(response.message);
        }
    } catch (error) {
        hideLoading();
        showError(error.message);
    }
}

// 生成申请材料
async function generateApplication(jobId) {
    try {
        showLoading('正在生成申请材料...');
        
        const response = await apiRequest(`/generate/${jobId}`, {
            method: 'POST'
        });
        
        hideLoading();
        
        if (response.success) {
            showSuccess(response.message);
            // 显示生成的内容
            displayGeneratedContent(response.cover_letter, response.resume_snippet);
        } else {
            showError(response.message);
        }
    } catch (error) {
        hideLoading();
        showError(error.message);
    }
}

// 显示生成的内容
function displayGeneratedContent(coverLetter, resumeSnippet) {
    // 创建模态框显示内容
    const modal = document.createElement('div');
    modal.className = 'modal fade';
    modal.id = 'generatedContentModal';
    modal.innerHTML = `
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">生成的申请材料</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <ul class="nav nav-tabs" id="contentTabs" role="tablist">
                        <li class="nav-item" role="presentation">
                            <button class="nav-link active" id="cover-letter-tab" data-bs-toggle="tab" data-bs-target="#cover-letter" type="button" role="tab">
                                求职信
                            </button>
                        </li>
                        <li class="nav-item" role="presentation">
                            <button class="nav-link" id="resume-tab" data-bs-toggle="tab" data-bs-target="#resume" type="button" role="tab">
                                简历片段
                            </button>
                        </li>
                    </ul>
                    <div class="tab-content mt-3" id="contentTabsContent">
                        <div class="tab-pane fade show active" id="cover-letter" role="tabpanel">
                            <div class="border rounded p-3 bg-light">
                                <pre style="white-space: pre-wrap; font-family: inherit;">${coverLetter}</pre>
                            </div>
                        </div>
                        <div class="tab-pane fade" id="resume" role="tabpanel">
                            <div class="border rounded p-3 bg-light">
                                <pre style="white-space: pre-wrap; font-family: inherit;">${resumeSnippet}</pre>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">关闭</button>
                    <button type="button" class="btn btn-primary" onclick="exportApplication()">导出</button>
                </div>
            </div>
        </div>
    `;
    
    document.body.appendChild(modal);
    const bootstrapModal = new bootstrap.Modal(modal);
    bootstrapModal.show();
    
    // 模态框关闭后移除元素
    modal.addEventListener('hidden.bs.modal', function() {
        document.body.removeChild(modal);
    });
}

// 导出申请材料
async function exportApplication(format = 'docx') {
    const jobId = getCurrentJobId(); // 需要实现这个函数
    
    try {
        showLoading('正在导出...');
        
        const response = await apiRequest(`/export/${jobId}`, {
            method: 'POST',
            body: JSON.stringify({ format: format })
        });
        
        hideLoading();
        
        if (response.success) {
            showSuccess('导出成功！文件已保存到 output 目录');
        } else {
            showError(response.message);
        }
    } catch (error) {
        hideLoading();
        showError(error.message);
    }
}

// 获取当前职位 ID
function getCurrentJobId() {
    // 从 URL 或页面元素中获取职位 ID
    const pathParts = window.location.pathname.split('/');
    return pathParts[pathParts.length - 1];
}

// 显示 API Key 设置模态框
function showApiKeyModal() {
    const modal = new bootstrap.Modal(document.getElementById('apiKeyModal'));
    modal.show();
}

// 页面加载完成后的初始化
document.addEventListener('DOMContentLoaded', function() {
    // 初始化 Socket.IO
    initSocket();
    
    // 初始化工具提示
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // 初始化弹出框
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function(popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
    
    // 搜索框事件监听
    const searchInput = document.getElementById('searchInput');
    if (searchInput) {
        searchInput.addEventListener('input', function() {
            const keywords = this.value;
            const location = document.getElementById('locationInput')?.value || '';
            searchJobs(keywords, location);
        });
    }
    
    // 表单提交事件
    const scrapeForm = document.getElementById('scrapeForm');
    if (scrapeForm) {
        scrapeForm.addEventListener('submit', function(e) {
            e.preventDefault();
            
            const formData = {
                keywords: document.getElementById('keywords').value,
                location: document.getElementById('location').value,
                job_type: document.getElementById('jobType').value,
                max_pages: parseInt(document.getElementById('maxPages').value)
            };
            
            scrapeJobs(formData);
        });
    }
    
    // 生成按钮事件
    const generateButtons = document.querySelectorAll('.generate-btn');
    generateButtons.forEach(button => {
        button.addEventListener('click', function() {
            const jobId = this.dataset.jobId;
            generateApplication(jobId);
        });
    });
    
    // 导出按钮事件
    const exportButtons = document.querySelectorAll('.export-btn');
    exportButtons.forEach(button => {
        button.addEventListener('click', function() {
            const format = this.dataset.format || 'docx';
            exportApplication(format);
        });
    });
});

// 全局错误处理
window.addEventListener('error', function(e) {
    console.error('Global error:', e.error);
    showError('发生未知错误，请刷新页面重试');
});

// 未处理的 Promise 拒绝
window.addEventListener('unhandledrejection', function(e) {
    console.error('Unhandled promise rejection:', e.reason);
    showError('网络请求失败，请检查网络连接');
}); 