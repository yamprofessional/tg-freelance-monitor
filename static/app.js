// GLOBAL STATE
let currentTab = 'relevant';
let activeJobId = null;
let jobsList = [];
let profileData = { gemini_api_key: '', user_profile: '', channels: [] };
let searchTimer = null;
let jobsOffset = 0;
const PAGE_SIZE = 40;
let hasMoreJobs = false;
let isLoadingJobs = false;

// DOM
const jobsListEl = document.getElementById('jobs-list');
const inspectorPlaceholder = document.getElementById('inspector-placeholder');
const inspectorContent = document.getElementById('inspector-content');
const tabTitleEl = document.getElementById('tab-title');
const tabSubtitleEl = document.getElementById('tab-subtitle');
const searchInput = document.getElementById('search-input');
const btnScrape = document.getElementById('btn-scrape');
const scrapeIcon = document.getElementById('scrape-icon');
const scrapeText = document.getElementById('scrape-text');
const jobChannel = document.getElementById('job-channel');
const jobTime = document.getElementById('job-time');
const jobDescText = document.getElementById('job-description-text');
const contactInfo = document.getElementById('contact-info');
const btnOpenTelegram = document.getElementById('btn-open-telegram');
const contactSection = document.getElementById('contact-section');
const btnOpenPost = document.getElementById('btn-open-post');
const externalDescSection = document.getElementById('external-desc-section');
const externalDescText = document.getElementById('external-desc-text');
const btnGeneratePitch = document.getElementById('btn-generate-pitch');
const apiKeyWarning = document.getElementById('api-key-warning');
const pitchLoader = document.getElementById('pitch-loader');
const pitchTextArea = document.getElementById('pitch-text-area');
const btnCopyPitch = document.getElementById('btn-copy-pitch');
const pitchOutputWrapper = document.getElementById('pitch-output-wrapper');
const btnActionStar = document.getElementById('btn-action-star');
const btnActionReply = document.getElementById('btn-action-reply');
const btnActionIgnore = document.getElementById('btn-action-ignore');
const settingsModal = document.getElementById('settings-modal');
const openSettingsBtn = document.getElementById('open-settings');
const closeSettingsModalBtn = document.getElementById('close-settings-modal');
const btnCancelSettings = document.getElementById('btn-cancel-settings');
const btnSaveSettings = document.getElementById('btn-save-settings');
const inputApiKey = document.getElementById('input-api-key');
const inputProfile = document.getElementById('input-profile');
const channelsPreview = document.getElementById('channels-preview');
const channelsCount = document.getElementById('channels-count');
const toastNotification = document.getElementById('toast-notification');
const sidebar = document.getElementById('sidebar');
const sidebarBackdrop = document.getElementById('sidebar-backdrop');
const btnOpenSidebar = document.getElementById('btn-open-sidebar');
const btnCloseSidebar = document.getElementById('btn-close-sidebar');
const btnBackToList = document.getElementById('btn-back-to-list');
const loadMoreWrap = document.getElementById('load-more-wrap');
const btnLoadMore = document.getElementById('btn-load-more');
const appContainer = document.querySelector('.app-container');

// UTILS
function escapeHtml(str) {
    if (str == null) return '';
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function textWithBreaks(str) {
    return escapeHtml(str).replace(/\n/g, '<br>');
}

function parseJobDate(value) {
    if (!value) return new Date(NaN);
    // Support "2024-01-01T12:00:00+03:00" and with space
    const normalized = String(value).replace(' ', 'T').replace(/(\.\d{3})\d+/, '$1');
    const d = new Date(normalized);
    if (!Number.isNaN(d.getTime())) return d;
    return new Date(value);
}

// INIT
document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    fetchJobs(true);
    loadProfileData();
    updateUnreadBadge();
    loadStats();
});

function setupEventListeners() {
    document.querySelectorAll('.nav-item').forEach(button => {
        button.addEventListener('click', (e) => {
            document.querySelectorAll('.nav-item').forEach(btn => btn.classList.remove('active'));
            const btn = e.currentTarget;
            btn.classList.add('active');
            currentTab = btn.getAttribute('data-tab');
            updateTabHeader();
            closeInspector();
            closeSidebar();
            fetchJobs(true);
        });
    });

    searchInput.addEventListener('input', () => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(() => fetchJobs(true), 350);
    });

    btnScrape.addEventListener('click', triggerScraping);
    openSettingsBtn.addEventListener('click', openSettings);
    closeSettingsModalBtn.addEventListener('click', closeSettings);
    btnCancelSettings.addEventListener('click', closeSettings);
    btnSaveSettings.addEventListener('click', saveSettings);

    settingsModal.addEventListener('click', (e) => {
        if (e.target === settingsModal) closeSettings();
    });
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            closeSettings();
            closeSidebar();
        }
    });

    btnActionStar.addEventListener('click', () => updateJobState('interested'));
    btnActionReply.addEventListener('click', () => updateJobState('replied'));
    btnActionIgnore.addEventListener('click', () => updateJobState('ignored'));
    btnGeneratePitch.addEventListener('click', generateAIPitch);
    btnCopyPitch.addEventListener('click', copyPitchToClipboard);

    if (btnOpenSidebar) btnOpenSidebar.addEventListener('click', openSidebar);
    if (btnCloseSidebar) btnCloseSidebar.addEventListener('click', closeSidebar);
    if (sidebarBackdrop) sidebarBackdrop.addEventListener('click', closeSidebar);
    if (btnBackToList) {
        btnBackToList.addEventListener('click', () => {
            closeInspector();
            if (appContainer) appContainer.classList.remove('inspector-open');
        });
    }
    if (btnLoadMore) btnLoadMore.addEventListener('click', () => fetchJobs(false));
}

function openSidebar() {
    sidebar?.classList.add('open');
    sidebarBackdrop?.classList.remove('hidden');
}

function closeSidebar() {
    sidebar?.classList.remove('open');
    sidebarBackdrop?.classList.add('hidden');
}

function updateTabHeader() {
    const titles = {
        relevant: {
            title: 'Непросмотренные заказы',
            sub: 'Новые подходящие проекты из Telegram-каналов'
        },
        reviewed: {
            title: 'Просмотренные заказы',
            sub: 'Заказы, которые вы уже изучили'
        },
        interested: {
            title: 'Избранные проекты',
            sub: 'Отмеченные интересные объявления'
        },
        replied: {
            title: 'Отклики',
            sub: 'Проекты, на которые вы уже откликнулись'
        },
        all: {
            title: 'Все объявления',
            sub: 'Полная лента спарсенных заказов'
        },
        ignored: {
            title: 'Скрытые заказы',
            sub: 'Помеченные как нерелевантные'
        }
    };
    const t = titles[currentTab] || titles.relevant;
    tabTitleEl.innerText = t.title;
    tabSubtitleEl.innerText = t.sub;
}

function buildJobsUrl(offset) {
    let url = `/api/jobs?limit=${PAGE_SIZE}&offset=${offset}`;
    const q = (searchInput.value || '').trim();
    if (q) url += `&search=${encodeURIComponent(q)}`;

    if (currentTab === 'relevant') {
        url += '&relevant_only=1&status=new';
    } else if (currentTab === 'reviewed') {
        url += '&relevant_only=1&status=reviewed';
    } else if (currentTab === 'all') {
        url += '&relevant_only=0';
    } else {
        url += `&relevant_only=0&status=${encodeURIComponent(currentTab)}`;
    }
    return url;
}

async function fetchJobs(reset = true) {
    if (isLoadingJobs) return;
    isLoadingJobs = true;

    if (reset) {
        jobsOffset = 0;
        showJobsListLoader();
    }

    try {
        const response = await fetch(buildJobsUrl(jobsOffset));
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const data = await response.json();
        if (!Array.isArray(data)) throw new Error('Некорректный ответ API');

        if (reset) {
            jobsList = data;
        } else {
            const existing = new Set(jobsList.map(j => j.id));
            data.forEach(j => {
                if (!existing.has(j.id)) jobsList.push(j);
            });
        }

        hasMoreJobs = data.length >= PAGE_SIZE;
        jobsOffset = jobsList.length;
        renderJobs(jobsList);
        updateUnreadBadge();
        loadStats();
    } catch (error) {
        if (reset) showJobsListError(error);
        else showToast('Не удалось загрузить ещё', 'error');
    } finally {
        isLoadingJobs = false;
    }
}

function renderJobs(jobs) {
    if (!jobs.length) {
        jobsListEl.innerHTML = `
            <div class="empty-state">
                <i class="fa-solid fa-folder-open"></i>
                <p>Нет заказов в этой категории.</p>
                <p class="empty-hint">Нажмите «Обновить», чтобы просканировать каналы.</p>
            </div>
        `;
        loadMoreWrap?.classList.add('hidden');
        return;
    }

    jobsListEl.innerHTML = '';
    jobs.forEach(job => {
        const card = document.createElement('div');
        card.className = `job-card ${job.id === activeJobId ? 'active' : ''}`;
        card.setAttribute('data-id', String(job.id));

        const date = parseJobDate(job.timestamp);
        const formattedTime = Number.isNaN(date.getTime()) ? '—' : formatTimeAgo(date);
        const preview = (job.clean_text || '').slice(0, 280);
        const relevanceBadge = job.is_relevant
            ? '<span class="relevance-badge">Релевантно</span>'
            : '';
        const statusText = getStatusBadgeText(job.status);

        card.innerHTML = `
            <div class="card-header">
                <span class="channel-tag">@${escapeHtml(job.channel)}</span>
                <span class="time-tag">${escapeHtml(formattedTime)}</span>
            </div>
            <div class="card-body">
                <p>${escapeHtml(preview)}</p>
            </div>
            <div class="card-footer">
                ${relevanceBadge}
                <span class="status-indicator ${escapeHtml(job.status || '')}">
                    <i class="${getStatusIconClass(job.status)}"></i> ${escapeHtml(statusText)}
                </span>
            </div>
        `;
        card.addEventListener('click', () => selectJob(job.id));
        jobsListEl.appendChild(card);
    });

    if (hasMoreJobs) loadMoreWrap?.classList.remove('hidden');
    else loadMoreWrap?.classList.add('hidden');
}

function selectJob(jobId) {
    activeJobId = jobId;
    if (appContainer) appContainer.classList.add('inspector-open');

    document.querySelectorAll('.job-card').forEach(card => {
        card.classList.toggle('active', parseInt(card.getAttribute('data-id'), 10) === jobId);
    });

    const job = jobsList.find(j => j.id === jobId);
    if (!job) return;

    // Auto-mark as reviewed when opening a new job
    if (job.status === 'new') {
        fetch(`/api/job/${jobId}/status`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status: 'reviewed' })
        })
            .then(r => r.json())
            .then(data => {
                if (!data.success) return;
                job.status = 'reviewed';
                updateUnreadBadge();
                loadStats();

                // In "new only" tab — remove card after short delay so user can still read
                if (currentTab === 'relevant') {
                    // Keep visible in inspector; dim the card
                    const card = document.querySelector(`.job-card[data-id="${jobId}"]`);
                    if (card) {
                        const indicator = card.querySelector('.status-indicator');
                        if (indicator) {
                            indicator.className = 'status-indicator reviewed';
                            indicator.innerHTML = '<i class="fa-solid fa-eye"></i> Просмотрен';
                        }
                    }
                } else {
                    const card = document.querySelector(`.job-card[data-id="${jobId}"]`);
                    if (card) {
                        const indicator = card.querySelector('.status-indicator');
                        if (indicator) {
                            indicator.className = 'status-indicator reviewed';
                            indicator.innerHTML = '<i class="fa-solid fa-eye"></i> Просмотрен';
                        }
                    }
                }
            })
            .catch(err => console.error('Error auto-marking reviewed', err));
    }

    inspectorPlaceholder.classList.add('hidden');
    inspectorContent.classList.remove('hidden');

    jobChannel.innerText = `@${job.channel}`;
    const date = parseJobDate(job.timestamp);
    jobTime.innerText = Number.isNaN(date.getTime())
        ? '—'
        : date.toLocaleString('ru-RU', {
            day: 'numeric',
            month: 'short',
            hour: '2-digit',
            minute: '2-digit'
        });

    // Safe text rendering (no XSS from raw HTML)
    jobDescText.innerHTML = textWithBreaks(job.clean_text || '');

    if (job.crawled_description && job.crawled_description.trim()) {
        externalDescSection.classList.remove('hidden');
        externalDescText.innerHTML = textWithBreaks(job.crawled_description.slice(0, 4000));
    } else {
        externalDescSection.classList.add('hidden');
        externalDescText.innerHTML = '';
    }

    const postUrl = job.url || `https://t.me/s/${job.channel}`;
    btnOpenPost.href = postUrl;

    if (job.contact) {
        contactSection.classList.remove('hidden');
        contactInfo.innerText = job.contact;
        let username = job.contact.split(',')[0].trim();
        if (username.startsWith('@')) username = username.slice(1);
        if (username.startsWith('t.me/')) username = username.slice(5);
        btnOpenTelegram.href = `https://t.me/${encodeURIComponent(username)}`;
    } else {
        contactSection.classList.add('hidden');
        btnOpenTelegram.href = postUrl;
    }

    pitchTextArea.value = job.pitch_draft || '';
    btnCopyPitch.classList.toggle('hidden', !job.pitch_draft);
    pitchLoader.classList.add('hidden');
    apiKeyWarning.classList.add('hidden');
    pitchOutputWrapper.classList.remove('hidden');
    updateInspectorFooterButtons(job.status);
}

function updateInspectorFooterButtons(status) {
    btnActionStar.innerHTML = status === 'interested'
        ? '<i class="fa-solid fa-star"></i> <span>В избранном</span>'
        : '<i class="fa-regular fa-star"></i> <span>В избранное</span>';
    btnActionReply.innerHTML = status === 'replied'
        ? '<i class="fa-solid fa-circle-check"></i> <span>Откликнулся</span>'
        : '<i class="fa-solid fa-check"></i> <span>Откликнулся</span>';
}

function closeInspector() {
    activeJobId = null;
    inspectorPlaceholder.classList.remove('hidden');
    inspectorContent.classList.add('hidden');
    if (appContainer) appContainer.classList.remove('inspector-open');
}

async function triggerScraping() {
    btnScrape.disabled = true;
    scrapeIcon.classList.add('fa-spin');
    scrapeText.innerText = 'Парсинг...';

    try {
        // Long timeout — many channels
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), 10 * 60 * 1000);
        const response = await fetch('/api/scrape', {
            method: 'POST',
            signal: controller.signal
        });
        clearTimeout(timer);
        const data = await response.json();

        if (data.success) {
            showToast(`Найдено ${data.added} новых релевантных заказов`);
            fetchJobs(true);
            loadStats();
        } else {
            showToast(`Ошибка парсинга: ${data.error}`, 'error');
        }
    } catch (error) {
        if (error.name === 'AbortError') {
            showToast('Парсинг слишком долгий — проверьте логи parser_app', 'error');
        } else {
            showToast('Сервер недоступен', 'error');
        }
    } finally {
        btnScrape.disabled = false;
        scrapeIcon.classList.remove('fa-spin');
        scrapeText.innerText = 'Обновить';
    }
}

async function updateJobState(status) {
    if (!activeJobId) return;

    try {
        const response = await fetch(`/api/job/${activeJobId}/status`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status })
        });
        const data = await response.json();
        if (!data.success) {
            showToast(data.error || 'Ошибка статуса', 'error');
            return;
        }

        showToast(getStatusSuccessToastMessage(status));
        const jobIdx = jobsList.findIndex(j => j.id === activeJobId);

        if (currentTab === 'all') {
            if (jobIdx !== -1) {
                jobsList[jobIdx].status = status;
                renderJobs(jobsList);
                selectJob(activeJobId);
            }
            updateUnreadBadge();
            loadStats();
        } else {
            // Leave filtered views
            closeInspector();
            fetchJobs(true);
        }
    } catch (error) {
        showToast('Ошибка сохранения статуса', 'error');
    }
}

async function generateAIPitch() {
    if (!activeJobId) return;

    pitchOutputWrapper.classList.add('hidden');
    pitchLoader.classList.remove('hidden');
    apiKeyWarning.classList.add('hidden');
    btnGeneratePitch.disabled = true;

    try {
        const response = await fetch(`/api/job/${activeJobId}/pitch`, { method: 'POST' });
        const data = await response.json();

        if (data.success) {
            pitchTextArea.value = data.pitch;
            btnCopyPitch.classList.remove('hidden');
            const job = jobsList.find(j => j.id === activeJobId);
            if (job) job.pitch_draft = data.pitch;
            showToast('Отклик сгенерирован — скопируйте и отправьте вручную');
            // Note: status is NOT auto-changed to "replied" — only generation
        } else if (data.needs_key) {
            apiKeyWarning.classList.remove('hidden');
        } else {
            showToast(`Ошибка ИИ: ${data.error}`, 'error');
        }
    } catch (error) {
        showToast('Ошибка запроса генерации', 'error');
    } finally {
        pitchLoader.classList.add('hidden');
        btnGeneratePitch.disabled = false;
        if (apiKeyWarning.classList.contains('hidden')) {
            pitchOutputWrapper.classList.remove('hidden');
        }
    }
}

function copyPitchToClipboard() {
    const text = pitchTextArea.value;
    if (!text) return;

    const done = () => {
        showToast('Отклик скопирован');
        const originalHTML = btnCopyPitch.innerHTML;
        btnCopyPitch.innerHTML = '<i class="fa-solid fa-check"></i> Скопировано';
        btnCopyPitch.disabled = true;
        setTimeout(() => {
            btnCopyPitch.innerHTML = originalHTML;
            btnCopyPitch.disabled = false;
        }, 2000);
    };

    if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(done).catch(() => fallbackCopy(text, done));
    } else {
        fallbackCopy(text, done);
    }
}

function fallbackCopy(text, done) {
    pitchTextArea.select();
    pitchTextArea.setSelectionRange(0, 99999);
    try {
        document.execCommand('copy');
        done();
    } catch (e) {
        showToast('Не удалось скопировать', 'error');
    }
}

async function loadProfileData() {
    try {
        const response = await fetch('/api/profile');
        const data = await response.json();
        profileData = data;
        inputApiKey.value = data.gemini_api_key || '';
        inputProfile.value = data.user_profile || '';
        channelsPreview.innerHTML = '';
        const channels = data.channels || [];
        if (channelsCount) channelsCount.textContent = `(${channels.length})`;
        channels.forEach(ch => {
            const item = document.createElement('div');
            item.className = 'channel-preview-item';
            item.innerHTML = `<i class="fa-brands fa-telegram"></i> <span>@${escapeHtml(ch.username)}</span>`;
            item.title = ch.name || ch.username;
            channelsPreview.appendChild(item);
        });
    } catch (e) {
        console.error('Failed to load profile', e);
    }
}

async function saveSettings(e) {
    if (e) e.preventDefault();
    const btnText = btnSaveSettings.innerText;
    btnSaveSettings.disabled = true;
    btnSaveSettings.innerText = 'Сохранение...';

    try {
        const response = await fetch('/api/profile', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                gemini_api_key: (inputApiKey.value || '').trim(),
                user_profile: inputProfile.value
            })
        });
        const data = await response.json();
        if (data.success) {
            showToast('Настройки сохранены');
            closeSettings();
            loadProfileData();
        } else {
            showToast(`Ошибка: ${data.error}`, 'error');
        }
    } catch (err) {
        showToast('Сервер не отвечает', 'error');
    } finally {
        btnSaveSettings.disabled = false;
        btnSaveSettings.innerText = btnText;
    }
}

function openSettings() {
    loadProfileData();
    settingsModal.classList.remove('hidden');
    closeSidebar();
}

function closeSettings() {
    settingsModal.classList.add('hidden');
}

function formatTimeAgo(date) {
    const seconds = Math.floor((Date.now() - date.getTime()) / 1000);
    if (seconds < 0) return 'Только что';
    if (seconds < 60) return 'Только что';

    const minutes = Math.floor(seconds / 60);
    if (minutes < 60) return `${minutes} мин. назад`;

    const hours = Math.floor(minutes / 60);
    if (hours < 24) {
        if (hours === 1) return '1 час назад';
        if (hours < 5) return `${hours} часа назад`;
        return `${hours} часов назад`;
    }

    const days = Math.floor(hours / 24);
    if (days === 1) return 'Вчера';
    if (days < 7) return `${days} дн. назад`;
    return date.toLocaleDateString('ru-RU');
}

function getStatusBadgeText(status) {
    return {
        new: 'Новый',
        reviewed: 'Просмотрен',
        interested: 'Избранное',
        replied: 'Откликнулся',
        ignored: 'Скрыт'
    }[status] || status || '';
}

function getStatusIconClass(status) {
    return {
        new: 'fa-regular fa-bell',
        reviewed: 'fa-solid fa-eye',
        interested: 'fa-solid fa-star',
        replied: 'fa-solid fa-paper-plane',
        ignored: 'fa-solid fa-eye-slash'
    }[status] || 'fa-solid fa-circle';
}

function getStatusSuccessToastMessage(status) {
    return {
        interested: 'Добавлено в избранное',
        replied: 'Отмечено как отклик',
        ignored: 'Заказ скрыт',
        reviewed: 'Отмечено как просмотренное',
        new: 'Статус сброшен'
    }[status] || 'Сохранено';
}

function showToast(message, type = 'success') {
    toastNotification.innerText = message;
    if (type === 'error') {
        toastNotification.style.borderColor = 'var(--accent-red)';
        toastNotification.style.boxShadow = '0 10px 25px rgba(239, 68, 68, 0.2)';
    } else {
        toastNotification.style.borderColor = 'var(--primary)';
        toastNotification.style.boxShadow = '0 10px 25px rgba(99, 102, 241, 0.2)';
    }
    toastNotification.classList.remove('hidden');
    clearTimeout(showToast._t);
    showToast._t = setTimeout(() => toastNotification.classList.add('hidden'), 3200);
}

function showJobsListLoader() {
    jobsListEl.innerHTML = `
        <div class="loading-state">
            <i class="fa-solid fa-circle-notch fa-spin"></i>
            <p>Загрузка объявлений...</p>
        </div>
    `;
    loadMoreWrap?.classList.add('hidden');
}

function showJobsListError(err) {
    jobsListEl.innerHTML = `
        <div class="error-state">
            <i class="fa-solid fa-triangle-exclamation" style="color: var(--accent-red);"></i>
            <p>Ошибка загрузки: ${escapeHtml(err.message || err)}</p>
            <button class="btn btn-secondary" id="btn-retry-load">Повторить</button>
        </div>
    `;
    document.getElementById('btn-retry-load')?.addEventListener('click', () => fetchJobs(true));
}

async function updateUnreadBadge() {
    try {
        const response = await fetch('/api/jobs/unread_count');
        const data = await response.json();
        const badge = document.getElementById('unread-badge');
        if (!badge) return;
        if (data.count > 0) {
            badge.innerText = data.count > 99 ? '99+' : String(data.count);
            badge.classList.remove('hidden');
        } else {
            badge.classList.add('hidden');
        }
    } catch (e) {
        console.error('Failed to update unread badge', e);
    }
}

async function loadStats() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();
        const set = (id, v) => {
            const el = document.getElementById(id);
            if (el) el.textContent = v ?? '—';
        };
        set('stat-total', data.total);
        set('stat-relevant', data.relevant);
        set('stat-replied', data.replied);
    } catch (e) {
        /* stats are optional */
    }
}
