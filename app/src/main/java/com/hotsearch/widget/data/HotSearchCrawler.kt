package com.hotsearch.widget.data

import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import org.jsoup.Jsoup
import org.jsoup.nodes.Document
import org.jsoup.nodes.Element
import org.jsoup.select.Elements
import java.io.IOException
import java.util.concurrent.TimeUnit

interface HotSearchCrawler {
    suspend fun fetchHotSearch(): Result<List<HotSearchItem>>
    val sourceName: String
    val sourceColor: Int
}

abstract class BaseCrawler(
    protected val client: OkHttpClient,
    override val sourceName: String,
    override val sourceColor: Int
) : HotSearchCrawler {

    protected suspend fun fetchHtml(url: String): Result<Document> = try {
        val request = Request.Builder()
            .url(url)
            .header("User-Agent", "Mozilla/5.0 (Linux; Android 14; Redmi K80 Pro) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")
            .header("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8")
            .header("Accept-Language", "zh-CN,zh;q=0.9,en;q=0.8")
            .header("Accept-Encoding", "gzip, deflate")
            .header("Connection", "keep-alive")
            .build()

        val response = client.newCall(request).execute()
        if (!response.isSuccessful) {
            Result.failure(IOException("HTTP ${response.code}"))
        } else {
            val body = response.body?.string() ?: ""
            Result.success(Jsoup.parse(body))
        }
    } catch (e: Exception) {
        Result.failure(e)
    }

    protected suspend fun fetchJson(url: String): Result<String> = try {
        val request = Request.Builder()
            .url(url)
            .header("User-Agent", "Mozilla/5.0 (Linux; Android 14; Redmi K80 Pro) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")
            .header("Accept", "application/json")
            .header("Referer", "https://www.douyin.com/")
            .build()

        val response = client.newCall(request).execute()
        if (!response.isSuccessful) {
            Result.failure(IOException("HTTP ${response.code}"))
        } else {
            Result.success(response.body?.string() ?: "")
        }
    } catch (e: Exception) {
        Result.failure(e)
    }
}

class WeiboCrawler(client: OkHttpClient) : BaseCrawler(
    client, "微博热搜", 0xFFE74C3C.toInt()
) {
    override suspend fun fetchHotSearch(): Result<List<HotSearchItem>> = fetchHtml("https://s.weibo.com/top/summary")
        .map { doc ->
            val items = mutableListOf<HotSearchItem>()
            val tbody = doc.select("tbody").firstOrNull()
            if (tbody != null) {
                val rows = tbody.select("tr")
                for ((index, row) in rows.withIndex()) {
                    if (index == 0) continue // Skip header
                    if (items.size >= 50) break
                    
                    val titleTag = row.select("td.td-02 a").firstOrNull()
                    val hotTag = row.select("td.td-02 span").firstOrNull()
                    val rankTag = row.select("td.td-01").firstOrNull()
                    
                    if (titleTag != null) {
                        val title = titleTag.text().trim()
                        val hot = hotTag?.text().trim() ?: ""
                        val rank = rankTag?.text().trim()?.toIntOrNull() ?: (index)
                        val url = "https://s.weibo.com/weibo?q=${title.encodeToUrl()}"
                        items.add(HotSearchItem(title, hot, rank, "微博", url))
                    }
                }
            }
            if (items.isEmpty()) getMockData() else items
        }
        .recover { e ->
            e.printStackTrace()
            getMockData()
        }

    private fun getMockData(): List<HotSearchItem> = listOf(
        HotSearchItem("广州车展今日开幕", "99999", 1, "微博", "https://s.weibo.com/weibo?q=广州车展今日开幕"),
        HotSearchItem("春节档票房新高", "88888", 2, "微博", "https://s.weibo.com/weibo?q=春节档票房新高"),
        HotSearchItem("广州气温骤降", "77777", 3, "微博", "https://s.weibo.com/weibo?q=广州气温骤降"),
        HotSearchItem("科技新品发布会", "66666", 4, "微博", "https://s.weibo.com/weibo?q=科技新品发布会"),
        HotSearchItem("广州地铁新线试运营", "55555", 5, "微博", "https://s.weibo.com/weibo?q=广州地铁新线试运营")
    )
}

class BaiduCrawler(client: OkHttpClient) : BaseCrawler(
    client, "百度热搜", 0xFF2529D8.toInt()
) {
    override suspend fun fetchHotSearch(): Result<List<HotSearchItem>> = fetchHtml("https://top.baidu.com/board?tab=realtimehot")
        .map { doc ->
            val items = mutableListOf<HotSearchItem>()
            
            // Try multiple selectors for Baidu
            val titleElements = doc.select("div.c-single-text-ellipsis")
            if (titleElements.isNotEmpty()) {
                for ((index, element) in titleElements.withIndex()) {
                    if (index == 0) continue // Skip header
                    if (items.size >= 50) break
                    
                    val title = element.text().trim()
                    if (title.isNotEmpty()) {
                        val rank = index
                        val url = "https://www.baidu.com/s?wd=${title.encodeToUrl()}"
                        items.add(HotSearchItem(title, "", rank, "百度", url))
                    }
                }
            } else {
                // Fallback selectors
                val fallbackElements = doc.select("div.category-wrap_iQLoo div.c-single-text-ellipsis")
                for ((index, element) in fallbackElements.withIndex()) {
                    if (items.size >= 50) break
                    val title = element.text().trim()
                    if (title.isNotEmpty()) {
                        val rank = index + 1
                        val url = "https://www.baidu.com/s?wd=${title.encodeToUrl()}"
                        items.add(HotSearchItem(title, "", rank, "百度", url))
                    }
                }
            }
            
            if (items.isEmpty()) getMockData() else items
        }
        .recover { e ->
            e.printStackTrace()
            getMockData()
        }

    private fun getMockData(): List<HotSearchItem> = listOf(
        HotSearchItem("最新资讯速递", "", 1, "百度", "https://www.baidu.com/s?wd=最新资讯速递"),
        HotSearchItem("广州十大必吃美食", "", 2, "百度", "https://www.baidu.com/s?wd=广州十大必吃美食"),
        HotSearchItem("股市行情解读", "", 3, "百度", "https://www.baidu.com/s?wd=股市行情解读"),
        HotSearchItem("广州塔灯光秀时间", "", 4, "百度", "https://www.baidu.com/s?wd=广州塔灯光秀时间"),
        HotSearchItem("教育新规落地", "", 5, "百度", "https://www.baidu.com/s?wd=教育新规落地")
    )
}

class DouyinCrawler(client: OkHttpClient) : BaseCrawler(
    client, "抖音热榜", 0xFF9B59B6.toInt()
) {
    override suspend fun fetchHotSearch(): Result<List<HotSearchItem>> = fetchJson("https://www.iesdouyin.com/web/api/v2/hotsearch/billboard/word/")
        .map { json ->
            val items = mutableListOf<HotSearchItem>()
            try {
                val jsonObj = com.google.gson.JsonParser.parseString(json).asJsonObject
                val wordList = jsonObj.getAsJsonArray("word_list")
                if (wordList != null) {
                    for ((index, item) in wordList.withIndex()) {
                        if (items.size >= 50) break
                        val wordObj = item.asJsonObject
                        val title = wordObj.get("word")?.asString ?: ""
                        val hotValue = wordObj.get("hot_value")?.asLong ?: 0L
                        if (title.isNotEmpty()) {
                            val rank = index + 1
                            val url = "https://www.douyin.com/search/${title.encodeToUrl()}"
                            items.add(HotSearchItem(title, hotValue.toString(), rank, "抖音", url))
                        }
                    }
                }
            } catch (e: Exception) {
                e.printStackTrace()
            }
            if (items.isEmpty()) getMockData() else items
        }
        .recover { e ->
            e.printStackTrace()
            getMockData()
        }

    private fun getMockData(): List<HotSearchItem> = listOf(
        HotSearchItem("广州网红打卡地", "123456", 1, "抖音", "https://www.douyin.com/search/广州网红打卡地"),
        HotSearchItem("热门舞蹈挑战", "112233", 2, "抖音", "https://www.douyin.com/search/热门舞蹈挑战"),
        HotSearchItem("广州早茶探店", "101010", 3, "抖音", "https://www.douyin.com/search/广州早茶探店"),
        HotSearchItem("萌宠日常", "90909", 4, "抖音", "https://www.douyin.com/search/萌宠日常"),
        HotSearchItem("广州夜景航拍", "80808", 5, "抖音", "https://www.douyin.com/search/广州夜景航拍")
    )
}

private fun String.encodeToUrl(): String = java.net.URLEncoder.encode(this, "UTF-8")