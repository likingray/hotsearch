package com.hotsearch.widget.widget

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.SharedPreferences
import android.net.Uri
import android.widget.RemoteViews
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.PeriodicWorkRequest
import androidx.work.WorkManager
import com.hotsearch.widget.R
import com.hotsearch.widget.data.HotSearchRepository
import com.hotsearch.widget.sync.HotSearchWorker
import java.util.concurrent.TimeUnit

class HotSearchWidgetProvider : AppWidgetProvider() {

    override fun onUpdate(context: Context, appWidgetManager: AppWidgetManager, appWidgetIds: IntArray) {
        for (appWidgetId in appWidgetIds) {
            updateWidget(context, appWidgetManager, appWidgetId)
        }
        schedulePeriodicUpdate(context)
    }

    override fun onEnabled(context: Context) {
        super.onEnabled(context)
        schedulePeriodicUpdate(context)
        // Trigger initial sync
        triggerSync(context)
    }

    override fun onDisabled(context: Context) {
        super.onDisabled(context)
        cancelPeriodicWork(context)
    }

    override fun onAppWidgetOptionsChanged(context: Context, appWidgetManager: AppWidgetManager, appWidgetId: Int, newOptions: android.os.Bundle) {
        super.onAppWidgetOptionsChanged(context, appWidgetManager, appWidgetId, newOptions)
        updateWidget(context, appWidgetManager, appWidgetId)
    }

    override fun onReceive(context: Context, intent: Intent) {
        super.onReceive(context, intent)
        if (intent.action == "com.hotsearch.widget.REFRESH_WIDGET") {
            triggerSync(context)
        } else if (intent.action == "com.hotsearch.widget.KEYWORD_CLICK") {
            val keyword = intent.getStringExtra("keyword") ?: ""
            val appWidgetId = intent.getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, AppWidgetManager.INVALID_APPWIDGET_ID)
            if (appWidgetId != AppWidgetManager.INVALID_APPWIDGET_ID) {
                handleKeywordClick(context, appWidgetId, keyword)
            }
        } else if (intent.action == "com.hotsearch.widget.ITEM_CLICK") {
            val url = intent.getStringExtra("url") ?: ""
            if (url.isNotEmpty()) {
                val browserIntent = Intent(Intent.ACTION_VIEW, Uri.parse(url))
                browserIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                context.startActivity(browserIntent)
            }
        }
    }

    private fun updateWidget(context: Context, appWidgetManager: AppWidgetManager, appWidgetId: Int) {
        val repository = HotSearchRepository(context)
        val cachedData = repository.getCachedData()
        val fontSize = repository.getFontSize()

        val views = RemoteViews(context.packageName, R.layout.widget_hotsearch_main)
        
        // Set font size for all text views
        setFontSize(views, fontSize)

        if (cachedData != null) {
            populateWidgetViews(context, views, cachedData, appWidgetId)
        } else {
            // Show loading state
            views.setTextViewText(R.id.title_weibo, "微博热搜")
            views.setTextViewText(R.id.title_baidu, "百度热搜")
            views.setTextViewText(R.id.title_douyin, "抖音热榜")
            views.setTextViewText(R.id.footer_update, "最后更新: --")
            views.setViewVisibility(R.id.keyword_container, android.view.View.GONE)
        }

        // Set up list adapters for each column
        setupListAdapter(context, views, R.id.list_weibo, "weibo", appWidgetId)
        setupListAdapter(context, views, R.id.list_baidu, "baidu", appWidgetId)
        setupListAdapter(context, views, R.id.list_douyin, "douyin", appWidgetId)

        // Set up keyword click handlers
        setupKeywordClicks(context, views, appWidgetId)

        appWidgetManager.updateAppWidget(appWidgetId, views)
    }

    private fun populateWidgetViews(context: Context, views: RemoteViews, data: com.hotsearch.widget.data.HotSearchResponse, appWidgetId: Int) {
        // Update column titles with top items
        views.setTextViewText(R.id.title_weibo, "微博热搜: ${data.weibo_top}")
        views.setTextViewText(R.id.title_baidu, "百度热搜: ${data.baidu_top}")
        views.setTextViewText(R.id.title_douyin, "抖音热榜: ${data.douyin_top}")
        
        // Update footer
        views.setTextViewText(R.id.footer_update, "最后更新: ${data.last_update}")

        // Populate keywords
        populateKeywords(context, views, data, appWidgetId)
    }

    private fun populateKeywords(context: Context, views: RemoteViews, data: com.hotsearch.widget.data.HotSearchResponse, appWidgetId: Int) {
        val allKeywords = mutableListOf<String>()
        
        // Combine keywords from all three columns
        for (pair in data.left_keywords) {
            if (pair.size >= 2) allKeywords.add("${pair[0]} (${pair[1]})")
        }
        for (pair in data.mid_keywords) {
            if (pair.size >= 2) allKeywords.add("${pair[0]} (${pair[1]})")
        }
        for (pair in data.right_keywords) {
            if (pair.size >= 2) allKeywords.add("${pair[0]} (${pair[1]})")
        }

        if (allKeywords.isNotEmpty()) {
            views.setViewVisibility(R.id.keyword_container, android.view.View.VISIBLE)
            
            // We need to use a RemoteViewsFactory for keywords too, but for simplicity
            // we'll add them as individual clickable TextViews via a template approach
            // Actually, we'll use the RemoteViewsService for keywords as well
            val keywordIntent = Intent(context, HotSearchWidgetService::class.java)
            keywordIntent.putExtra("type", "keywords")
            keywordIntent.putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId)
            val keywordData = com.google.gson.Gson().toJson(allKeywords)
            keywordIntent.putExtra("keywords_json", keywordData)
            views.setRemoteAdapter(R.id.keyword_container, keywordIntent)
        } else {
            views.setViewVisibility(R.id.keyword_container, android.view.View.GONE)
        }
    }

    private fun setupListAdapter(context: Context, views: RemoteViews, listViewId: Int, sourceType: String, appWidgetId: Int) {
        val intent = Intent(context, HotSearchWidgetService::class.java)
        intent.putExtra("type", sourceType)
        intent.putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId)
        views.setRemoteAdapter(listViewId, intent)
        
        // Set empty view
        views.setEmptyView(listViewId, android.R.id.empty)
        
        // Set item click handler
        val clickIntent = Intent(context, WidgetClickReceiver::class.java)
        clickIntent.action = "com.hotsearch.widget.ITEM_CLICK"
        clickIntent.putExtra("source_type", sourceType)
        val pendingIntent = PendingIntent.getBroadcast(
            context, 
            appWidgetId * 10 + listViewId, 
            clickIntent, 
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        )
        views.setPendingIntentTemplate(listViewId, pendingIntent)
    }

    private fun setupKeywordClicks(context: Context, views: RemoteViews, appWidgetId: Int) {
        // Keywords are handled via RemoteViewsService with their own click templates
    }

    private fun handleKeywordClick(context: Context, appWidgetId: Int, keyword: String) {
        val repository = HotSearchRepository(context)
        repository.setKeywordFilter(keyword)
        
        // Update widget to show filtered results
        val appWidgetManager = AppWidgetManager.getInstance(context)
        val componentName = ComponentName(context, HotSearchWidgetProvider::class.java)
        val ids = appWidgetManager.getAppWidgetIds(componentName)
        for (id in ids) {
            updateWidget(context, appWidgetManager, id)
        }
    }

    private fun setFontSize(views: RemoteViews, fontSize: Int) {
        val textSize = "${fontSize}sp"
        val textViewIds = intArrayOf(
            R.id.keyword_title,
            R.id.title_weibo,
            R.id.title_baidu,
            R.id.title_douyin,
            R.id.footer_update
        )
        
        // Note: RemoteViews doesn't support setTextSize directly
        // Font size will be applied in the RemoteViewsFactory for list items
    }

    private fun schedulePeriodicUpdate(context: Context) {
        val repository = HotSearchRepository(context)
        val intervalMillis = repository.getUpdateInterval()
        val intervalMinutes = maxOf(15, intervalMillis / (60 * 1000))

        val workRequest = PeriodicWorkRequest.Builder(HotSearchWorker::class.java, intervalMinutes, TimeUnit.MINUTES)
            .setInitialDelay(1, TimeUnit.MINUTES)
            .addTag(HotSearchWorker.WORK_NAME)
            .build()

        WorkManager.getInstance(context).enqueueUniquePeriodicWork(
            HotSearchWorker.WORK_NAME,
            ExistingPeriodicWorkPolicy.KEEP,
            workRequest
        )
    }

    private fun cancelPeriodicWork(context: Context) {
        WorkManager.getInstance(context).cancelUniqueWork(HotSearchWorker.WORK_NAME)
    }

    private fun triggerSync(context: Context) {
        val workRequest = androidx.work.OneTimeWorkRequest.Builder(HotSearchWorker::class.java)
            .addTag("HotSearchManualSync")
            .build()
        WorkManager.getInstance(context).enqueue(workRequest)
    }

    companion object {
        fun forceUpdateAllWidgets(context: Context) {
            val appWidgetManager = AppWidgetManager.getInstance(context)
            val componentName = ComponentName(context, HotSearchWidgetProvider::class.java)
            val appWidgetIds = appWidgetManager.getAppWidgetIds(componentName)
            for (appWidgetId in appWidgetIds) {
                val intent = Intent(context, HotSearchWidgetProvider::class.java)
                intent.action = AppWidgetManager.ACTION_APPWIDGET_UPDATE
                intent.putExtra(AppWidgetManager.EXTRA_APPWIDGET_IDS, intArrayOf(appWidgetId))
                context.sendBroadcast(intent)
            }
        }
    }
}