package com.hotsearch.widget.data

import java.util.regex.Pattern

object KeywordAnalyzer {

    private val STOP_WORDS = setOf(
        "的", "了", "是", "在", "和", "有", "就", "不", "我", "他", "她", "这", "那", "哪",
        "什么", "怎么", "为什么", "如何", "一个", "两个", "几个", "我们", "你们", "他们",
        "这个", "那个", "那些", "这些", "这样", "那样", "这么", "那么", "因为", "所以",
        "但是", "然而", "而且", "并且", "或者", "如果", "虽然", "尽管", "既然", "只有",
        "也", "还", "再", "又", "都", "全", "整", "最", "更", "很", "太", "真", "挺",
        "比较", "特别", "非常", "极其", "十分", "相当", "相对", "绝对", "完全", "彻底"
    )

    private val CHINESE_PATTERN = Pattern.compile("[\u4e00-\u9fa5]+")

    fun extractHotKeywords(allItems: List<HotSearchItem>, topN: Int = 9): List<KeywordCount> {
        val keywordCount = mutableMapOf<String, Int>()

        for (item in allItems) {
            val title = item.title
            if (title.isBlank()) continue

            // Extract Chinese characters only
            val matcher = CHINESE_PATTERN.matcher(title)
            val chineseOnly = StringBuilder()
            while (matcher.find()) {
                chineseOnly.append(matcher.group())
            }
            val cleanTitle = chineseOnly.toString()
            
            if (cleanTitle.length < 2) continue

            // Extract 2-grams and 3-grams
            for (len in 2..3) {
                for (i in 0..cleanTitle.length - len) {
                    val word = cleanTitle.substring(i, i + len)
                    if (word.length >= 2 && word !in STOP_WORDS && !word.all { it == word[0] }) {
                        keywordCount[word] = keywordCount.getOrDefault(word, 0) + 1
                    }
                }
            }
        }

        return keywordCount.entries
            .sortedByDescending { it.value }
            .take(topN)
            .map { KeywordCount(it.key, it.value) }
    }

    fun splitKeywordsForColumns(keywords: List<KeywordCount>): Triple<List<KeywordCount>, List<KeywordCount>, List<KeywordCount>> {
        val left = keywords.take(3)
        val mid = keywords.drop(3).take(3)
        val right = keywords.drop(6).take(3)
        return Triple(left, mid, right)
    }

    fun filterByKeyword(items: List<HotSearchItem>, keyword: String): List<HotSearchItem> {
        if (keyword.isBlank()) return items
        return items.filter { keyword in it.title }
    }
}