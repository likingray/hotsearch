buildscript {
    repositories {
        maven { url = uri("https://maven.google.com") }
        maven { url = uri("https://mirrors.huaweicloud.com/repository/google/") }
        maven { url = uri("https://mirrors.huaweicloud.com/repository/central/") }
        maven { url = uri("https://mirrors.huaweicloud.com/repository/gradle-plugin/") }
    }
    dependencies {
        classpath("com.android.tools.build:gradle:8.5.0")
        classpath("org.jetbrains.kotlin:kotlin-gradle-plugin:1.9.24")
    }
}
plugins {
    id("com.android.application") version "8.5.0" apply false
    id("org.jetbrains.kotlin.android") version "1.9.24" apply false
}