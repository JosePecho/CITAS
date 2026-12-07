package pe.lumbre.citas.presentation

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private data class PlanPreview(
    val name: String,
    val price: String,
    val description: String,
    val benefits: List<String>,
    val accent: Color,
)

// Catálogo visual provisional. Los precios y derechos reales deben venir del
// proveedor de facturación y ser verificados por el servidor antes de activarse.
private val planPreviews = listOf(
    PlanPreview("Lumbre Gratis", "S/ 0", "Tu primera chispa empieza aquí.",
        listOf("Descubrir personas", "15 likes al día", "Hasta 3 chats activos"), Muted),
    PlanPreview("Lumbre Plus", "S/ 19.90", "Más oportunidades de conectar.",
        listOf("Likes ilimitados", "Chats ilimitados con tus matches", "Todo lo incluido en Gratis"), Coral),
    PlanPreview("Lumbre Pro", "S/ 34.90", "Haz que tu chispa llegue más lejos.",
        listOf("Todo lo incluido en Plus", "Ver quién te dio like", "Filtros de búsqueda avanzados", "1 impulso de visibilidad al mes"), Gold),
)

@Composable
fun PlansScreen(back: () -> Unit) {
    var selected by rememberSaveable { mutableIntStateOf(1) }
    var checkout by rememberSaveable { mutableStateOf(false) }
    var completed by rememberSaveable { mutableStateOf(false) }
    val plan = planPreviews[selected]
    BackHandler { if (checkout) checkout = false else back() }

    Column(Modifier.fillMaxSize()) {
        Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            IconButton({ if (checkout) checkout = false else back() }) { Symbol(Mark.BACK, Muted, 22.dp, "Volver") }
            Text(if (checkout) "Resumen de compra" else "Planes Lumbre", style = MaterialTheme.typography.titleMedium, modifier = Modifier.weight(1f))
            Text("VISTA PREVIA", color = Gold, fontSize = 9.sp, modifier = Modifier.padding(end = 8.dp))
        }
        LazyColumn(Modifier.weight(1f), contentPadding = PaddingValues(20.dp), verticalArrangement = Arrangement.spacedBy(18.dp)) {
            if (!checkout) {
                item {
                    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Eyebrow("ELIGE CÓMO BRILLAR", color = Gold)
                        Text("Una chispa.\nMás posibilidades.", style = MaterialTheme.typography.headlineLarge)
                        Text("Encuentra el plan que va contigo y descubre sus ventajas.", color = Muted)
                        Surface(color = Field, shape = RoundedCornerShape(12.dp)) {
                            Text("Tu plan actual: Lumbre Gratis", Modifier.padding(12.dp), style = MaterialTheme.typography.bodyMedium)
                        }
                    }
                }
                items(planPreviews.size) { index ->
                    val item = planPreviews[index]
                    val active = selected == index
                    Surface(onClick = { selected = index }, shape = RoundedCornerShape(20.dp),
                        color = if (active) item.accent.copy(alpha = .10f) else Panel,
                        border = BorderStroke(if (active) 2.dp else 1.dp, if (active) item.accent else Line)) {
                        Column(Modifier.fillMaxWidth().padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Text(item.name, style = MaterialTheme.typography.titleLarge, modifier = Modifier.weight(1f))
                                if (index == 1) Text("POPULAR", fontSize = 9.sp, color = Coral, fontWeight = FontWeight.Bold)
                                if (index == 2) Symbol(Mark.SPARK, Gold, 24.dp)
                                if (index == 0) Text("ACTUAL", fontSize = 9.sp, color = Muted)
                            }
                            Row(verticalAlignment = Alignment.Bottom) {
                                Text(item.price, fontSize = 29.sp, fontWeight = FontWeight.Bold, color = item.accent)
                                Text(if (index == 0) " / gratis" else " / mes", color = Muted, modifier = Modifier.padding(bottom = 5.dp))
                            }
                            Text(item.description, color = Muted)
                            HorizontalDivider(color = Line)
                            item.benefits.forEach { BenefitLine(it, item.accent) }
                            if (active) Text("Seleccionado", color = item.accent, fontSize = 10.sp)
                        }
                    }
                }
                item {
                    Text("Propuesta de precios y ventajas. Los límites indicados aún no se aplican a tu cuenta. Los planes de pago todavía no están disponibles.", color = Muted, style = MaterialTheme.typography.bodySmall)
                    Text("Los chats requieren un match mutuo. Un plan no permite escribir a quien no te ha dado like.", color = Faint, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 10.dp))
                }
            } else {
                item {
                    Column(Modifier.fillMaxWidth().background(Brush.linearGradient(listOf(Panel, plan.accent.copy(alpha = .16f))), RoundedCornerShape(20.dp)).border(1.dp, plan.accent.copy(alpha = .5f), RoundedCornerShape(20.dp)).padding(22.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
                        Symbol(Mark.SPARK, plan.accent, 36.dp)
                        Eyebrow("TU ELECCIÓN", color = plan.accent)
                        Text(plan.name, style = MaterialTheme.typography.headlineMedium)
                        Text("${plan.price} / mes", style = MaterialTheme.typography.titleLarge)
                        plan.benefits.forEach { BenefitLine(it, plan.accent) }
                    }
                }
                item {
                    Column(Modifier.fillMaxWidth().background(Panel, RoundedCornerShape(16.dp)).padding(18.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
                        Eyebrow("RESUMEN")
                        SummaryLine("Frecuencia propuesta", "Mensual")
                        SummaryLine("Precio de referencia", plan.price)
                        HorizontalDivider(color = Line)
                        SummaryLine("Total a cobrar hoy", "S/ 0.00")
                    }
                }
                item {
                    Text("Compra de demostración", style = MaterialTheme.typography.titleMedium, color = Gold)
                    Text("Puedes recorrer la compra sin ingresar datos de pago. No se realizará ningún cargo ni se activará una suscripción. Tu cuenta seguirá en Lumbre Gratis.", color = Muted, modifier = Modifier.padding(top = 10.dp))
                }
            }
        }
        Column(Modifier.fillMaxWidth().background(Night).padding(horizontal = 20.dp, vertical = 12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            if (selected == 0 && !checkout) {
                PrimaryButton("Continuar con Gratis", back, mark = Mark.CHECK)
            } else {
                PrimaryButton(if (checkout) "Simular compra · sin cobro" else "Ver compra de ${plan.name.removePrefix("Lumbre ")}", {
                    if (checkout) completed = true else checkout = true
                }, mark = Mark.SPARK)
            }
            Text("Demostración · no se solicitan datos bancarios", color = Faint, fontSize = 9.sp)
        }
    }
    if (completed) AlertDialog(onDismissRequest = { completed = false },
        icon = { Symbol(Mark.CHECK, Gold, 32.dp) }, title = { Text("¡Así se vería tu compra!") },
        text = { Text("Completaste la demostración de ${plan.name}. No se hizo ningún cobro. Tu cuenta continúa en Lumbre Gratis.") },
        confirmButton = { TextButton({ completed = false; checkout = false }) { Text("Volver a los planes") } })
}

@Composable
private fun BenefitLine(text: String, accent: Color) {
    Row(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.Top) {
        Symbol(Mark.CHECK, accent, 18.dp)
        Text(text, style = MaterialTheme.typography.bodyMedium, modifier = Modifier.weight(1f))
    }
}

@Composable
private fun SummaryLine(label: String, value: String) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        Text(label, color = Muted, modifier = Modifier.weight(1f))
        Text(value, fontWeight = FontWeight.SemiBold)
    }
}
