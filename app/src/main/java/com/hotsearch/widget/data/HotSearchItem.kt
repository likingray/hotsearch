package com.hotsearch.widget.data

import android.os.Parcel
import android.os.Parcelable
import com.google.gson.annotations.SerializedName

data class HotSearchItem(
    @SerializedName("title") val title: String,
    @SerializedName("hot") val hot: String = "",
    @SerializedName("rank") val rank: Int = 0,
    @SerializedName("platform") val platform: String = "",
    @SerializedName("url") val url: String = ""
) : Parcelable {

    constructor(parcel: Parcel) : this(
        title = parcel.readString() ?: "",
        hot = parcel.readString() ?: "",
        rank = parcel.readInt(),
        platform = parcel.readString() ?: "",
        url = parcel.readString() ?: ""
    )

    override fun writeToParcel(parcel: Parcel, flags: Int) {
        parcel.writeString(title)
        parcel.writeString(hot)
        parcel.writeInt(rank)
        parcel.writeString(platform)
        parcel.writeString(url)
    }

    override fun describeContents(): Int = 0

    companion object CREATOR : Parcelable.Creator<HotSearchItem> {
        override fun createFromParcel(parcel: Parcel): HotSearchItem = HotSearchItem(parcel)
        override fun newArray(size: Int): Array<HotSearchItem?> = arrayOfNulls(size)
    }
}

data class HotSearchResponse(
    val weibo_list: List<HotSearchItem> = emptyList(),
    val baidu_list: List<HotSearchItem> = emptyList(),
    val douyin_list: List<HotSearchItem> = emptyList(),
    val weibo_top: String = "",
    val baidu_top: String = "",
    val douyin_top: String = "",
    val guangzhou_list: List<HotSearchItem> = emptyList(),
    val left_keywords: List<List<String>> = emptyList(),
    val mid_keywords: List<List<String>> = emptyList(),
    val right_keywords: List<List<String>> = emptyList(),
    val last_update: String = "",
    val keyword_filter: String = ""
)

data class KeywordCount(val keyword: String, val count: Int)