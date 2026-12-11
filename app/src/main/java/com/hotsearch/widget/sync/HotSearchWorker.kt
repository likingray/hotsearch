package com.hotsearch.widget.sync

import android.appwidget.AppWidgetManager
import android.content.Context
import android.content.Intent
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import com.hotsearch.widget.data.HotSearchCrawler
import com.hotsearch.widget.data.HotSearchItem
import com.hotsearch.widget.data.HotSearchRepository
import com.hotsearch.widget.data.HotSearchResponse
import com.hotsearch.widget.data.KeywordAnalyzer
import com.hotsearch.widget.widget.HotSearchWidgetProvider
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import okhttp3.OkHttpClient
import java.util.concurrent.TimeUnit

class HotSearchWorker(
    context: Context,
    params: WorkerParameters
) : CoroutineWorker(context, params) {

    private val client = OkHttpClient.Builder()
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(10, TimeUnit.SECONDS)
        .writeTimeout(10, TimeUnit.SECONDS)
        .followRedirects(true)
        .followSslRedirects(true)
        .build()

    private val weiboCrawler = com.hotsearch.widget.data.WeiboCrawler(client)
    private val baiduCrawler = com.hotsearch.widget.data.BaiduCrawler(client)
    private val douyinCrawler = com.hotsearch.widget.data.DouyinCrawler(client)

    private val repository = HotSearchRepository(applicationContext)

    override suspend fun doWork(): Result {
        _isLoading.postValue(true)
        
        val enabledSources = repository.getEnabledSources()
        val tasks = mutableListOf<kotlinx.coroutines.Deferred<Result<List<HotSearchItem>>>>()

        if ("weibo" in enabledSources) {
            tasks.add(CoroutineScope(Dispatchers.IO).async { weiboCrawler.fetchHotSearch() })
        }
        if ("baidu" in enabledSources) {
            tasks.add(CoroutineScope(Dispatchers.IO).async { baiduCrawler.fetchHotSearch() })
        }
        if ("douyin" in enabledSources) {
            tasks.add(CoroutineScope(Dispatchers.IO).async { douyinCrawler.fetchHotSearch() })
        }

        val results = tasks.awaitAll()
        
        val weiboList = if ("weibo" in enabledSources) results[0].getOrElse { emptyList() } else emptyList()
        val baiduList = if ("baidu" in enabledSources && "weibo" in enabledSources) results[1].getOrElse { emptyList() } 
                        else if ("baidu" in enabledSources) results[0].getOrElse { emptyList() } 
                        else emptyList()
        val douyinList = when {
            "douyin" in enabledSources && "weibo" in enabledSources && "baidu" in enabledSources -> results[2].getOrElse { emptyList() }
            "douyin" in enabledSources && ("weibo" in enabledSources || "baidu" in enabledSources) -> results[1].getOrElse { emptyList() }
            "douyin" in enabledSources -> results[0].getOrElse { emptyList() }
            else -> emptyList()
        }

        val allItems = weiboList + baiduList + douyinList
        val hotKeywords = KeywordAnalyzer.extractHotKeywords(allItems)
        val (leftKeywords, midKeywords, rightKeywords) = KeywordAnalyzer.splitKeywordsForColumns(hotKeywords)

        val guangzhouItems = allItems.filter { "广州" in it.title }

        val response = HotSearchResponse(
            weibo_list = weiboList,
            baidu_list = baiduList,
            douyin_list = douyinList,
            weibo_top = weiboList.firstOrNull()?.title ?: "微博暂无数据",
            baidu_top = baiduList.firstOrNull()?.title ?: "百度暂无数据",
            douyin_top = douyinList.firstOrNull()?.title ?: "抖音暂无数据",
            guangzhou_list = guangzhouItems,
            left_keywords = leftKeywords.map { listOf(it.keyword, it.count.toString()) },
            mid_keywords = midKeywords.map { listOf(it.keyword, it.count.toString()) },
            right_keywords = rightKeywords.map { listOf(it.keyword, it.count.toString()) },
            last_update = java.text.SimpleDateFormat("yyyy-MM-dd HH:mm:ss", java.util.Locale.getDefault()).format(java.util.Date()),
            keyword_filter = repository.getCurrentKeywordFilter()
        )

        repository.saveData(response)

        // Update all widget instances
        val appWidgetManager = AppWidgetManager.getInstance(applicationContext)
        val componentName = android.content.ComponentName(applicationContext, HotSearchWidgetProvider::class.java)
        val appWidgetIds = appWidgetManager.getAppWidgetIds(componentName)
        if (appWidgetIds.isNotEmpty()) {
            val intent = Intent(applicationContext, HotSearchWidgetProvider::class.java)
            intent.action = AppWidgetManager.ACTION_APPWIDGET_UPDATE
            intent.putExtra(AppWidgetManager.EXTRA_APPWIDGET_IDS, appWidgetIds)
            applicationContext.sendBroadcast(intent)
        }

        _isLoading.postValue(false)
        return Result.success()
    }

    companion object {
        const val WORK_NAME = "HotSearchSyncWork"
        const val TAG = "HotSearchWorker"
    }
}