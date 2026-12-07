plugins { alias(libs.plugins.kotlin.jvm) }
kotlin { jvmToolchain(17) }
dependencies {
    implementation(project(":domain"))
    implementation(libs.coroutines.core)
    compileOnly("org.json:json:20240303")
    testImplementation(libs.junit)
    testImplementation(libs.coroutines.test)
}
