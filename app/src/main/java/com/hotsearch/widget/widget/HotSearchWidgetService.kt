package com.hotsearch.widget.widget

import android.appwidget.AppWidgetManager
import android.content.Context
import android.content.Intent
import android.widget.RemoteViews
import android.widget.RemoteViewsService
import com.hotsearch.widget.R
import com.hotsearch.widget.data.HotSearchRepository
import com.google.gson.Gson

class HotSearchWidgetService : RemoteViewsService() {
    override fun onGetViewFactory(intent: Intent): RemoteViewsFactory {
        return HotSearchRemoteViewsFactory(this.applicationContext, intent)
    }
}

class HotSearchRemoteViewsFactory(
    private val context: Context,
    private val intent: Intent
) : RemoteViewsService.RemoteViewsFactory {

    private val repository = HotSearchRepository(context)
    private var data: com.hotsearch.widget.data.HotSearchResponse? = null
    private var items: List<com.hotsearch.widget.data.HotSearchItem> = emptyList()
    private var keywords: List<String> = emptyList()
    private var type: String = ""
    private var appWidgetId: Int = AppWidgetManager.INVALID_APPWIDGET_ID
    private var fontSize: Int = 12

    override fun onCreate() {
        type = intent.getStringExtra("type") ?: "weibo"
        appWidgetId = intent.getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, AppWidgetManager.INVALID_APPWIDGET_ID)
        fontSize = repository.getFontSize()
        loadData()
    }

    override fun onDataSetChanged() {
        loadData()
    }

    override fun onDestroy() {
        items = emptyList()
        keywords = emptyList()
    }

    override fun getCount(): Int {
        return when (type) {
            "keywords" -> keywords.size
            else -> items.size
        }
    }

    override fun getViewAt(position: Int): RemoteViews {
        return when (type) {
            "keywords" -> createKeywordView(position)
            "weibo" -> createItemView(position, 0xFFE74C3C)
            "baidu" -> createItemView(position, 0xFF2529D8)
            "douyin" -> createItemView(position, 0xFF9B59B6)
            else -> createItemView(position, 0xFF666666)
        }
    }

    private fun createKeywordView(position: Int): RemoteViews {
        val views = RemoteViews(context.packageName, R.layout.widget_keyword_item)
        val keyword = keywords[position]
        views.setTextViewText(R.id.keyword_text, keyword)
        views.setTextViewTextSize(R.id.keyword_text, android.util.TypedValue.COMPLEX_UNIT_SP, fontSize.toFloat() - 2)

        // Set click intent for keyword
        val clickIntent = Intent("com.hotsearch.widget.KEYWORD_CLICK")
        clickIntent.putExtra("keyword", keyword.split(" ")[0]) // Extract keyword without count
        clickIntent.putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId)
        val pendingIntent = android.app.PendingIntent.getBroadcast(
            context,
            appWidgetId * 100 + position,
            clickIntent,
            android.app.PendingIntent.FLAG_IMMUTABLE or android.app.PendingIntent.FLAG_UPDATE_CURRENT
        )
        views.setOnClickFillInIntent(R.id.keyword_text, android.os.Bundle().apply { putParcelable("pendingIntent", pendingIntent) })
        
        return views
    }

    private fun createItemView(position: Int, sourceColor: Int): RemoteViews {
        val views = RemoteViews(context.packageName, R.layout.widget_list_item)
        if (position < items.size) {
            val item = items[position]
            views.setTextViewText(R.id.item_rank, "${position + 1}.")
            views.setTextViewText(R.id.item_title, item.title)
            views.setTextViewText(R.id.item_hot, item.hot)
            
            // Set rank color
            val rankColor = when (position) {
                0, 1, 2 -> 0xFFE74C3C
                else -> 0xFF6A0DAD
            }
            views.setTextColor(R.id.item_rank, rankColor)
            
            // Set font size
            views.setTextViewTextSize(R.id.item_rank, android.util.TypedValue.COMPLEX_UNIT_SP, fontSize.toFloat())
            views.setTextViewTextSize(R.id.item_title, android.util.TypedValue.COMPLEX_UNIT_SP, fontSize.toFloat())
            views.setTextViewTextSize(R.id.item_hot, android.util.TypedValue.COMPLEX_UNIT_SP, (fontSize - 2).toFloat())

            // Set click intent for item
            val clickIntent = Intent("com.hotsearch.widget.ITEM_CLICK")
            clickIntent.putExtra("url", item.url)
            val fillInIntent = android.os.Bundle()
            fillInIntent.putString("url", item.url)
            views.setOnClickFillInIntent(R.id.item_title, fillInIntent)
        }
        return views
    }

    override fun getLoadingView(): RemoteViews? = null

    override fun getViewTypeCount(): Int = 2

    override fun getItemId(position: Int): Long = position.toLong()

    override fun hasStableIds(): Boolean = true

    private fun loadData() {
        val cached = repository.getCachedData()
        data = cached
        
        when (type) {
            "weibo" -> items = cached?.weibo_list ?: emptyList()
            "baidu" -> items = cached?.baidu_list ?: emptyList()
            "douyin" -> items = cached?.douyin_list ?: emptyList()
            "keywords" -> {
                val json = intent.getStringExtra("keywords_json") ?: "[]"
                keywords = try {
                    Gson().fromJson(json, object : com.google.gson.reflect.TypeToken<List<String>>() {}.type)
                } catch (e: Exception) {
                    emptyList()
                }
            }
        }
    }
}