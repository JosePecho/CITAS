package pe.lumbre.citas.presentation

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import pe.lumbre.domain.model.Profile

@Composable
fun MapScreen(profiles: List<Profile>,select: (Profile)->Unit) {
    Column(Modifier.fillMaxSize().padding(20.dp),verticalArrangement=Arrangement.spacedBy(16.dp)) {
        Text("Personas",style=MaterialTheme.typography.titleLarge)
        Text("Todos los perfiles disponibles, sin filtros de preferencias ni distancia. Mostramos la distancia cuando ambos tienen ubicación registrada.",color=Muted,fontSize=11.sp)
        if(profiles.isEmpty()) EmptyState("No hay perfiles nuevos disponibles","Actualiza Descubrir para buscar novedades.")
        LazyColumn(verticalArrangement=Arrangement.spacedBy(16.dp)) {
            items(profiles,key={it.id}) { profile ->
                Column(Modifier.fillMaxWidth().clickable{select(profile)}.padding(vertical=8.dp)) {
                    Portrait(profile.photos.firstOrNull(), profile.name, Modifier.size(58.dp).clip(CircleShape))
                    Text("${profile.name}, ${profile.age}",style=MaterialTheme.typography.titleMedium)
                    Text(profile.city,color=Muted,fontSize=11.sp)
                    Text(profile.distanceKm?.let{"A $it km"} ?: "Distancia no disponible",color=Faint,fontSize=10.sp)
                }
                HorizontalDivider(color=Line)
            }
        }
    }
}
