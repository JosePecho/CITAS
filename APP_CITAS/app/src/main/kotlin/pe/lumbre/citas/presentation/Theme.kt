package pe.lumbre.citas.presentation

import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.*
import androidx.compose.ui.unit.sp
import pe.lumbre.citas.R

val Night = Color(0xFF1A192D)
val Panel = Color(0xFF242338)
val Field = Color(0xFF2D2B43)
val Line = Color(0xFF3B394F)
val Coral = Color(0xFFFF365F)
val Muted = Color(0xFFABA7C5)
val Faint = Color(0xFF77738F)
val Gold = Color(0xFFFFB75E)
val Poppins = FontFamily(
    Font(R.font.poppins_regular), Font(R.font.poppins_medium, FontWeight.Medium),
    Font(R.font.poppins_semibold, FontWeight.SemiBold), Font(R.font.poppins_bold, FontWeight.Bold),
)
private val palette = darkColorScheme(
    primary = Coral, onPrimary = Color.White, primaryContainer = Color(0xFF54233B),
    secondary = Muted, background = Night, surface = Night, surfaceVariant = Panel,
    surfaceContainer = Panel, surfaceContainerHigh = Field, surfaceContainerHighest = Field,
    onBackground = Color.White, onSurface = Color.White, onSurfaceVariant = Muted,
    outline = Line, outlineVariant = Line,
)
private val typography = Typography(
    headlineLarge = TextStyle(fontFamily = Poppins, fontSize = 32.sp, lineHeight = 38.sp, letterSpacing = (-1).sp),
    headlineMedium = TextStyle(fontFamily = Poppins, fontSize = 25.sp, lineHeight = 32.sp, letterSpacing = (-0.8).sp),
    titleLarge = TextStyle(fontFamily = Poppins, fontSize = 22.sp, lineHeight = 29.sp, letterSpacing = (-0.6).sp),
    titleMedium = TextStyle(fontFamily = Poppins, fontSize = 14.sp, lineHeight = 21.sp, fontWeight = FontWeight.SemiBold),
    bodyLarge = TextStyle(fontFamily = Poppins, fontSize = 14.sp, lineHeight = 22.sp),
    bodyMedium = TextStyle(fontFamily = Poppins, fontSize = 12.sp, lineHeight = 19.sp),
    bodySmall = TextStyle(fontFamily = Poppins, fontSize = 10.sp, lineHeight = 16.sp),
    labelLarge = TextStyle(fontFamily = Poppins, fontSize = 12.sp, fontWeight = FontWeight.SemiBold),
    labelMedium = TextStyle(fontFamily = Poppins, fontSize = 10.sp, fontWeight = FontWeight.Medium),
    labelSmall = TextStyle(fontFamily = Poppins, fontSize = 8.sp, lineHeight = 12.sp),
)
@Composable fun LumbreTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = palette, typography = typography, content = content)
}
