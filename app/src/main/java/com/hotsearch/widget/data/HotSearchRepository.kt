package com.hotsearch.widget.data

import android.content.Context
import android.content.SharedPreferences
import androidx.lifecycle.LiveData
import androidx.lifecycle.MutableLiveData
import com.google.gson.Gson
import com.google.gson.reflect.TypeToken
import java.lang.reflect.Type
import java.util.concurrent.Executors

class HotSearchRepository(private val context: Context) {

    private val prefs: SharedPreferences = context.getSharedPreferences("hotsearch_data", Context.MODE_PRIVATE)
    private val gson = Gson()
    private val ioExecutor = Executors.newSingleThreadExecutor()

    private val _cachedData = MutableLiveData<HotSearchResponse>()
    val cachedData: LiveData<HotSearchResponse> = _cachedData

    private val _isLoading = MutableLiveData<Boolean>()
    val isLoading: LiveData<Boolean> = _isLoading

    private val _lastError = MutableLiveData<String?>()
    val lastError: LiveData<String?> = _lastError

    private var currentKeywordFilter = ""

    fun getCachedData(): HotSearchResponse? {
        val json = prefs.getString("cached_response", null)
        return if (json != null) {
            try {
                val type = object : TypeToken<HotSearchResponse>() {}.type
                gson.fromJson(json, type)
            } catch (e: Exception) {
                null
            }
        } else null
    }

    fun saveData(response: HotSearchResponse) {
        ioExecutor.execute {
            val json = gson.toJson(response)
            prefs.edit().putString("cached_response", json).apply()
            _cachedData.postValue(response)
        }
    }

    fun setKeywordFilter(keyword: String) {
        currentKeywordFilter = keyword
        val cached = getCachedData()
        if (cached != null) {
            val filtered = applyKeywordFilter(cached, keyword)
            _cachedData.postValue(filtered)
        }
    }

    fun clearKeywordFilter() {
        currentKeywordFilter = ""
        val cached = getCachedData()
        if (cached != null) {
            _cachedData.postValue(cached)
        }
    }

    private fun applyKeywordFilter(response: HotSearchResponse, keyword: String): HotSearchResponse {
        if (keyword.isBlank()) return response
        
        val filteredWeibo = response.weibo_list.filter { keyword in it.title }
        val filteredBaidu = response.baidu_list.filter { keyword in it.title }
        val filteredDouyin = response.douyin_list.filter { keyword in it.title }
        
        return response.copy(
            weibo_list = filteredWeibo,
            baidu_list = filteredBaidu,
            douyin_list = filteredDouyin,
            keyword_filter = keyword
        )
    }

    fun getCurrentKeywordFilter(): String = currentKeywordFilter

    fun getFontSize(): Int {
        return prefs.getInt("font_size", 12)
    }

    fun setFontSize(size: Int) {
        prefs.edit().putInt("font_size", size).apply()
    }

    fun getUpdateInterval(): Long {
        return prefs.getLong("update_interval", 1800000L)
    }

    fun setUpdateInterval(interval: Long) {
        prefs.edit().putLong("update_interval", interval).apply()
    }

    fun getEnabledSources(): Set<String> {
        return prefs.getStringSet("enabled_sources", setOf("weibo", "baidu", "douyin")) ?: setOf("weibo", "baidu", "douyin")
    }

    fun setEnabledSources(sources: Set<String>) {
        prefs.edit().putStringSet("enabled_sources", sources).apply()
    }

    fun shutdown() {
        ioExecutor.shutdown()
    }
}