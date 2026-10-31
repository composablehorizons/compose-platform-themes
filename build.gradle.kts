@file:OptIn(org.jetbrains.kotlin.gradle.ExperimentalKotlinGradlePluginApi::class)

import org.jetbrains.kotlin.gradle.dsl.JvmTarget
import org.jetbrains.kotlin.gradle.plugin.KotlinSourceSetTree

plugins {
    id("com.composables.kpm") version "0.5.1"

  kotlin("multiplatform") version "2.4.0"
  kotlin("plugin.compose") version "2.4.0"
  id("org.jetbrains.compose") version "1.12.0"
  id("com.android.library") version "9.1.1"
}

kotlin {
  jvmToolchain(17)
  compilerOptions {
    optIn.add("androidx.compose.ui.test.ExperimentalTestApi")
    optIn.add("org.jetbrains.compose.resources.ExperimentalResourceApi")
  }
  androidTarget {
    publishLibraryVariants("release", "debug")
    compilerOptions { jvmTarget = JvmTarget.JVM_17 }
    instrumentedTestVariant.sourceSetTree.set(KotlinSourceSetTree.test)
  }
  jvm()
  js { browser() }
  @OptIn(org.jetbrains.kotlin.gradle.ExperimentalWasmDsl::class)
  wasmJs { browser() }
  listOf(iosArm64(), iosSimulatorArm64()).forEach { target ->
    target.binaries.framework {
      baseName = "ComposeUnstyledPlatformTheme"
      isStatic = true
    }
  }
  applyDefaultHierarchyTemplate {
    common {
      group("nonAndroid") {
        withIos()
        withJvm()
        withJs()
        withWasmJs()
      }
      group("nonWeb") {
        withIos()
        withAndroidTarget()
        withJvm()
      }
    }
  }
  sourceSets {
    commonTest.dependencies {
      implementation(kotlin("test"))
      implementation("com.willowtreeapps.assertk:assertk:0.28.1")
      implementation("org.jetbrains.compose.ui:ui-test:1.12.0")
    }
    jvmTest.dependencies {
      implementation("org.jetbrains.compose.ui:ui-test-junit4:1.12.0")
      implementation(compose.desktop.currentOs) {
        exclude(group = "org.jetbrains.compose.material", module = "material")
      }
    }
    androidInstrumentedTest.dependencies {
      implementation("androidx.compose.ui:ui-test-junit4-android:1.8.2")
      implementation("androidx.compose.ui:ui-test-manifest:1.8.2")
      implementation("androidx.test:runner:1.5.2")
    }
  }
}

android {
  namespace = "com.composeunstyled.platformtheme"
  compileSdk = 37
  defaultConfig {
    minSdk = 23
    testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
  }
}

compose.resources {
  packageOfResClass = "com.composables.composeunstyled_platformtheme.generated.resources"
}
