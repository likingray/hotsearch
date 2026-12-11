package com.hotsearch.widget.ui

import android.appwidget.AppWidgetManager
import android.content.Context
import android.content.Intent
import android.content.SharedPreferences
import android.os.Bundle
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.appcompat.widget.Toolbar
import androidx.preference.ListPreference
import androidx.preference.MultiSelectListPreference
import androidx.preference.Preference
import androidx.preference.PreferenceFragmentCompat
import androidx.preference.PreferenceManager
import com.hotsearch.widget.R
import com.hotsearch.widget.widget.HotSearchWidgetProvider

class SettingsActivity : AppCompatActivity() {

    private var appWidgetId = AppWidgetManager.INVALID_APPWIDGET_ID
    private var isWidgetConfigure = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_settings)

        val toolbar = findViewById<Toolbar>(R.id.toolbar)
        setSupportActionBar(toolbar)
        supportActionBar?.setDisplayHomeAsUpEnabled(true)
        supportActionBar?.setDisplayShowHomeEnabled(true)
        toolbar.setNavigationOnClickListener { finish() }

        // Check if launched for widget configuration
        val extras = intent.extras
        if (extras != null) {
            appWidgetId = extras.getInt(AppWidgetManager.EXTRA_APPWIDGET_ID, AppWidgetManager.INVALID_APPWIDGET_ID)
            isWidgetConfigure = appWidgetId != AppWidgetManager.INVALID_APPWIDGET_ID
        }

        if (savedInstanceState == null) {
            supportFragmentManager.beginTransaction()
                .replace(R.id.settings_container, SettingsFragment())
                .commit()
        }
    }

    override fun onBackPressed() {
        if (isWidgetConfigure && appWidgetId != AppWidgetManager.INVALID_APPWIDGET_ID) {
            // Return result for widget configuration
            val resultValue = Intent()
            resultValue.putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId)
            setResult(RESULT_OK, resultValue)
        }
        super.onBackPressed()
    }

    inner class SettingsFragment : PreferenceFragmentCompat(), SharedPreferences.OnSharedPreferenceChangeListener {

        override fun onCreatePreferences(savedInstanceState: Bundle?, rootKey: String?) {
            setPreferencesFromResource(R.xml.widget_preferences, rootKey)

            // Listen for preference changes
            preferenceManager.sharedPreferences.registerOnSharedPreferenceChangeListener(this)

            // Set up summaries
            updateSummaries()
        }

        override fun onDestroy() {
            super.onDestroy()
            preferenceManager.sharedPreferences.unregisterOnSharedPreferenceChangeListener(this)
        }

        override fun onSharedPreferenceChanged(sharedPreferences: SharedPreferences, key: String) {
            updateSummaries()
            
            // Apply changes immediately to widgets
            when (key) {
                "font_size", "update_interval", "enabled_sources" -> {
                    HotSearchWidgetProvider.forceUpdateAllWidgets(requireContext())
                    Toast.makeText(requireContext(), "设置已应用，Widget将在下次刷新时生效", Toast.LENGTH_SHORT).show()
                }
            }
        }

        private fun updateSummaries() {
            val prefs = preferenceManager.sharedPreferences
            
            // Font size summary
            val fontSizePref = findPreference<ListPreference>("font_size")
            fontSizePref?.summary = fontSizePref?.entry

            // Update interval summary
            val intervalPref = findPreference<ListPreference>("update_interval")
            intervalPref?.summary = intervalPref?.entry

            // Enabled sources summary
            val sourcesPref = findPreference<MultiSelectListPreference>("enabled_sources")
            val selectedSources = prefs.getStringSet("enabled_sources", setOf("weibo", "baidu", "douyin")) ?: emptySet()
            val entries = resources.getStringArray(R.array.source_entries)
            val values = resources.getStringArray(R.array.source_values)
            val selectedLabels = selectedSources.map { value ->
                values.indexOf(value).let { if (it >= 0) entries[it] else value }
            }.joinToString(", ")
            sourcesPref?.summary = if (selectedLabels.isNotEmpty()) selectedLabels else "无"
        }
    }

    companion object {
        fun createConfigureIntent(context: Context, appWidgetId: Int): Intent {
            return Intent(context, SettingsActivity::class.java).apply {
                putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId)
            }
        }
    }
}