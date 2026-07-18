// GLOBAL STATE
let currentTab = 'relevant'; // relevant, interested, replied, all, ignored
let activeJobId = null;
let jobsList = [];
let profileData = {
    gemini_api_key: '',
    user_profile: '',
    channels: []
};

// DOM ELEMENTS
const jobsListEl = document.getElementById('jobs-list');
const inspectorPanel = document.getElementById('inspector-panel');
const inspectorPlaceholder = document.getElementById('inspector-placeholder');
const inspectorContent = document.getElementById('inspector-content');

// Header
const tabTitleEl = document.getElementById('tab-title');
const tabSubtitleEl = document.getElementById('tab-subtitle');
const searchInput = document.getElementById('search-input');
const btnScrape = document.getElementById('btn-scrape');
const scrapeIcon = document.getElementById('scrape-icon');
const scrapeText = document.getElementById('scrape-text');

// Inspector details
const jobChannel = document.getElementById('job-channel');
const jobChannelBadge = document.getElementById('job-channel-badge');
const jobTime = document.getElementById('job-time');
const jobDescText = document.getElementById('job-description-text');
const contactInfo = document.getElementById('contact-info');
const btnOpenTelegram = document.getElementById('btn-open-telegram');
const contactSection = document.getElementById('contact-section');

// AI Generator
const btnGeneratePitch = document.getElementById('btn-generate-pitch');
const apiKeyWarning = document.getElementById('api-key-warning');
const pitchLoader = document.getElementById('pitch-loader');
const pitchTextArea = document.getElementById('pitch-text-area');
const btnCopyPitch = document.getElementById('btn-copy-pitch');
const pitchOutputWrapper = document.getElementById('pitch-output-wrapper');

// Inspector Footer Actions
const btnActionStar = document.getElementById('btn-action-star');
const btnActionReply = document.getElementById('btn-action-reply');
const btnActionIgnore = document.getElementById('btn-action-ignore');

// Modals & Settings
const settingsModal = document.getElementById('settings-modal');
const openSettingsBtn = document.getElementById('open-settings');
const closeSettingsModalBtn = document.getElementById('close-settings-modal');
const btnCancelSettings = document.getElementById('btn-cancel-settings');
const btnSaveSettings = document.getElementById('btn-save-settings');
const inputApiKey = document.getElementById('input-api-key');
const inputProfile = document.getElementById('input-profile');
const channelsPreview = document.getElementById('channels-preview');

// Toast Notification
const toastNotification = document.getElementById('toast-notification');

// INITIALIZE APP
document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    fetchJobs();
    loadProfileData();
    updateUnreadBadge();
});

// EVENT LISTENERS Setup
function setupEventListeners() {
    // Sidebar Navigation
    document.querySelectorAll('.nav-item').forEach(button => {
        button.addEventListener('click', (e) => {
            document.querySelectorAll('.nav-item').forEach(btn => btn.classList.remove('active'));
            const btn = e.currentTarget;
            btn.classList.add('active');
            
            currentTab = btn.getAttribute('data-tab');
            updateTabHeader();
            fetchJobs();
            
            // Close inspector on tab switch to avoid mismatch
            closeInspector();
        });
    });
    
    // Search
    searchInput.addEventListener('input', () => {
        renderJobs(filterJobsList(searchInput.value));
    });
    
    // Scrape button
    btnScrape.addEventListener('click', triggerScraping);
    
    // Settings Modals
    openSettingsBtn.addEventListener('click', openSettings);
    closeSettingsModalBtn.addEventListener('click', closeSettings);
    btnCancelSettings.addEventListener('click', closeSettings);
    btnSaveSettings.addEventListener('click', saveSettings);
    
    // Inspector actions
    btnActionStar.addEventListener('click', () => updateJobState('interested'));
    btnActionReply.addEventListener('click', () => updateJobState('replied'));
    btnActionIgnore.addEventListener('click', () => updateJobState('ignored'));
    
    // AI Pitch Generation
    btnGeneratePitch.addEventListener('click', generateAIPitch);
    
    // Copy Pitch
    btnCopyPitch.addEventListener('click', copyPitchToClipboard);
}

// UPDATE HEADER TITLE BASED ON TAB
function updateTabHeader() {
    const titles = {
        relevant: {
            title: "Непросмотренные заказы",
            sub: "Новые подходящие проекты, пришедшие в Telegram-бот"
        },
        reviewed: {
            title: "Просмотренные заказы",
            sub: "Заказы, которые вы уже изучили"
        },
        interested: {
            title: "Избранные проекты",
            sub: "Отмеченные вами интересные объявления"
        },
        replied: {
            title: "Отклики",
            sub: "Проекты, на которые вы уже отправили предложения"
        },
        all: {
            title: "Все объявления",
            sub: "Полная лента спарсенных freelance-заказов из каналов"
        },
        ignored: {
            title: "Скрытые заказы",
            sub: "Заказы, которые вы пометили как нерелевантные"
        }
    };
    
    tabTitleEl.innerText = titles[currentTab].title;
    tabSubtitleEl.innerText = titles[currentTab].sub;
}

// FETCH JOBS FROM BACKEND
async function fetchJobs() {
    showJobsListLoader();
    
    let url = `/api/jobs?limit=80`;
    
    if (currentTab === 'relevant') {
        url += '&relevant_only=1&status=new';
    } else if (currentTab === 'reviewed') {
        url += '&relevant_only=1&status=reviewed';
    } else if (currentTab === 'all') {
        url += '&relevant_only=0';
    } else {
        url += `&relevant_only=0&status=${currentTab}`;
    }
    
    try {
        const response = await fetch(url);
        const data = await response.json();
        jobsList = data;
        
        // Render
        const searchQuery = searchInput.value;
        const filtered = filterJobsList(searchQuery);
        renderJobs(filtered);
        
        updateUnreadBadge();
    } catch (error) {
        showJobsListError(error);
    }
}

// FILTER JOBS LOCALLY
function filterJobsList(query) {
    if (!query) return jobsList;
    const q = query.toLowerCase();
    return jobsList.filter(job => 
        job.clean_text.toLowerCase().includes(q) || 
        job.channel.toLowerCase().includes(q)
    );
}

// RENDER JOB CARDS
function renderJobs(jobs) {
    if (jobs.length === 0) {
        jobsListEl.innerHTML = `
            <div class="empty-state">
                <i class="fa-solid fa-folder-open"></i>
                <p>Нет заказов в этой категории.</p>
            </div>
        `;
        return;
    }
    
    jobsListEl.innerHTML = '';
    
    jobs.forEach(job => {
        const card = document.createElement('div');
        card.className = `job-card ${job.id === activeJobId ? 'active' : ''}`;
        card.setAttribute('data-id', job.id);
        
        const date = new Date(job.timestamp);
        const formattedTime = formatTimeAgo(date);
        
        const relevanceBadge = job.is_relevant ? '<span class="relevance-badge">Релевантно</span>' : '';
        const statusText = getStatusBadgeText(job.status);
        
        card.innerHTML = `
            <div class="card-header">
                <span class="channel-tag">@${job.channel}</span>
                <span class="time-tag">${formattedTime}</span>
            </div>
            <div class="card-body">
                <p>${job.clean_text}</p>
            </div>
            <div class="card-footer">
                ${relevanceBadge}
                <span class="status-indicator ${job.status}">
                    <i class="${getStatusIconClass(job.status)}"></i> ${statusText}
                </span>
            </div>
        `;
        
        card.addEventListener('click', () => selectJob(job.id));
        jobsListEl.appendChild(card);
    });
}

// SELECT AND INSPECT JOB
function selectJob(jobId) {
    activeJobId = jobId;
    
    // Toggle active classes on cards
    document.querySelectorAll('.job-card').forEach(card => {
        if (parseInt(card.getAttribute('data-id')) === jobId) {
            card.classList.add('active');
        } else {
            card.classList.remove('active');
        }
    });
    
    // Find job data
    const job = jobsList.find(j => j.id === jobId);
    if (!job) return;
    
    // Automatically mark as reviewed if it is new
    if (job.status === 'new') {
        fetch(`/api/job/${jobId}/status`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status: 'reviewed' })
        }).then(response => response.json())
          .then(data => {
              if (data.success) {
                  job.status = 'reviewed';
                  updateUnreadBadge();
                  
                  // Update card UI in the list
                  const card = document.querySelector(`.job-card[data-id="${jobId}"]`);
                  if (card) {
                      const indicator = card.querySelector('.status-indicator');
                      if (indicator) {
                          indicator.className = 'status-indicator reviewed';
                          indicator.innerHTML = '<i class="fa-solid fa-eye"></i> Просмотрен';
                      }
                  }
              }
          }).catch(err => console.error("Error auto-marking job as reviewed", err));
    }
    
    // Show content, hide placeholder
    inspectorPlaceholder.classList.add('hidden');
    inspectorContent.classList.remove('hidden');
    
    // Bind Job Meta
    jobChannel.innerText = `@${job.channel}`;
    jobChannelBadge.href = `https://t.me/s/${job.channel}`;
    
    const date = new Date(job.timestamp);
    jobTime.innerText = date.toLocaleString('ru-RU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
    
    // Format message description to save line breaks nicely
    jobDescText.innerHTML = job.raw_text || job.clean_text;
    
    // Contact Info
    if (job.contact) {
        contactSection.classList.remove('hidden');
        contactInfo.innerText = job.contact;
        
        // Telegram direct link logic
        let username = job.contact.split(',')[0].trim();
        if (username.startsWith('@')) {
            username = username.substring(1);
        }
        if (username.startsWith('t.me/')) {
            username = username.substring(5);
        }
        btnOpenTelegram.href = `https://t.me/${username}`;
    } else {
        contactSection.classList.add('hidden');
        btnOpenTelegram.href = job.url || `https://t.me/s/${job.channel}`;
    }
    
    // Set Pitch Area
    pitchTextArea.value = job.pitch_draft || '';
    if (job.pitch_draft) {
        btnCopyPitch.classList.remove('hidden');
    } else {
        btnCopyPitch.classList.add('hidden');
    }
    
    // Reset Pitch UI
    pitchLoader.classList.add('hidden');
    apiKeyWarning.classList.add('hidden');
    pitchOutputWrapper.classList.remove('hidden');
    
    // Update footer actions active states
    updateInspectorFooterButtons(job.status);
}

function updateInspectorFooterButtons(status) {
    // Reset stars and icons
    btnActionStar.innerHTML = status === 'interested' 
        ? '<i class="fa-solid fa-star"></i> <span>В избранном</span>' 
        : '<i class="fa-regular fa-star"></i> <span>В избранное</span>';
        
    btnActionReply.innerHTML = status === 'replied'
        ? '<i class="fa-solid fa-circle-check"></i> <span>Откликнулся</span>'
        : '<i class="fa-solid fa-check"></i> <span>Откликнулся</span>';
}

// CLOSE INSPECTOR PANEL
function closeInspector() {
    activeJobId = null;
    inspectorPlaceholder.classList.remove('hidden');
    inspectorContent.classList.add('hidden');
}

// TRIGGER CHANNEL SCRAPING
async function triggerScraping() {
    // UI Loading state
    btnScrape.disabled = true;
    scrapeIcon.classList.add('fa-spin');
    scrapeText.innerText = "Идет парсинг...";
    
    try {
        const response = await fetch('/api/scrape', { method: 'POST' });
        const data = await response.json();
        
        if (data.success) {
            showToast(`Найдено ${data.added} новых релевантных заказов!`);
            fetchJobs();
        } else {
            showToast(`Ошибка парсинга: ${data.error}`, 'error');
        }
    } catch (error) {
        showToast("Сервер недоступен", 'error');
    } finally {
        // Reset UI state
        btnScrape.disabled = false;
        scrapeIcon.classList.remove('fa-spin');
        scrapeText.innerText = "Обновить заказы";
    }
}

// UPDATE JOB STATUS (STAR, IGNORE, REPLY)
async function updateJobState(status) {
    if (!activeJobId) return;
    
    try {
        const response = await fetch(`/api/job/${activeJobId}/status`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status })
        });
        
        const data = await response.json();
        if (data.success) {
            showToast(getStatusSuccessToastMessage(status));
            
            // If we are in specific filters, removing it from view is usually needed
            if (currentTab !== 'all') {
                closeInspector();
                fetchJobs();
            } else {
                // In 'all' view, we just update card state locally
                const jobIdx = jobsList.findIndex(j => j.id === activeJobId);
                if (jobIdx !== -1) {
                    jobsList[jobIdx].status = status;
                    renderJobs(filterJobsList(searchInput.value));
                    selectJob(activeJobId);
                }
                updateUnreadBadge();
            }
        }
    } catch (error) {
        showToast("Ошибка сохранения статуса", "error");
    }
}

// GENERATE AI PITCH
async function generateAIPitch() {
    if (!activeJobId) return;
    
    // Set UI states
    pitchOutputWrapper.classList.add('hidden');
    pitchLoader.classList.remove('hidden');
    apiKeyWarning.classList.add('hidden');
    
    try {
        const response = await fetch(`/api/job/${activeJobId}/pitch`, { method: 'POST' });
        const data = await response.json();
        
        if (data.success) {
            pitchTextArea.value = data.pitch;
            btnCopyPitch.classList.remove('hidden');
            
            // Save in local state
            const job = jobsList.find(j => j.id === activeJobId);
            if (job) job.pitch_draft = data.pitch;
            
            // Automatically update status to 'replied' (Отклики) in DB and UI
            fetch(`/api/job/${activeJobId}/status`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ status: 'replied' })
            }).then(res => res.json())
              .then(statusData => {
                  if (statusData.success) {
                      if (job) job.status = 'replied';
                      updateUnreadBadge();
                      updateInspectorFooterButtons('replied');
                      showToast("Отклик сгенерирован и перенесен в раздел Отклики!");
                      
                      // Update the card locally in the list
                      const card = document.querySelector(`.job-card[data-id="${activeJobId}"]`);
                      if (card) {
                          const indicator = card.querySelector('.status-indicator');
                          if (indicator) {
                              indicator.className = 'status-indicator replied';
                              indicator.innerHTML = '<i class="fa-solid fa-paper-plane"></i> Откликнулся';
                          }
                      }
                  }
              }).catch(err => console.error("Error auto-replying job status", err));
        } else {
            if (data.needs_key) {
                apiKeyWarning.classList.remove('hidden');
            } else {
                showToast(`Ошибка ИИ: ${data.error}`, 'error');
            }
        }
    } catch (error) {
        showToast("Ошибка запроса генерации", 'error');
    } finally {
        pitchLoader.classList.add('hidden');
        if (!apiKeyWarning.classList.contains('hidden')) {
            // Keep text area hidden since warning is shown
        } else {
            pitchOutputWrapper.classList.remove('hidden');
        }
    }
}

// COPY PITCH TO CLIPBOARD
function copyPitchToClipboard() {
    pitchTextArea.select();
    pitchTextArea.setSelectionRange(0, 99999); // Mobile
    
    navigator.clipboard.writeText(pitchTextArea.value)
        .then(() => {
            showToast("Отклик скопирован в буфер обмена!");
            
            // Visual button anim feedback
            const originalHTML = btnCopyPitch.innerHTML;
            btnCopyPitch.innerHTML = '<i class="fa-solid fa-check"></i> Скопировано';
            btnCopyPitch.disabled = true;
            
            setTimeout(() => {
                btnCopyPitch.innerHTML = originalHTML;
                btnCopyPitch.disabled = false;
            }, 2000);
        })
        .catch(err => {
            showToast("Не удалось скопировать", 'error');
        });
}

// PROFILE AND SETTINGS LOGIC
async function loadProfileData() {
    try {
        const response = await fetch('/api/profile');
        const data = await response.json();
        profileData = data;
        
        // Prefill modal
        inputApiKey.value = data.gemini_api_key || '';
        inputProfile.value = data.user_profile || '';
        
        // Render channels preview
        channelsPreview.innerHTML = '';
        data.channels.forEach(ch => {
            const item = document.createElement('div');
            item.className = 'channel-preview-item';
            item.innerHTML = `<i class="fa-brands fa-telegram"></i> <span>@${ch.username} (${ch.name})</span>`;
            channelsPreview.appendChild(item);
        });
    } catch (e) {
        console.error("Failed to load profile details", e);
    }
}

async function saveSettings(e) {
    e.preventDefault();
    
    const btnText = btnSaveSettings.innerText;
    btnSaveSettings.disabled = true;
    btnSaveSettings.innerText = "Сохранение...";
    
    try {
        const response = await fetch('/api/profile', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                gemini_api_key: inputApiKey.value.strip ? inputApiKey.value.strip() : inputApiKey.value.trim(),
                user_profile: inputProfile.value
            })
        });
        const data = await response.json();
        
        if (data.success) {
            showToast("Настройки профиля сохранены!");
            closeSettings();
            loadProfileData(); // Reload config
        } else {
            showToast(`Ошибка сохранения: ${data.error}`, 'error');
        }
    } catch (err) {
        showToast("Сервер не отвечает", 'error');
    } finally {
        btnSaveSettings.disabled = false;
        btnSaveSettings.innerText = btnText;
    }
}

function openSettings() {
    loadProfileData(); // Ensure fresh values
    settingsModal.classList.remove('hidden');
}

function closeSettings() {
    settingsModal.classList.add('hidden');
}

// FORMAT TIME AGO Helper
function formatTimeAgo(date) {
    const seconds = Math.floor((new Date() - date) / 1000);
    
    let interval = Math.floor(seconds / 31536000);
    if (interval >= 1) return date.toLocaleDateString();
    
    interval = Math.floor(seconds / 2592000);
    if (interval >= 1) return date.toLocaleDateString();
    
    interval = Math.floor(seconds / 86400);
    if (interval >= 1) {
        if (interval === 1) return 'Вчера';
        return `${interval} дн. назад`;
    }
    
    interval = Math.floor(seconds / 3600);
    if (interval >= 1) {
        if (interval === 1) return '1 час назад';
        if (interval < 5) return `${interval} часа назад`;
        return `${interval} часов назад`;
    }
    
    interval = Math.floor(seconds / 60);
    if (interval >= 1) return `${interval} мин. назад`;
    
    return 'Только что';
}

// BADGE HELPER FUNCTIONS
function getStatusBadgeText(status) {
    const states = {
        new: 'Новый',
        reviewed: 'Просмотрен',
        interested: 'Избранное',
        replied: 'Откликнулся',
        ignored: 'Скрыт'
    };
    return states[status] || status;
}

function getStatusIconClass(status) {
    const icons = {
        new: 'fa-regular fa-bell',
        reviewed: 'fa-solid fa-eye',
        interested: 'fa-solid fa-star',
        replied: 'fa-solid fa-paper-plane',
        ignored: 'fa-solid fa-eye-slash'
    };
    return icons[status] || '';
}

function getStatusSuccessToastMessage(status) {
    const msgs = {
        interested: "Добавлено в избранное!",
        replied: "Отмечено как отправленное!",
        ignored: "Заказ скрыт из списка."
    };
    return msgs[status] || "Успешно!";
}

// TOAST SYSTEM
function showToast(message, type = 'success') {
    toastNotification.innerText = message;
    
    // Style based on type
    if (type === 'error') {
        toastNotification.style.borderColor = 'var(--accent-red)';
        toastNotification.style.boxShadow = '0 10px 25px rgba(239, 68, 68, 0.2)';
    } else {
        toastNotification.style.borderColor = 'var(--primary)';
        toastNotification.style.boxShadow = '0 10px 25px rgba(99, 102, 241, 0.2)';
    }
    
    toastNotification.classList.remove('hidden');
    
    setTimeout(() => {
        toastNotification.classList.add('hidden');
    }, 3000);
}

// LOADER & ERROR HELPERS FOR JOBS LIST
function showJobsListLoader() {
    jobsListEl.innerHTML = `
        <div class="loading-state">
            <i class="fa-solid fa-circle-notch fa-spin"></i>
            <p>Загрузка объявлений...</p>
        </div>
    `;
}

function showJobsListError(err) {
    jobsListEl.innerHTML = `
        <div class="loading-state">
            <i class="fa-solid fa-triangle-exclamation" style="color: var(--accent-red);"></i>
            <p>Ошибка загрузки: ${err.message || err}</p>
        </div>
    `;
}

// UPDATE UNREAD BADGE COUNTER IN SIDEBAR
async function updateUnreadBadge() {
    try {
        const response = await fetch('/api/jobs/unread_count');
        const data = await response.json();
        const badge = document.getElementById('unread-badge');
        if (badge) {
            if (data.count > 0) {
                badge.innerText = data.count;
                badge.classList.remove('hidden');
            } else {
                badge.classList.add('hidden');
            }
        }
    } catch (e) {
        console.error("Failed to update unread badge counter", e);
    }
}
