from flask import Flask, jsonify, make_response
import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime
from urllib.parse import quote
import os  # 新增：导入os模块适配环境

app = Flask(__name__)

# ===================== 内嵌HTML页面（核心：单文件关键） =====================
HTML_CONTENT = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
    <title>热搜聚合看板</title>
    <style>
        * {margin:0; padding:0; box-sizing: border-box; font-family: "微软雅黑", sans-serif;}
        body {background: #f0f0f0; width: 420px; margin: 0 auto;}
        .top-search {background: #2c3e50; color: white; padding: 5px; margin: 3px; border:1px solid #ccc;}
        .top-item {padding: 8px 10px; cursor: pointer; font-size: 10px; margin: 2px 0;}
        .top-item:hover {background: #34495e;}
        .guangzhou-zone {background: #f8f9fa; border:1px solid #ccc; margin:3px; padding:3px;}
        #gzList {width:100%; border:none; font-size:10px; padding:3px; outline:none; background:white;}
        .keyword-zone {background: #f0f9ff; border:1px solid #ccc; margin:3px; display: flex; padding:3px; gap:3px;}
        .keyword-col {flex:1;}
        .keyword-box {width:100%; border:none; background: #f0f9ff; font-size:10px; height: 60px; outline:none; cursor: pointer;}
        .tabs {margin:0 3px;}
        .tab-header {display: flex; background: #eee;}
        .tab-btn {flex:1; border:none; padding:8px; cursor: pointer; background: #ddd; border-right:1px solid #ccc;}
        .tab-btn.active {background: white; font-weight: bold;}
        .tab-content {display: none; background: white; border:1px solid #ccc; border-top:none; height: 350px; overflow-y: auto;}
        .tab-content.active {display: block;}
        .tab-title {padding:8px 10px; color:white; display:flex; justify-content: space-between; align-items: center;}
        .weibo-title {background: #e74c3c;}
        .baidu-title {background: #2529D8;}
        .douyin-title {background: #9b59b6;}
        .refresh-btn {background: white; border:none; padding:3px 8px; border-radius:2px; cursor: pointer; font-size:9px;}
        .hot-list {list-style: none; padding:5px;}
        .hot-item {padding:6px 3px; font-size:10px; cursor: pointer; border-bottom:1px solid #f0f0f0;}
        .hot-item:hover {background: #f5f5f5;}
        .rank1-3 {color:#e74c3c;}
        .rank4-10 {color:#6A0DAD;}
        .footer {background: #34495e; color:#ecf0f1; padding:8px 10px; margin:3px; display:flex; justify-content: space-between; font-size:9px;}
    </style>
</head>
<body>
    <div class="top-search">
        <div class="top-item" id="weiboTop" onclick="topJump('weibo')">微博暂无数据</div>
        <div class="top-item" id="baiduTop" onclick="topJump('baidu')">百度暂无数据</div>
        <div class="top-item" id="douyinTop" onclick="topJump('douyin')">抖音暂无数据</div>
    </div>
    <div class="guangzhou-zone"><select id="gzList" onclick="gzJump()"></select></div>
    <div class="keyword-zone">
        <div class="keyword-col"><select class="keyword-box" id="leftKeyword" onclick="keywordClick(this)"></select></div>
        <div class="keyword-col"><select class="keyword-box" id="midKeyword" onclick="keywordClick(this)"></select></div>
        <div class="keyword-col"><select class="keyword-box" id="rightKeyword" onclick="keywordClick(this)"></select></div>
    </div>
    <div class="tabs">
        <div class="tab-header">
            <button class="tab-btn active" onclick="switchTab('weiboTab')">微博</button>
            <button class="tab-btn" onclick="switchTab('baiduTab')">百度</button>
            <button class="tab-btn" onclick="switchTab('douyinTab')">抖音</button>
        </div>
        <div class="tab-content active" id="weiboTab">
            <div class="tab-title weibo-title">
                <span>微博热搜</span>
                <button class="refresh-btn" id="weiboRefresh" onclick="manualRefresh('weibo')">刷新(60s)</button>
            </div>
            <ul class="hot-list" id="weiboList"></ul>
        </div>
        <div class="tab-content" id="baiduTab">
            <div class="tab-title baidu-title">
                <span>百度热搜</span>
                <button class="refresh-btn" id="baiduRefresh" onclick="manualRefresh('baidu')">刷新(60s)</button>
            </div>
            <ul class="hot-list" id="baiduList"></ul>
        </div>
        <div class="tab-content" id="douyinTab">
            <div class="tab-title douyin-title">
                <span>抖音热榜</span>
                <button class="refresh-btn" id="douyinRefresh" onclick="manualRefresh('douyin')">刷新(60s)</button>
            </div>
            <ul class="hot-list" id="douyinList"></ul>
        </div>
    </div>
    <div class="footer">
        <span id="lastUpdate">最后更新: --</span>
        <span>微博 | 百度 | 抖音</span>
    </div>
</body>
<script>
let originGzList = []; let currentKeyword = "";
let weiboTimer = 60, baiduTimer=60, douyinTimer=60;
let weiboInterval, baiduInterval, douyinInterval;

window.onload = function() {loadAllData();startCountdown();
    document.addEventListener('click', function(e) {
        if(!e.target.classList.contains('keyword-box') && e.target.id!='gzList' && currentKeyword!=""){
            renderGzList(originGzList);currentKeyword="";
            document.querySelectorAll('.keyword-box').forEach(box=>box.selectedIndex=-1);
        }
    })
}
function loadAllData() {
    fetch('/api/all_data').then(res=>res.json()).then(data=>{
        document.getElementById('weiboTop').innerText = data.weibo_top;
        document.getElementById('baiduTop').innerText = data.baidu_top;
        document.getElementById('douyinTop').innerText = data.douyin_top;
        renderHotList('weiboList', data.weibo_list);
        renderHotList('baiduList', data.baidu_list);
        renderHotList('douyinList', data.douyin_list);
        originGzList = data.guangzhou_list;renderGzList(originGzList);
        renderKeywords('leftKeyword', data.left_keywords);
        renderKeywords('midKeyword', data.mid_keywords);
        renderKeywords('rightKeyword', data.right_keywords);
        document.getElementById('lastUpdate').innerText = `最后更新: ${data.last_update}`;
    }).catch(err => {
        // 前端异常兜底
        console.error('加载数据失败:', err);
        alert('数据加载失败，显示本地示例数据');
        loadMockData();
    })
}

// 新增：前端mock数据兜底
function loadMockData() {
    const mockData = {
        weibo_top: "广州车展今日开幕",
        baidu_top: "广州十大必吃美食",
        douyin_top: "广州网红打卡地",
        weibo_list: [{"title":"广州车展今日开幕","hot":"99999"},{"title":"春节档票房新高","hot":"88888"},{"title":"广州气温骤降","hot":"77777"}],
        baidu_list: [{"title":"最新资讯速递","hot":""},{"title":"广州十大必吃美食","hot":""},{"title":"股市行情解读","hot":""}],
        douyin_list: [{"title":"广州网红打卡地","hot":"123456"},{"title":"热门舞蹈挑战","hot":"112233"},{"title":"广州早茶探店","hot":"101010"}],
        guangzhou_list: [{"title":"广州车展今日开幕","platform":"微博","rank":1,"hot":"99999"}],
        left_keywords: [["广州",3],["车展",2],["美食",1]],
        mid_keywords: [["春节",2],["气温",1],["早茶",1]],
        right_keywords: [["票房",1],["打卡",1],["探店",1]],
        last_update: new Date().toLocaleString()
    };
    document.getElementById('weiboTop').innerText = mockData.weibo_top;
    document.getElementById('baiduTop').innerText = mockData.baidu_top;
    document.getElementById('douyinTop').innerText = mockData.douyin_top;
    renderHotList('weiboList', mockData.weibo_list);
    renderHotList('baiduList', mockData.baidu_list);
    renderHotList('douyinList', mockData.douyin_list);
    originGzList = mockData.guangzhou_list;renderGzList(originGzList);
    renderKeywords('leftKeyword', mockData.left_keywords);
    renderKeywords('midKeyword', mockData.mid_keywords);
    renderKeywords('rightKeyword', mockData.right_keywords);
    document.getElementById('lastUpdate').innerText = `最后更新: ${mockData.last_update}`;
}

function renderHotList(id, list) {
    const ul = document.getElementById(id);ul.innerHTML = "";
    list.forEach((item, index) => {
        const li = document.createElement('li');li.className = 'hot-item';
        if(index<3) li.classList.add('rank1-3');
        else if(index<10) li.classList.add('rank4-10');
        let text = `${index+1 <10 ? ' '+ (index+1) : index+1}. ${item.title}`;
        if(item.hot) text += ` (${item.hot})`;
        li.innerText = text;li.onclick = () => listJump(id.split('List')[0], item.title);
        ul.appendChild(li);
    })
}
function renderGzList(list) {
    const select = document.getElementById('gzList');select.innerHTML = "";
    if(list.length ==0) {
        const option = document.createElement('option');
        option.innerText = "暂无广州相关热搜";select.appendChild(option);return;
    }
    list.forEach(item => {
        const option = document.createElement('option');
        option.innerText = `${item.title.length>22 ? item.title.slice(0,21)+'...' : item.title} (${item.platform}, ${item.rank})`;
        option.dataset.info = JSON.stringify(item);select.appendChild(option);
    })
}
function renderKeywords(id, list) {
    const select = document.getElementById(id);select.innerHTML = "";
    if(list.length ==0) {
        const option = document.createElement('option');
        option.innerText = "暂无高频词";select.appendChild(option);return;
    }
    list.forEach(item => {
        const option = document.createElement('option');
        option.innerText = `${item[0]} (${item[1]}次)`;select.appendChild(option);
    })
}
function switchTab(id) {
    document.querySelectorAll('.tab-btn').forEach(btn=>btn.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(tab=>tab.classList.remove('active'));
    event.target.classList.add('active');document.getElementById(id).classList.add('active');
}
function startCountdown() {
    weiboInterval = setInterval(()=>{weiboTimer--;document.getElementById('weiboRefresh').innerText=`刷新(${weiboTimer}s)`;if(weiboTimer<=0){manualRefresh('weibo');weiboTimer=60;}},1000);
    baiduInterval = setInterval(()=>{baiduTimer--;document.getElementById('baiduRefresh').innerText=`刷新(${baiduTimer}s)`;if(baiduTimer<=0){manualRefresh('baidu');baiduTimer=60;}},1000);
    douyinInterval = setInterval(()=>{douyinTimer--;document.getElementById('douyinRefresh').innerText=`刷新(${douyinTimer}s)`;if(douyinTimer<=0){manualRefresh('douyin');douyinTimer=60;}},1000);
}
function manualRefresh(platform) {
    fetch(`/api/refresh/${platform}`).then(res=>res.json()).then(()=>{
        loadAllData();
        if(platform=='weibo'){clearInterval(weiboInterval);weiboTimer=60;startCountdown();}
        if(platform=='baidu'){clearInterval(baiduInterval);baiduTimer=60;startCountdown();}
        if(platform=='douyin'){clearInterval(douyinInterval);douyinTimer=60;startCountdown();}
    }).catch(err => {
        console.error('刷新失败:', err);
        alert('刷新失败，显示本地示例数据');
        loadMockData();
    })
}
function topJump(platform) {
    let title = document.getElementById(`${platform}Top`).innerText;
    if(title.includes('暂无数据')) return;
    const urls = {weibo:`https://s.weibo.com/weibo?q=${encodeURIComponent(title)}`,baidu:`https://www.baidu.com/s?wd=${encodeURIComponent(title)}`,douyin:`https://www.douyin.com/search/${encodeURIComponent(title)}`};
    window.open(urls[platform], '_blank');
}
function listJump(platform, title) {
    const urls = {weibo:`https://s.weibo.com/weibo?q=${encodeURIComponent(title)}`,baidu:`https://www.baidu.com/s?wd=${encodeURIComponent(title)}`,douyin:`https://www.douyin.com/search/${encodeURIComponent(title)}`};
    window.open(urls[platform], '_blank');
}
function gzJump() {
    const select = document.getElementById('gzList');
    const selected = select.options[select.selectedIndex];
    if(!selected.dataset.info) return;
    const item = JSON.parse(selected.dataset.info);
    const urls = {微博:`https://s.weibo.com/weibo?q=${encodeURIComponent(item.title)}`,百度:`https://www.baidu.com/s?wd=${encodeURIComponent(item.title)}`,抖音:`https://www.douyin.com/search/${encodeURIComponent(item.title)}`};
    window.open(urls[item.platform], '_blank');
}
function keywordClick(box) {
    const index = box.selectedIndex;if(index == -1) return;
    currentKeyword = box.options[index].innerText.split(' ')[0];
    fetch(`/api/search_keyword/${currentKeyword}`).then(res=>res.json()).then(list=>renderGzList(list)).catch(err => {
        console.error('关键词搜索失败:', err);
        renderGzList([{"title":"搜索失败","platform":"本地","rank":0,"hot":""}]);
    });
}
</script>
</html>
'''

# ===================== 后端核心逻辑（爬虫+接口） =====================
# 全局数据存储
weibo_data = []
baidu_data = []
douyin_data = []
last_update = ""

# 新增：适配Vercel的请求配置（关闭SSL验证+超时缩短）
requests.packages.urllib3.disable_warnings()
REQUEST_CONFIG = {
    'timeout': 5,  # 缩短超时时间（原10秒→5秒）
    'verify': False,  # 关闭SSL验证（Vercel环境可能证书问题）
    'headers': {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive'
    }
}

# 爬虫函数（增加全量异常捕获）
def get_weibo_hot_search():
    try:
        resp = requests.get("https://s.weibo.com/top/summary", **REQUEST_CONFIG)
        if resp.status_code !=200: 
            raise Exception(f"微博请求失败，状态码：{resp.status_code}")
        soup = BeautifulSoup(resp.text, 'html.parser')
        tbody = soup.find('tbody')
        items = []
        if tbody:
            for row in tbody.find_all('tr')[1:51]:
                title_tag = row.find('a');hot_tag = row.find('span')
                if title_tag: items.append({'title':title_tag.text.strip(), 'hot':hot_tag.text.strip() if hot_tag else ''})
        return items[:50] if items else get_mock_data("weibo")
    except Exception as e:
        print(f"微博抓取失败: {e}")
        return get_mock_data("weibo")

def get_baidu_hot_search():
    try:
        resp = requests.get("https://top.baidu.com/board?tab=realtimehot", **REQUEST_CONFIG)  # 修正百度热搜地址
        if resp.status_code !=200: 
            raise Exception(f"百度请求失败，状态码：{resp.status_code}")
        soup = BeautifulSoup(resp.text, "html.parser")
        divs = soup.find_all("div", class_="c-single-text-ellipsis")
        return [{'title':div.get_text(strip=True), 'hot':''} for div in divs[1:51] if div.get_text(strip=True)] or get_mock_data("baidu")
    except Exception as e:
        print(f"百度抓取失败: {e}")
        return get_mock_data("baidu")

def get_douyin_hot_search():
    try:
        resp = requests.get("https://www.iesdouyin.com/web/api/v2/hotsearch/billboard/word/", **REQUEST_CONFIG)
        if resp.status_code!=200: 
            raise Exception(f"抖音请求失败，状态码：{resp.status_code}")
        return [{'title':item.get('word',''), 'hot':f"{item.get('hot_value',0)}"} for item in resp.json().get('word_list',[])[:50]] or get_mock_data("抖音")
    except Exception as e:
        print(f"抖音抓取失败: {e}")
        return get_mock_data("抖音")

def get_mock_data(platform):
    mock_titles = {
        "weibo": ["广州车展今日开幕", "春节档票房新高", "广州气温骤降", "科技新品发布", "广州地铁新线试运营"],
        "baidu": ["最新资讯速递", "广州十大必吃美食", "股市行情解读", "广州塔灯光秀时间", "教育新规落地"],
        "抖音": ["广州网红打卡地", "热门舞蹈挑战", "广州早茶探店", "萌宠日常", "广州夜景航拍"]
    }
    return [{'title':t, 'hot':f"{10000-i*500}"} for i,t in enumerate(mock_titles[platform])]

# 核心功能函数（增加异常捕获）
def refresh_all_data():
    global weibo_data, baidu_data, douyin_data, last_update
    try:
        weibo_data = get_weibo_hot_search()
        baidu_data = get_baidu_hot_search()
        douyin_data = get_douyin_hot_search()
        last_update = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    except Exception as e:
        print(f"刷新数据失败: {e}")
        # 全部使用mock数据兜底
        weibo_data = get_mock_data("weibo")
        baidu_data = get_mock_data("baidu")
        douyin_data = get_mock_data("抖音")
        last_update = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

def get_guangzhou_items():
    try:
        gz_items = []
        for i, item in enumerate(weibo_data):
            if "广州" in item.get("title", ""): gz_items.append({"title": item["title"], "platform": "微博", "rank": i+1, "hot": item.get("hot", "")})
        for i, item in enumerate(baidu_data):
            if "广州" in item.get("title", ""): gz_items.append({"title": item["title"], "platform": "百度", "rank": i+1, "hot": item.get("hot", "")})
        for i, item in enumerate(douyin_data):
            if "广州" in item.get("title", ""): gz_items.append({"title": item["title"], "platform": "抖音", "rank": i+1, "hot": item.get("hot", "")})
        return gz_items
    except Exception as e:
        print(f"筛选广州数据失败: {e}")
        return [{"title":"广州车展今日开幕","platform":"微博","rank":1,"hot":"99999"}]

def get_hot_keywords():
    try:
        all_titles = [item.get("title","") for item in weibo_data+baidu_data+douyin_data]
        stop_words = ["的","了","是","在","和","有","就","不","我","他","她","这","那","哪","什么","怎么","为什么","如何","一个","两个","几个","我们","你们","他们"]
        keyword_count = {}
        for title in all_titles:
            if not title: continue
            title_clean = re.sub(r'[^\u4e00-\u9fa5]', '', title)
            words = [title_clean[i:i+2] for i in range(len(title_clean)-1)] + [title_clean[i:i+3] for i in range(len(title_clean)-2)]
            for word in words:
                if len(word)>=2 and word not in stop_words and word.strip(): keyword_count[word] = keyword_count.get(word, 0) + 1
        hot_keywords = sorted(keyword_count.items(), key=lambda x:x[1], reverse=True)[:9]
        return hot_keywords[:3], hot_keywords[3:6], hot_keywords[6:9]
    except Exception as e:
        print(f"提取关键词失败: {e}")
        # 返回默认关键词
        return [["广州",3],["车展",2],["美食",1]], [["春节",2],["气温",1],["早茶",1]], [["票房",1],["打卡",1],["探店",1]]

# ===================== Flask路由（增加异常捕获） =====================
# 首页：返回内嵌的HTML
@app.route('/')
def index():
    try:
        refresh_all_data()
        return make_response(HTML_CONTENT)
    except Exception as e:
        print(f"首页加载失败: {e}")
        # 直接返回HTML（使用前端mock数据）
        return make_response(HTML_CONTENT)

# 所有数据接口（增加异常捕获+JSON兜底）
@app.route('/api/all_data')
def api_all_data():
    try:
        left_keys, mid_keys, right_keys = get_hot_keywords()
        return jsonify({
            "weibo_top": weibo_data[0]['title'] if weibo_data else "微博暂无数据",
            "baidu_top": baidu_data[0]['title'] if baidu_data else "百度暂无数据",
            "douyin_top": douyin_data[0]['title'] if douyin_data else "抖音暂无数据",
            "weibo_list": weibo_data, "baidu_list": baidu_data, "douyin_list": douyin_data,
            "guangzhou_list": get_guangzhou_items(),
            "left_keywords": left_keys, "mid_keywords": mid_keys, "right_keywords": right_keys,
            "last_update": last_update
        })
    except Exception as e:
        print(f"全量数据接口失败: {e}")
        # 返回mock JSON数据兜底
        return jsonify({
            "weibo_top": "广州车展今日开幕",
            "baidu_top": "广州十大必吃美食",
            "douyin_top": "广州网红打卡地",
            "weibo_list": [{"title":"广州车展今日开幕","hot":"99999"},{"title":"春节档票房新高","hot":"88888"},{"title":"广州气温骤降","hot":"77777"}],
            "baidu_list": [{"title":"最新资讯速递","hot":""},{"title":"广州十大必吃美食","hot":""},{"title":"股市行情解读","hot":""}],
            "douyin_list": [{"title":"广州网红打卡地","hot":"123456"},{"title":"热门舞蹈挑战","hot":"112233"},{"title":"广州早茶探店","hot":"101010"}],
            "guangzhou_list": [{"title":"广州车展今日开幕","platform":"微博","rank":1,"hot":"99999"}],
            "left_keywords": [["广州",3],["车展",2],["美食",1]],
            "mid_keywords": [["春节",2],["气温",1],["早茶",1]],
            "right_keywords": [["票房",1],["打卡",1],["探店",1]],
            "last_update": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })

# 单独刷新平台
@app.route('/api/refresh/<platform>')
def api_refresh_platform(platform):
    global weibo_data, baidu_data, douyin_data, last_update
    try:
        if platform == "weibo": weibo_data = get_weibo_hot_search()
        elif platform == "baidu": baidu_data = get_baidu_hot_search()
        elif platform == "douyin": douyin_data = get_douyin_hot_search()
        last_update = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        return jsonify({"code":200, "msg":"刷新成功", "last_update":last_update})
    except Exception as e:
        print(f"刷新{platform}失败: {e}")
        # 刷新失败返回mock数据
        if platform == "weibo": weibo_data = get_mock_data("weibo")
        elif platform == "baidu": baidu_data = get_mock_data("baidu")
        elif platform == "douyin": douyin_data = get_mock_data("抖音")
        last_update = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        return jsonify({"code":200, "msg":"刷新成功（使用示例数据）", "last_update":last_update})

# 关键词搜索
@app.route('/api/search_keyword/<keyword>')
def api_search_keyword(keyword):
    try:
        keyword_items = []
        for i, item in enumerate(weibo_data):
            if keyword in item["title"]: keyword_items.append({"title":item["title"],"platform":"微博","rank":i+1,"hot":item.get("hot","")})
        for i, item in enumerate(baidu_data):
            if keyword in item["title"]: keyword_items.append({"title":item["title"],"platform":"百度","rank":i+1,"hot":item.get("hot","")})
        for i, item in enumerate(douyin_data):
            if keyword in item["title"]: keyword_items.append({"title":item["title"],"platform":"抖音","rank":i+1,"hot":item.get("hot","")})
        return jsonify(keyword_items)
    except Exception as e:
        print(f"关键词搜索失败: {e}")
        # 搜索失败返回mock数据
        return jsonify([{"title":f"{keyword}相关内容","platform":"本地","rank":0,"hot":"示例数据"}])

# 新增：适配Vercel的端口环境变量
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)
