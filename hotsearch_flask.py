# hotsearch_web.py - 单一文件部署版
from flask import Flask, render_template_string, jsonify, request
import requests
from bs4 import BeautifulSoup
import re
import time
import threading
from datetime import datetime
from urllib.parse import quote
import os

app = Flask(__name__)

# ============ HTML模板 ============
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>热搜聚合看板 - Web版</title>
    <style>
        /* 基础样式 */
        * { margin: 0; padding: 0; box-sizing: border-box; font-family: "Microsoft YaHei", sans-serif; }
        body { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; padding: 10px; }
        
        /* 主容器 */
        .container { 
            max-width: 420px; margin: 0 auto; background: white; 
            border-radius: 15px; box-shadow: 0 10px 30px rgba(0,0,0,0.2); overflow: hidden; 
        }
        
        /* 顶部三热搜 */
        .top-bar { background: #2c3e50; color: white; }
        .top-item { 
            padding: 14px 20px; cursor: pointer; transition: all 0.3s; 
            border-bottom: 1px solid rgba(255,255,255,0.1); display: flex; align-items: center; 
            font-size: 14px; 
        }
        .top-item:hover { opacity: 0.9; padding-left: 25px; }
        .top-item.weibo { background: #e74c3c; }
        .top-item.baidu { background: #2529D8; }
        .top-item.douyin { background: #9b59b6; }
        .platform-icon { margin-right: 10px; font-weight: bold; }
        
        /* 标签页 */
        .tabs { display: flex; background: #34495e; }
        .tab-btn { 
            flex: 1; padding: 15px 5px; border: none; background: transparent; 
            color: white; cursor: pointer; font-size: 15px; text-align: center; 
            transition: all 0.3s; position: relative; 
        }
        .tab-btn.active { background: #2c3e50; border-bottom: 3px solid #3498db; }
        .countdown { 
            position: absolute; top: 5px; right: 5px; font-size: 11px; 
            background: rgba(255,255,255,0.2); border-radius: 10px; padding: 2px 6px; 
        }
        
        /* 热搜列表 */
        .tab-content { padding: 10px; max-height: 400px; overflow-y: auto; }
        .hot-list { list-style: none; }
        .hot-item { 
            padding: 12px 10px; border-bottom: 1px solid #eee; cursor: pointer; 
            transition: background 0.2s; display: flex; align-items: center; font-size: 14px; 
        }
        .hot-item:hover { background: #f8f9fa; }
        .rank { width: 30px; font-weight: bold; color: #666; flex-shrink: 0; }
        .rank-1 { color: #ff2600 !important; }
        .rank-2 { color: #ff6b00 !important; }
        .rank-3 { color: #ffa600 !important; }
        .title { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .hot-value { 
            background: #ffeaa7; color: #d63031; padding: 2px 8px; border-radius: 10px; 
            font-size: 12px; margin-left: 8px; flex-shrink: 0; 
        }
        
        /* 广州专区 */
        .special-zone { 
            margin: 15px; padding: 15px; background: #f8f9fa; 
            border-radius: 10px; border: 1px solid #e9ecef; 
        }
        .zone-header { 
            display: flex; justify-content: space-between; 
            align-items: center; margin-bottom: 10px; 
        }
        .zone-header h3 { color: #2d3436; font-size: 16px; }
        .refresh-btn { 
            background: #3498db; color: white; border: none; padding: 6px 12px; 
            border-radius: 5px; cursor: pointer; font-size: 13px; 
        }
        
        /* 高频词 */
        .keywords-grid { 
            display: grid; grid-template-columns: repeat(3, 1fr); 
            gap: 8px; margin-top: 10px; 
        }
        .keyword-item { 
            background: white; border: 1px solid #dfe6e9; padding: 10px; 
            text-align: center; border-radius: 8px; cursor: pointer; transition: all 0.3s; 
        }
        .keyword-item:hover { background: #a29bfe; color: white; transform: translateY(-2px); }
        
        /* 底部信息 */
        .footer { 
            background: #34495e; color: white; padding: 12px 20px; 
            display: flex; justify-content: space-between; align-items: center; font-size: 13px; 
        }
        .update-time { display: flex; align-items: center; gap: 5px; }
        .status { background: #2ecc71; padding: 4px 10px; border-radius: 12px; font-size: 12px; }
        
        /* 响应式 */
        @media (max-width: 480px) { 
            .container { border-radius: 10px; } 
            .hot-item { font-size: 13px; padding: 10px 8px; } 
        }
        
        /* 加载动画 */
        .loading { 
            text-align: center; padding: 20px; color: #7f8c8d; 
            display: flex; flex-direction: column; align-items: center; 
        }
        .spinner { 
            width: 40px; height: 40px; border: 4px solid #f3f3f3; 
            border-top: 4px solid #3498db; border-radius: 50%; 
            animation: spin 1s linear infinite; margin-bottom: 10px; 
        }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
    </style>
</head>
<body>
    <div class="container">
        <!-- 顶部三行热搜 -->
        <div class="top-bar">
            <div class="top-item weibo" onclick="openSearch('weibo')">
                <span class="platform-icon">微</span>
                <span class="top-title" id="top-weibo">加载中...</span>
            </div>
            <div class="top-item baidu" onclick="openSearch('baidu')">
                <span class="platform-icon">百</span>
                <span class="top-title" id="top-baidu">加载中...</span>
            </div>
            <div class="top-item douyin" onclick="openSearch('douyin')">
                <span class="platform-icon">抖</span>
                <span class="top-title" id="top-douyin">加载中...</span>
            </div>
        </div>
        
        <!-- 标签页 -->
        <div class="tabs">
            <button class="tab-btn active" onclick="switchTab('weibo')" id="tab-weibo">
                微博热搜
                <span class="countdown" id="countdown-weibo">60s</span>
            </button>
            <button class="tab-btn" onclick="switchTab('baidu')" id="tab-baidu">
                百度热搜
                <span class="countdown" id="countdown-baidu">60s</span>
            </button>
            <button class="tab-btn" onclick="switchTab('douyin')" id="tab-douyin">
                抖音热榜
                <span class="countdown" id="countdown-douyin">60s</span>
            </button>
        </div>
        
        <!-- 热搜列表 -->
        <div class="tab-content">
            <!-- 微博热搜列表 -->
            <div id="weibo-content" class="tab-pane active">
                <div class="loading" id="weibo-loading">
                    <div class="spinner"></div>
                    <div>正在加载微博热搜...</div>
                </div>
                <ul class="hot-list" id="weibo-list" style="display:none;"></ul>
            </div>
            
            <!-- 百度热搜列表 -->
            <div id="baidu-content" class="tab-pane" style="display:none;">
                <div class="loading" id="baidu-loading">
                    <div class="spinner"></div>
                    <div>正在加载百度热搜...</div>
                </div>
                <ul class="hot-list" id="baidu-list" style="display:none;"></ul>
            </div>
            
            <!-- 抖音热榜列表 -->
            <div id="douyin-content" class="tab-pane" style="display:none;">
                <div class="loading" id="douyin-loading">
                    <div class="spinner"></div>
                    <div>正在加载抖音热榜...</div>
                </div>
                <ul class="hot-list" id="douyin-list" style="display:none;"></ul>
            </div>
        </div>
        
        <!-- 广州专区 -->
        <div class="special-zone">
            <div class="zone-header">
                <h3>📌 广州相关热搜</h3>
                <button class="refresh-btn" onclick="refreshGuangzhou()">刷新</button>
            </div>
            <div class="loading" id="guangzhou-loading" style="display:none;">
                <div class="spinner" style="width:20px;height:20px;border-width:2px;"></div>
            </div>
            <ul class="hot-list" id="guangzhou-list"></ul>
        </div>
        
        <!-- 高频关键词 -->
        <div class="special-zone">
            <h3>🔥 高频关键词</h3>
            <div class="loading" id="keywords-loading" style="display:none;">
                <div class="spinner" style="width:20px;height:20px;border-width:2px;"></div>
            </div>
            <div class="keywords-grid" id="keywords-grid"></div>
        </div>
        
        <!-- 底部信息 -->
        <div class="footer">
            <div class="update-time">
                <span>🕒 最后更新: <span id="update-time">--</span></span>
            </div>
            <div class="status" id="status-indicator">● 实时更新</div>
        </div>
    </div>

    <script>
        // 全局状态
        let currentTab = 'weibo';
        let countdowns = { weibo: 60, baidu: 60, douyin: 60 };
        let countdownInterval;
        let topTitles = { weibo: '', baidu: '', douyin: '' };
        
        // 切换标签页
        function switchTab(tab) {
            if (currentTab === tab) return;
            
            currentTab = tab;
            
            // 更新按钮状态
            document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
            document.getElementById(`tab-${tab}`).classList.add('active');
            
            // 更新内容显示
            document.querySelectorAll('.tab-pane').forEach(pane => {
                pane.style.display = 'none';
                pane.classList.remove('active');
            });
            document.getElementById(`${tab}-content`).style.display = 'block';
            document.getElementById(`${tab}-content`).classList.add('active');
            
            // 重置该标签页的倒计时
            countdowns[tab] = 60;
            updateCountdownDisplay();
            
            // 如果当前标签页没有数据，则加载
            if (document.getElementById(`${tab}-list`).children.length === 0) {
                loadTabData(tab);
            }
        }
        
        // 加载标签页数据
        async function loadTabData(tab) {
            const loadingEl = document.getElementById(`${tab}-loading`);
            const listEl = document.getElementById(`${tab}-list`);
            
            loadingEl.style.display = 'flex';
            listEl.style.display = 'none';
            
            try {
                const response = await fetch(`/api/hot/${tab}`);
                const data = await response.json();
                
                if (data.success) {
                    renderHotList(tab, data.data);
                    // 更新顶部热搜
                    if (data.data.length > 0) {
                        topTitles[tab] = data.data[0].title;
                        updateTopTitle(tab, data.data[0].title);
                    }
                }
            } catch (error) {
                console.error(`加载${tab}数据失败:`, error);
                listEl.innerHTML = `<li style="padding:20px;text-align:center;color:#95a5a6;">加载失败，请刷新页面</li>`;
            } finally {
                loadingEl.style.display = 'none';
                listEl.style.display = 'block';
            }
        }
        
        // 渲染热搜列表
        function renderHotList(platform, items) {
            const listEl = document.getElementById(`${platform}-list`);
            listEl.innerHTML = '';
            
            items.forEach((item, index) => {
                const li = document.createElement('li');
                li.className = 'hot-item';
                li.onclick = () => openSearch(platform, item.title);
                
                const rankClass = index < 3 ? `rank-${index + 1}` : '';
                li.innerHTML = `
                    <span class="rank ${rankClass}">${index + 1}.</span>
                    <span class="title">${item.title}</span>
                    ${item.hot ? `<span class="hot-value">${item.hot}</span>` : ''}
                `;
                
                listEl.appendChild(li);
            });
        }
        
        // 更新顶部标题
        function updateTopTitle(platform, title) {
            const el = document.getElementById(`top-${platform}`);
            const shortTitle = title.length > 20 ? title.substring(0, 20) + '...' : title;
            el.textContent = shortTitle;
        }
        
        // 打开搜索链接
        function openSearch(platform, keyword) {
            if (!keyword && topTitles[platform]) {
                keyword = topTitles[platform];
            } else if (!keyword) {
                return;
            }
            
            const encodedKeyword = encodeURIComponent(keyword);
            const urls = {
                'weibo': `https://s.weibo.com/weibo?q=${encodedKeyword}`,
                'baidu': `https://www.baidu.com/s?wd=${encodedKeyword}`,
                'douyin': `https://www.douyin.com/search/${encodedKeyword}`
            };
            
            window.open(urls[platform] || urls['baidu'], '_blank');
        }
        
        // 刷新广州专区
        async function refreshGuangzhou() {
            const loadingEl = document.getElementById('guangzhou-loading');
            const listEl = document.getElementById('guangzhou-list');
            
            loadingEl.style.display = 'flex';
            
            try {
                const response = await fetch('/api/guangzhou');
                const data = await response.json();
                
                listEl.innerHTML = '';
                
                if (data.success && data.data.length > 0) {
                    data.data.forEach(item => {
                        const li = document.createElement('li');
                        li.className = 'hot-item';
                        li.onclick = () => openSearch(item.platform, item.title);
                        
                        const shortTitle = item.title.length > 25 ? item.title.substring(0, 25) + '...' : item.title;
                        li.innerHTML = `
                            <span class="rank">${item.rank}.</span>
                            <span class="title">${shortTitle}</span>
                            <span style="color:#636e72; font-size:12px; margin-left:8px;">${item.platform}</span>
                        `;
                        
                        listEl.appendChild(li);
                    });
                } else {
                    listEl.innerHTML = '<li style="padding:15px; text-align:center; color:#95a5a6;">暂无广州相关热搜</li>';
                }
                
                updateTime();
            } catch (error) {
                console.error('刷新广州专区失败:', error);
                listEl.innerHTML = '<li style="padding:15px; text-align:center; color:#e74c3c;">刷新失败，请重试</li>';
            } finally {
                loadingEl.style.display = 'none';
            }
        }
        
        // 加载高频关键词
        async function loadKeywords() {
            const loadingEl = document.getElementById('keywords-loading');
            const gridEl = document.getElementById('keywords-grid');
            
            loadingEl.style.display = 'flex';
            gridEl.innerHTML = '';
            
            try {
                const response = await fetch('/api/keywords');
                const data = await response.json();
                
                if (data.success) {
                    data.data.forEach(kw => {
                        const div = document.createElement('div');
                        div.className = 'keyword-item';
                        div.onclick = () => searchKeyword(kw.word);
                        div.innerHTML = `${kw.word} <small>(${kw.count})</small>`;
                        gridEl.appendChild(div);
                    });
                    
                    if (data.data.length === 0) {
                        gridEl.innerHTML = '<div style="grid-column:1/4;text-align:center;padding:20px;color:#95a5a6;">暂无高频关键词</div>';
                    }
                }
            } catch (error) {
                console.error('加载关键词失败:', error);
                gridEl.innerHTML = '<div style="grid-column:1/4;text-align:center;padding:20px;color:#e74c3c;">加载失败</div>';
            } finally {
                loadingEl.style.display = 'none';
            }
        }
        
        // 搜索关键词
        function searchKeyword(keyword) {
            openSearch(currentTab, keyword);
        }
        
        // 倒计时更新
        function updateCountdownDisplay() {
            Object.keys(countdowns).forEach(platform => {
                const element = document.getElementById(`countdown-${platform}`);
                if (element) {
                    element.textContent = `${countdowns[platform]}s`;
                }
            });
        }
        
        // 开始倒计时
        function startCountdown() {
            clearInterval(countdownInterval);
            
            countdownInterval = setInterval(() => {
                Object.keys(countdowns).forEach(platform => {
                    countdowns[platform]--;
                    
                    if (countdowns[platform] <= 0) {
                        countdowns[platform] = 60;
                        
                        // 自动刷新当前显示的标签页
                        if (platform === currentTab) {
                            refreshCurrentTab();
                        }
                    }
                });
                
                updateCountdownDisplay();
            }, 1000);
        }
        
        // 刷新当前标签页
        async function refreshCurrentTab() {
            try {
                const response = await fetch(`/api/hot/${currentTab}`);
                const data = await response.json();
                
                if (data.success) {
                    renderHotList(currentTab, data.data);
                    
                    // 更新顶部热搜
                    if (data.data.length > 0) {
                        topTitles[currentTab] = data.data[0].title;
                        updateTopTitle(currentTab, data.data[0].title);
                    }
                    
                    updateTime();
                }
            } catch (error) {
                console.error('刷新失败:', error);
            }
        }
        
        // 更新时间显示
        function updateTime() {
            const now = new Date();
            const timeStr = now.toLocaleString('zh-CN');
            document.getElementById('update-time').textContent = timeStr;
        }
        
        // 初始化应用
        async function initializeApp() {
            // 启动倒计时
            startCountdown();
            
            // 加载默认标签页数据
            await loadTabData('weibo');
            
            // 加载广州专区和关键词
            await refreshGuangzhou();
            await loadKeywords();
            
            // 更新时间
            updateTime();
            
            // 设置状态指示器为正常
            document.getElementById('status-indicator').textContent = '● 实时更新';
            document.getElementById('status-indicator').style.background = '#2ecc71';
            
            // 添加交互效果
            document.querySelectorAll('.hot-item').forEach(item => {
                item.addEventListener('mouseenter', function() {
                    this.style.backgroundColor = '#f1f2f6';
                });
                item.addEventListener('mouseleave', function() {
                    this.style.backgroundColor = '';
                });
            });
        }
        
        // 页面加载完成后初始化
        document.addEventListener('DOMContentLoaded', initializeApp);
    </script>
</body>
</html>
'''

# ============ 数据抓取函数 ============
cache_data = {
    'weibo': {'data': [], 'time': 0, 'lock': threading.Lock()},
    'baidu': {'data': [], 'time': 0, 'lock': threading.Lock()},
    'douyin': {'data': [], 'time': 0, 'lock': threading.Lock()}
}
CACHE_TIMEOUT = 60  # 缓存60秒

def get_weibo_hot_search():
    """获取微博热搜（带缓存和线程锁）"""
    with cache_data['weibo']['lock']:
        now = time.time()
        cache = cache_data['weibo']
        
        # 检查缓存是否有效
        if now - cache['time'] < CACHE_TIMEOUT and cache['data']:
            return cache['data']
        
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            }
            
            resp = requests.get(
                "https://s.weibo.com/top/summary", 
                headers=headers, 
                timeout=10
            )
            
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, 'html.parser')
                tbody = soup.find('tbody')
                items = []
                
                if tbody:
                    for i, row in enumerate(tbody.find_all('tr')[1:31]):  # 取前30条
                        title_tag = row.find('a')
                        hot_tag = row.find('span')
                        if title_tag:
                            title = title_tag.text.strip()
                            items.append({
                                'rank': i + 1,
                                'title': title,
                                'hot': hot_tag.text.strip() if hot_tag else '',
                                'url': f"https://s.weibo.com/weibo?q={quote(title)}",
                                'platform': 'weibo'
                            })
                
                cache_data['weibo']['data'] = items
                cache_data['weibo']['time'] = now
                return items
                
        except Exception as e:
            print(f"微博抓取失败: {e}")
        
        # 返回缓存或模拟数据
        return cache['data'] or get_mock_data('weibo')

def get_baidu_hot_search():
    """获取百度热搜"""
    with cache_data['baidu']['lock']:
        now = time.time()
        cache = cache_data['baidu']
        
        if now - cache['time'] < CACHE_TIMEOUT and cache['data']:
            return cache['data']
        
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            }
            
            resp = requests.get(
                "https://top.baidu.com/board?tab=realtime", 
                headers=headers, 
                timeout=10
            )
            
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")
                
                # 尝试多种选择器，因为百度页面结构可能变化
                selectors = [
                    "div.c-single-text-ellipsis", 
                    "div.title_1Yorq", 
                    "div.content_1YWBm",
                    "div[class*='title']",
                    "div[class*='content']"
                ]
                
                items = []
                for selector in selectors:
                    divs = soup.select(selector)
                    if divs and len(divs) > 10:  # 如果找到了足够多的元素
                        for i, div in enumerate(divs[1:31]):  # 跳过第一个，取30个
                            title = div.get_text(strip=True)
                            if title and len(title) > 1:  # 过滤空标题和单个字符
                                items.append({
                                    'rank': i + 1,
                                    'title': title,
                                    'hot': '',
                                    'url': f"https://www.baidu.com/s?wd={quote(title)}",
                                    'platform': 'baidu'
                                })
                        break
                
                if items:
                    cache_data['baidu']['data'] = items[:30]
                    cache_data['baidu']['time'] = now
                    return items[:30]
                
        except Exception as e:
            print(f"百度抓取失败: {e}")
        
        return cache['data'] or get_mock_data('baidu')

def get_douyin_hot_search():
    """获取抖音热榜"""
    with cache_data['douyin']['lock']:
        now = time.time()
        cache = cache_data['douyin']
        
        if now - cache['time'] < CACHE_TIMEOUT and cache['data']:
            return cache['data']
        
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Referer': 'https://www.douyin.com/',
                'Accept': 'application/json, text/plain, */*',
            }
            
            resp = requests.get(
                "https://www.iesdouyin.com/web/api/v2/hotsearch/billboard/word/",
                headers=headers,
                timeout=10
            )
            
            if resp.status_code == 200:
                data = resp.json()
                items = []
                
                if 'word_list' in data:
                    for i, item in enumerate(data['word_list'][:30]):
                        word = item.get('word', '')
                        if word:
                            items.append({
                                'rank': i + 1,
                                'title': word,
                                'hot': str(item.get('hot_value', 0)),
                                'url': f"https://www.douyin.com/search/{quote(word)}",
                                'platform': 'douyin'
                            })
                
                cache_data['douyin']['data'] = items
                cache_data['douyin']['time'] = now
                return items
                
        except Exception as e:
            print(f"抖音抓取失败: {e}")
        
        return cache['data'] or get_mock_data('douyin')

def get_mock_data(platform):
    """模拟数据，防止API完全失效"""
    mock_titles = {
        "weibo": [
            "广州车展今日盛大开幕，新能源车型备受关注",
            "春节档电影票房创新高，多部影片破纪录",
            "广州气温骤降，市民注意保暖防寒",
            "科技新品发布会在广州举行",
            "广州地铁新线试运行，方便市民出行"
        ],
        "baidu": [
            "最新科技资讯速递",
            "广州十大必吃美食推荐",
            "股市行情分析与解读",
            "广州塔灯光秀时间调整",
            "教育新规正式落地实施"
        ],
        "douyin": [
            "广州网红打卡地合集分享",
            "热门舞蹈挑战赛开始",
            "广州早茶探店vlog走红",
            "萌宠日常趣味视频",
            "广州夜景航拍美不胜收"
        ]
    }
    
    titles = mock_titles.get(platform, [])
    return [{
        'rank': i + 1,
        'title': t,
        'hot': f"{10000 - i * 500}",
        'url': "#",
        'platform': platform
    } for i, t in enumerate(titles)]

def get_guangzhou_items():
    """获取广州相关热搜"""
    all_data = []
    
    # 获取三个平台的数据
    platforms = ['weibo', 'baidu', 'douyin']
    for platform in platforms:
        data = globals()[f'get_{platform}_hot_search']()
        for item in data:
            if "广州" in item['title']:
                item['platform'] = platform
                all_data.append(item)
    
    # 按平台排序
    all_data.sort(key=lambda x: {'weibo': 0, 'baidu': 1, 'douyin': 2}.get(x['platform'], 3))
    
    return all_data[:15]

def get_top_keywords():
    """获取高频关键词"""
    all_titles = []
    
    # 收集所有标题
    for platform in ['weibo', 'baidu', 'douyin']:
        data = globals()[f'get_{platform}_hot_search']()
        all_titles.extend([item['title'] for item in data])
    
    # 简单中文分词统计
    stop_words = {"的", "了", "是", "在", "和", "有", "就", "不", "我", "也", "很"}
    keyword_count = {}
    
    for title in all_titles:
        # 提取2-3个中文字符的词语
        words = re.findall(r'[\u4e00-\u9fa5]{2,3}', title)
        for word in words:
            if word not in stop_words and len(word.strip()) > 0:
                keyword_count[word] = keyword_count.get(word, 0) + 1
    
    # 取前9个高频词
    top_keywords = sorted(keyword_count.items(), key=lambda x: x[1], reverse=True)[:9]
    
    return [{'word': k, 'count': v} for k, v in top_keywords]

# ============ Flask路由 ============
@app.route('/')
def index():
    """主页面"""
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/hot/<platform>')
def api_hot(platform):
    """API接口：获取热搜数据"""
    platform = platform.lower()
    
    if platform == 'weibo':
        data = get_weibo_hot_search()
    elif platform == 'baidu':
        data = get_baidu_hot_search()
    elif platform == 'douyin':
        data = get_douyin_hot_search()
    else:
        return jsonify({'success': False, 'error': '不支持的平台'})
    
    return jsonify({
        'success': True,
        'data': data[:20],  # 只返回前20条
        'count': len(data),
        'timestamp': time.time()
    })

@app.route('/api/guangzhou')
def api_guangzhou():
    """API接口：获取广州相关热搜"""
    data = get_guangzhou_items()
    
    return jsonify({
        'success': True,
        'data': data,
        'count': len(data),
        'timestamp': time.time()
    })

@app.route('/api/keywords')
def api_keywords():
    """API接口：获取高频关键词"""
    data = get_top_keywords()
    
    return jsonify({
        'success': True,
        'data': data,
        'count': len(data),
        'timestamp': time.time()
    })

@app.route('/api/refresh/<platform>')
def api_refresh(platform):
    """API接口：强制刷新缓存"""
    platform = platform.lower()
    
    if platform in cache_data:
        cache_data[platform]['time'] = 0  # 使缓存失效
        data = globals()[f'get_{platform}_hot_search']()
        
        return jsonify({
            'success': True,
            'message': f'{platform}缓存已刷新',
            'data': data[:20],
            'timestamp': time.time()
        })
    
    return jsonify({'success': False, 'error': '不支持的平台'})

@app.route('/api/status')
def api_status():
    """API接口：检查服务状态"""
    status = {
        'service': 'running',
        'timestamp': time.time(),
        'cache': {},
        'version': '1.0.0'
    }
    
    for platform in cache_data:
        cache = cache_data[platform]
        age = time.time() - cache['time']
        status['cache'][platform] = {
            'age': round(age, 1),
            'count': len(cache['data']),
            'valid': age < CACHE_TIMEOUT
        }
    
    return jsonify(status)

@app.route('/health')
def health_check():
    """健康检查端点（用于Railway监控）"""
    return jsonify({'status': 'healthy', 'timestamp': time.time()})

# ============ 主程序 ============
if __name__ == '__main__':
    # 预加载数据，提高首次访问速度
    print("正在预加载热搜数据...")
    threads = []
    
    def preload_platform(platform):
        try:
            globals()[f'get_{platform}_hot_search']()
            print(f"  {platform}数据预加载完成")
        except Exception as e:
            print(f"  {platform}数据预加载失败: {e}")
    
    for platform in ['weibo', 'baidu', 'douyin']:
        thread = threading.Thread(target=preload_platform, args=(platform,))
        threads.append(thread)
        thread.start()
    
    for thread in threads:
        thread.join()
    
    print("数据预加载完成，启动Flask应用...")
    
    # 获取端口（Railway会设置PORT环境变量）
    port = int(os.environ.get('PORT', 8000))
    
    # 启动Flask应用
    app.run(
        host='0.0.0.0', 
        port=port, 
        debug=False,  # 生产环境设为False
        threaded=True  # 启用多线程处理请求
    )