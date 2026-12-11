package com.hotsearch.widget.widget

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.net.Uri

class WidgetClickReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        when (intent.action) {
            "com.hotsearch.widget.ITEM_CLICK" -> {
                val url = intent.getStringExtra("url") ?: intent.getBundleExtra("fillInIntent")?.getString("url") ?: ""
                if (url.isNotEmpty()) {
                    val browserIntent = Intent(Intent.ACTION_VIEW, Uri.parse(url))
                    browserIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    context.startActivity(browserIntent)
                }
            }
            "com.hotsearch.widget.KEYWORD_CLICK" -> {
                val keyword = intent.getStringExtra("keyword") ?: ""
                val appWidgetId = intent.getIntExtra("appWidgetId", -1)
                if (keyword.isNotEmpty() && appWidgetId != -1) {
                    // Forward to widget provider for handling
                    val forwardIntent = Intent(context, HotSearchWidgetProvider::class.java)
                    forwardIntent.action = "com.hotsearch.widget.KEYWORD_CLICK"
                    forwardIntent.putExtra("keyword", keyword)
                    forwardIntent.putExtra(android.appwidget.AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId)
                    context.sendBroadcast(forwardIntent)
                }
            }
        }
    }
}