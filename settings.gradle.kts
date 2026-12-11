pluginManagement {
    repositories {
        maven { url = uri("https://maven.google.com") }
        maven { url = uri("https://mirrors.huaweicloud.com/repository/google/") }
        maven { url = uri("https://mirrors.huaweicloud.com/repository/central/") }
        maven { url = uri("https://mirrors.huaweicloud.com/repository/gradle-plugin/") }
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        maven { url = uri("https://maven.google.com") }
        maven { url = uri("https://mirrors.huaweicloud.com/repository/google/") }
        maven { url = uri("https://mirrors.huaweicloud.com/repository/central/") }
        maven { url = uri("https://mirrors.huaweicloud.com/repository/gradle-plugin/") }
    }
}
rootProject.name = "HotSearchWidget"
include(":app")