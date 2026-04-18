// 前端逻辑 - 多视频支持
const API_BASE = 'http://localhost:8000/api';
const MAX_VIDEO_SIZE = 5 * 1024 * 1024 * 1024; // 5GB 前端校验

// task_id -> { card, eventSource, filename }
const tasks = new Map();

// DOM 元素
const videoFileInput = document.getElementById('videoFile');
const fileNameSpan = document.getElementById('fileName');
const selectedList = document.getElementById('selectedList');
const promptInput = document.getElementById('promptInput');
const startBtn = document.getElementById('startBtn');
const cardsSection = document.getElementById('cardsSection');
const videoCards = document.getElementById('videoCards');
const cardTemplate = document.getElementById('videoCardTemplate');

// 格式化文件大小
function formatSize(bytes) {
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    if (bytes < 1024 * 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
    return `${(bytes / 1024 / 1024 / 1024).toFixed(2)} GB`;
}

// 视频文件选择
videoFileInput.addEventListener('change', () => {
    const files = Array.from(videoFileInput.files);
    selectedList.innerHTML = '';

    if (files.length === 0) {
        fileNameSpan.textContent = '点击选择一个或多个视频文件';
    } else {
        fileNameSpan.textContent = `已选择 ${files.length} 个视频`;
        files.forEach((file) => {
            const li = document.createElement('li');
            const oversized = file.size > MAX_VIDEO_SIZE;
            li.className = oversized ? 'selected-item oversized' : 'selected-item';
            li.textContent = `${file.name} — ${formatSize(file.size)}${oversized ? ' (超过 5GB，将被拒绝)' : ''}`;
            selectedList.appendChild(li);
        });
    }

    checkStartButton();
});

// 检测目标输入
promptInput.addEventListener('input', checkStartButton);

// 检查是否可以开始
function checkStartButton() {
    const hasFiles = videoFileInput.files.length > 0;
    const hasPrompt = promptInput.value.trim().length > 0;
    startBtn.disabled = !(hasFiles && hasPrompt);
}

// 开始检测
startBtn.addEventListener('click', async () => {
    const files = Array.from(videoFileInput.files);
    const prompt = promptInput.value.trim();

    if (files.length === 0 || !prompt) {
        alert('请选择至少一个视频文件并输入检测目标');
        return;
    }

    const oversized = files.filter((f) => f.size > MAX_VIDEO_SIZE);
    if (oversized.length > 0) {
        alert(`以下文件超过 5GB 限制：\n${oversized.map((f) => f.name).join('\n')}`);
        return;
    }

    try {
        startBtn.disabled = true;
        cardsSection.style.display = 'block';

        // 1. 批量上传
        const formData = new FormData();
        files.forEach((file) => formData.append('files', file));

        const uploadRes = await fetch(`${API_BASE}/upload`, {
            method: 'POST',
            body: formData
        });

        if (!uploadRes.ok) {
            throw new Error(`上传失败：HTTP ${uploadRes.status}`);
        }

        const uploadData = await uploadRes.json();
        const uploadResults = uploadData.tasks || [];

        // 2. 为每个结果创建卡片（成功的等待检测，失败的直接报错）
        const taskIdsToStart = [];
        uploadResults.forEach((result) => {
            if (result.task_id) {
                createCard(result.task_id, result.filename);
                taskIdsToStart.push(result.task_id);
            } else {
                createErrorCard(result.filename, result.error || '未知错误');
            }
        });

        if (taskIdsToStart.length === 0) {
            alert('没有可检测的视频');
            startBtn.disabled = false;
            return;
        }

        // 3. 批量启动检测
        const detectRes = await fetch(`${API_BASE}/detect_batch`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ task_ids: taskIdsToStart, prompt })
        });

        if (!detectRes.ok) {
            throw new Error(`启动检测失败：HTTP ${detectRes.status}`);
        }

        const detectData = await detectRes.json();

        // 4. 为每个已启动任务打开 SSE
        (detectData.started || []).forEach((taskId) => {
            updateCardStatus(taskId, '已提交');
            startSSEStream(taskId);
        });

        (detectData.skipped || []).forEach((item) => {
            updateCardError(item.task_id, item.reason);
        });

    } catch (error) {
        alert(`错误: ${error.message}`);
        startBtn.disabled = false;
    }
});

// 创建卡片
function createCard(taskId, filename) {
    const clone = cardTemplate.content.cloneNode(true);
    const card = clone.querySelector('.video-card');
    card.dataset.taskId = taskId;
    card.querySelector('.video-card-name').textContent = filename;
    videoCards.appendChild(card);

    const downloadBtn = card.querySelector('.btn-download');
    downloadBtn.addEventListener('click', () => {
        window.location.href = `${API_BASE}/download/${taskId}`;
    });

    tasks.set(taskId, { card, eventSource: null, filename });
}

// 创建错误卡片（上传阶段就失败的文件）
function createErrorCard(filename, errorMsg) {
    const clone = cardTemplate.content.cloneNode(true);
    const card = clone.querySelector('.video-card');
    card.classList.add('error');
    card.querySelector('.video-card-name').textContent = filename;
    card.querySelector('.video-card-status').textContent = '上传失败';
    card.querySelector('.error-text').textContent = errorMsg;
    videoCards.appendChild(card);
}

function getCard(taskId) {
    const entry = tasks.get(taskId);
    return entry ? entry.card : null;
}

function updateCardStatus(taskId, status) {
    const card = getCard(taskId);
    if (card) card.querySelector('.video-card-status').textContent = status;
}

function updateCardError(taskId, errorMsg) {
    const card = getCard(taskId);
    if (!card) return;
    card.classList.add('error');
    card.querySelector('.video-card-status').textContent = '失败';
    card.querySelector('.error-text').textContent = errorMsg;
}

// 启动 SSE 流
function startSSEStream(taskId) {
    const entry = tasks.get(taskId);
    if (!entry) return;

    const es = new EventSource(`${API_BASE}/stream/${taskId}`);
    entry.eventSource = es;

    es.onmessage = (event) => {
        const data = JSON.parse(event.data);
        const card = entry.card;

        if (data.type === 'status') {
            // 后端推送的实时状态
            const label = {
                pending: '待启动',
                queued: '排队中（等待 GPU）',
                running: data.device ? `检测中 (${data.device})` : '检测中',
            }[data.status] || data.status;
            card.querySelector('.video-card-status').textContent = label;

        } else if (data.type === 'progress') {
            card.querySelector('.video-progress').value = data.progress;
            card.querySelector('.progress-text').textContent = `${data.progress}%`;
            card.querySelector('.timestamp-text').textContent = data.timestamp;
            card.querySelector('.preview-image').src = data.image_base64;
            // 异步拉取总帧数
            fetchTaskStatus(taskId);

        } else if (data.type === 'complete') {
            es.close();
            if (data.status === 'completed') {
                card.querySelector('.video-card-status').textContent = '检测完成';
                card.querySelector('.video-progress').value = 100;
                card.querySelector('.progress-text').textContent = '100%';
                card.querySelector('.btn-download').disabled = false;
                card.classList.add('done');
            } else {
                updateCardError(taskId, data.error || '检测失败');
            }
            checkAllDone();
        }
    };

    es.onerror = () => {
        console.error(`SSE error for task ${taskId}`);
        es.close();
        updateCardError(taskId, '连接中断');
        checkAllDone();
    };
}

// 获取任务状态（总帧数）
async function fetchTaskStatus(taskId) {
    try {
        const res = await fetch(`${API_BASE}/task/${taskId}`);
        if (!res.ok) return;
        const data = await res.json();
        const card = getCard(taskId);
        if (card) {
            card.querySelector('.frame-text').textContent = `${data.current_frame} / ${data.total_frames} 帧`;
        }
    } catch (e) {
        console.error('Failed to fetch task status:', e);
    }
}

// 检查所有任务是否结束，恢复开始按钮
function checkAllDone() {
    const allDone = Array.from(tasks.values()).every(({ eventSource }) => {
        return !eventSource || eventSource.readyState === EventSource.CLOSED;
    });
    if (allDone) {
        startBtn.disabled = false;
    }
}
