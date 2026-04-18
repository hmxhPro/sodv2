// 前端逻辑
const API_BASE = 'http://localhost:8000/api';

let currentTaskId = null;
let eventSource = null;

// DOM 元素
const videoFileInput = document.getElementById('videoFile');
const fileNameSpan = document.getElementById('fileName');
const promptInput = document.getElementById('promptInput');
const startBtn = document.getElementById('startBtn');
const progressSection = document.getElementById('progressSection');
const resultSection = document.getElementById('resultSection');
const downloadSection = document.getElementById('downloadSection');
const statusText = document.getElementById('statusText');
const progressText = document.getElementById('progressText');
const progressBar = document.getElementById('progressBar');
const currentFrameSpan = document.getElementById('currentFrame');
const totalFramesSpan = document.getElementById('totalFrames');
const timestampSpan = document.getElementById('timestamp');
const resultImage = document.getElementById('resultImage');
const downloadBtn = document.getElementById('downloadBtn');

// 视频文件选择
videoFileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        fileNameSpan.textContent = file.name;
        checkStartButton();
    }
});

// 检测目标输入
promptInput.addEventListener('input', checkStartButton);

// 检查是否可以开始
function checkStartButton() {
    const hasFile = videoFileInput.files.length > 0;
    const hasPrompt = promptInput.value.trim().length > 0;
    startBtn.disabled = !(hasFile && hasPrompt);
}

// 开始检测
startBtn.addEventListener('click', async () => {
    const file = videoFileInput.files[0];
    const prompt = promptInput.value.trim();

    if (!file || !prompt) {
        alert('请选择视频文件并输入检测目标');
        return;
    }

    try {
        startBtn.disabled = true;
        statusText.textContent = '上传视频中...';
        progressSection.style.display = 'block';

        // 1. 上传视频
        const formData = new FormData();
        formData.append('file', file);

        const uploadRes = await fetch(`${API_BASE}/upload`, {
            method: 'POST',
            body: formData
        });

        if (!uploadRes.ok) {
            throw new Error('视频上传失败');
        }

        const uploadData = await uploadRes.json();
        currentTaskId = uploadData.task_id;

        // 2. 启动检测
        statusText.textContent = '启动检测任务...';
        const detectRes = await fetch(`${API_BASE}/detect`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                task_id: currentTaskId,
                prompt: prompt
            })
        });

        if (!detectRes.ok) {
            throw new Error('启动检测失败');
        }

        // 3. 开始接收 SSE 流
        statusText.textContent = '检测中...';
        resultSection.style.display = 'block';
        startSSEStream();

    } catch (error) {
        alert(`错误: ${error.message}`);
        startBtn.disabled = false;
        statusText.textContent = '检测失败';
    }
});

// 启动 SSE 流
function startSSEStream() {
    if (eventSource) {
        eventSource.close();
    }

    eventSource = new EventSource(`${API_BASE}/stream/${currentTaskId}`);

    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);

        if (data.type === 'progress') {
            // 更新进度
            progressBar.value = data.progress;
            progressText.textContent = `${data.progress}%`;
            currentFrameSpan.textContent = data.frame_id;
            timestampSpan.textContent = data.timestamp;

            // 更新结果图像
            resultImage.src = data.image_base64;

            // 获取总帧数（从任务状态）
            fetchTaskStatus();

        } else if (data.type === 'complete') {
            // 检测完成
            eventSource.close();

            if (data.status === 'completed') {
                statusText.textContent = '检测完成！';
                progressBar.value = 100;
                progressText.textContent = '100%';
                downloadSection.style.display = 'block';
            } else {
                statusText.textContent = `检测失败: ${data.error}`;
                alert(`检测失败: ${data.error}`);
            }
        }
    };

    eventSource.onerror = (error) => {
        console.error('SSE error:', error);
        eventSource.close();
        statusText.textContent = '连接中断';
    };
}

// 获取任务状态（用于获取总帧数）
async function fetchTaskStatus() {
    try {
        const res = await fetch(`${API_BASE}/task/${currentTaskId}`);
        if (res.ok) {
            const data = await res.json();
            totalFramesSpan.textContent = data.total_frames;
        }
    } catch (error) {
        console.error('Failed to fetch task status:', error);
    }
}

// 下载结果
downloadBtn.addEventListener('click', () => {
    if (currentTaskId) {
        window.location.href = `${API_BASE}/download/${currentTaskId}`;
    }
});
