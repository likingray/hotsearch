# 热搜聚合Widget - Android 桌面小部件

## 项目概述
这是一个Android桌面Widget应用，可显示微博热搜、百度热搜、抖音热榜的聚合数据。支持5x4网格布局，三列并排显示，顶部有高频词版块，点击高频词可筛选对应词条，点击词条可跳转浏览器查看详情。

## 功能特性
- ✅ 爬取微博热搜 (https://s.weibo.com/top/summary)
- ✅ 爬取百度热搜 (https://top.baidu.com/board)
- ✅ 爬取抖音热榜 (https://www.douyin.com/hot)
- ✅ 5x4 Widget布局，三列并排 (微博/百度/抖音)
- ✅ 顶部高频词版块，点击筛选对应词条
- ✅ 字体大小设置 (小/中/大)
- ✅ 自动刷新间隔设置 (15分钟/30分钟/1小时/2小时)
- ✅ 数据源启用/禁用设置
- ✅ 点击词条跳转浏览器访问
- ✅ 后台WorkManager定时同步
- ✅ 本地缓存数据，离线可用

## 项目结构
```
HotSearchWidget/
├── app/
│   ├── src/main/
│   │   ├── java/com/hotsearch/widget/
│   │   │   ├── data/           # 数据模型和爬虫
│   │   │   │   ├── HotSearchItem.kt
│   │   │   │   ├── HotSearchCrawler.kt
│   │   │   │   ├── KeywordAnalyzer.kt
│   │   │   │   └── HotSearchRepository.kt
│   │   │   ├── sync/           # 后台同步
│   │   │   │   └── HotSearchWorker.kt
│   │   │   ├── widget/         # Widget实现
│   │   │   │   ├── HotSearchWidgetProvider.kt
│   │   │   │   ├── HotSearchWidgetService.kt
│   │   │   │   └── WidgetClickReceiver.kt
│   │   │   ├── ui/             # 设置界面
│   │   │   │   └── SettingsActivity.kt
│   │   │   └── HotSearchApplication.kt
│   │   ├── res/
│   │   │   ├── layout/         # Widget布局
│   │   │   ├── xml/            # Widget配置和偏好设置
│   │   │   ├── values/         # 字符串、颜色、数组
│   │   │   ├── drawable/       # 图标和形状
│   │   │   └── mipmap-*        # 启动图标
│   │   └── AndroidManifest.xml
│   ├── build.gradle.kts
│   └── proguard-rules.pro
├── build.gradle.kts
├── settings.gradle.kts
├── gradle.properties
└── gradle/wrapper/
```

## 本地构建步骤

### 前置要求
- Android Studio (推荐) 或 Android SDK Command Line Tools
- JDK 17 或 21
- Android SDK (API 34)

### 方法一：使用 Android Studio (推荐)
1. 打开 Android Studio
2. 选择 "Open an Existing Project"
3. 选择本项目根目录
4. 等待 Gradle 同步完成
5. 点击 Build -> Build Bundle(s) / APK(s) -> Build APK(s)
6. 生成的 APK 在 `app/build/outputs/apk/debug/app-debug.apk`

### 方法二：使用命令行
```bash
# 确保已配置 ANDROID_HOME 环境变量
export ANDROID_HOME=/path/to/android/sdk
export PATH=$PATH:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools

# 进入项目目录
cd HotSearchWidget

# 使 gradlew 可执行
chmod +x gradlew

# 构建 Debug APK
./gradlew assembleDebug

# 或构建 Release APK (需要配置签名)
./gradlew assembleRelease
```

### 方法三：使用 Android SDK 命令行工具 (无需 Gradle)
如果网络环境不允许下载 Gradle 依赖，可以使用 Android SDK 的 aapt2, d8, zipalign, apksigner 直接构建：

```bash
# 编译资源
aapt2 compile --dir app/src/main/res -o compiled_res.zip

# 链接资源生成 R.java
aapt2 link -o app.apk --manifest app/src/main/AndroidManifest.xml -I $ANDROID_HOME/platforms/android-34/android.jar --java generated_src compiled_res.zip

# 编译 Kotlin/Java 代码
# (需要先用 kotlinc/javac 编译，较复杂，建议使用 Gradle)

# 使用 d8 编译 dex
d8 --output classes.dex generated_src/.../R.java app/src/main/java/...

# 打包 APK
zipalign -f 4 app.apk aligned.apk
apksigner sign --ks debug.keystore aligned.apk
```

## 安装到红米 K80 Pro
1. 将生成的 `app-debug.apk` 传输到手机
2. 在手机设置中开启 "允许安装未知来源应用"
3. 点击 APK 文件安装
4. 长按桌面空白处 -> 选择 "小部件" -> 找到 "热搜榜单" -> 拖拽到桌面
5. 首次添加会打开设置界面，配置字体大小、刷新间隔等
6. 点击保存后 Widget 会开始显示数据

## 权限说明
- `INTERNET` - 网络请求获取热搜数据
- `ACCESS_NETWORK_STATE` - 检查网络状态
- `FOREGROUND_SERVICE` - 后台同步服务
- `RECEIVE_BOOT_COMPLETED` - 开机自动启动同步

## 数据更新机制
- 使用 WorkManager 定时后台同步 (默认30分钟)
- 数据本地缓存，离线时显示上次数据
- 手动点击 Widget 标题栏可触发刷新
- 高频词基于当前所有热搜标题实时分析

## 适配说明
- 目标设备：红米 K80 Pro (Android 14, API 34)
- 最小支持：Android 7.0 (API 24)
- Widget 尺寸：5x4 单元格，支持水平/垂直调整大小
- 适配不同屏幕密度 (mdpi 到 xxxhdpi)

## 故障排除
1. **Widget 不显示数据**：检查网络连接，等待后台同步或手动刷新
2. **点击无反应**：检查是否授予了浏览器打开权限
3. **设置不生效**：重新添加 Widget 或重启手机
4. **构建失败**：检查 Android SDK 路径，确保网络可访问 Maven 仓库

## 邮箱发送
构建完成后，将 `app/build/outputs/apk/debug/app-debug.apk` 重命名为 `HotSearchWidget-v1.0.apk` 并发送到 252755820@qq.com

---
*生成时间: 2024-12-11*
*版本: 1.0.0*