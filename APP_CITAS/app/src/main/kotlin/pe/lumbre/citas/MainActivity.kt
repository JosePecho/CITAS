package pe.lumbre.citas

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.SystemBarStyle
import androidx.compose.runtime.remember
import androidx.lifecycle.createSavedStateHandle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import pe.lumbre.citas.presentation.DatingViewModel
import pe.lumbre.citas.presentation.LumbreApp

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (BuildConfig.DEBUG) {
            intent.getStringExtra("backend_url")?.let { url ->
                val uri = java.net.URI(url)
                require(uri.scheme in listOf("http", "https") && uri.host != null && uri.rawUserInfo == null)
                (application as LumbreApplication).backendUrl = url
            }
        }
        enableEdgeToEdge(statusBarStyle = SystemBarStyle.dark(android.graphics.Color.TRANSPARENT), navigationBarStyle = SystemBarStyle.dark(android.graphics.Color.TRANSPARENT))
        val container = (application as LumbreApplication).container
        setContent {
            val factory = remember {
                viewModelFactory {
                    initializer {
                        DatingViewModel(
                            observeProfiles = container.observeProfiles,
                            observeMatches = container.observeMatches,
                            observeMessages = container.observeMessages,
                            reactToProfile = container.reactToProfile,
                            sendMessage = container.sendMessage,
                            sendMessageImage = container.sendMessageImage,
                            reactToMessageUseCase = container.reactToMessage,
                            closeMatch = container.closeMatch,
                            blockMatch = container.blockMatch,
                            observeOwnProfile = container.observeOwnProfile,
                            saveOwnProfile = container.saveOwnProfile,
                            authenticate = container.authenticate,
                            authenticateGoogle = container.authenticateGoogle,
                            endSession = container.endSession,
                            refreshDating = container.refreshDating,
                            savedState = createSavedStateHandle(),
                        )
                    }
                }
            }
            LumbreApp(viewModel(factory = factory))
        }
    }
}
