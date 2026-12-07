package pe.lumbre.citas.presentation

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.*
import androidx.compose.foundation.shape.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.*
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.*
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.*
import androidx.compose.ui.window.Dialog
import pe.lumbre.domain.model.*
import androidx.core.content.FileProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

private val CHAT_STICKERS = listOf("😀", "😍", "🥰", "😘", "😎", "😂", "😊", "😉", "❤️", "💕", "🔥", "🌹", "✨", "🫶", "🐻", "🐱")

@Composable
fun DiscoverScreen(state: DatingUiState,saved: Set<Long>,onlySaved: Boolean,toggleSaved: ()->Unit,bookmark: (Long)->Unit,react: (Long,Reaction)->Unit,refresh: ()->Unit) {
    val profiles=state.profiles.filter {(!onlySaved || it.id in saved)}
    Column(Modifier.fillMaxSize()) {
        Row(Modifier.fillMaxWidth().padding(horizontal=20.dp,vertical=16.dp),verticalAlignment=Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {Brand(true);Text("Conexiones con intención",fontSize=9.sp,color=Faint,modifier=Modifier.padding(top=4.dp))}
            SmallIconButton(Mark.BOOKMARK,if(onlySaved) "Ver todos" else "Ver guardados",toggleSaved)
        }
        Row(Modifier.fillMaxWidth().padding(horizontal=20.dp),verticalAlignment=Alignment.CenterVertically) {
            Text(if(profiles.isEmpty()) "Perfiles del servidor" else "Mira el perfil de frente y elige una opción",fontSize=10.sp,color=Muted,modifier=Modifier.weight(1f))
            TextButton(refresh,enabled=!state.busy) {Text("Actualizar",fontSize=10.sp)}
        }
        if(profiles.isEmpty()) {
            if(state.busy) Box(Modifier.fillMaxWidth().weight(1f),contentAlignment=Alignment.Center){CircularProgressIndicator(color=Coral)}
            else EmptyState(if(onlySaved) "Aún no tienes perfiles guardados" else "No hay perfiles nuevos disponibles","Mostramos todos los perfiles adultos completos y activos. Los perfiles ya reaccionados y los bloqueos no aparecen. Pulsa Actualizar para buscar novedades.")
        } else Box(Modifier.fillMaxWidth().weight(1f).padding(horizontal=20.dp)) {
            val profile=profiles.first()
            key(profile.id) {
            Column(Modifier.fillMaxSize().padding(bottom=14.dp).clip(RoundedCornerShape(20.dp)).background(Panel).border(1.dp,Line,RoundedCornerShape(20.dp)).verticalScroll(rememberScrollState())) {
                    Box(Modifier.fillMaxWidth().height(300.dp).background(Brush.verticalGradient(listOf(Field,Color(0xFF151426))))) {
                        Portrait(profile.photos.firstOrNull(),profile.name,Modifier.fillMaxSize())
                        Surface(Modifier.align(Alignment.TopEnd).padding(14.dp),shape=RoundedCornerShape(50),color=Night.copy(alpha=.6f),border=BorderStroke(1.dp,Line)) {
                            Row(Modifier.padding(horizontal=10.dp,vertical=5.dp),verticalAlignment=Alignment.CenterVertically) {Symbol(Mark.PIN,Muted,12.dp);Text(profile.distanceKm?.let{" a aprox. $it km"} ?: " Distancia no disponible",fontSize=9.sp)}
                        }
                        Column(Modifier.align(Alignment.BottomStart).padding(18.dp)) {
                            Text("${profile.name}, ${profile.age}",style=MaterialTheme.typography.titleLarge)
                            Text("${profile.city} · Con intención",fontSize=10.sp,color=Muted)
                        }
                    }
                    Column(Modifier.padding(16.dp),verticalArrangement=Arrangement.spacedBy(14.dp)) {
                        Row(horizontalArrangement=Arrangement.spacedBy(6.dp)) {profile.interests.forEach {Text(it,Modifier.background(Field,RoundedCornerShape(50)).padding(horizontal=9.dp,vertical=5.dp),fontSize=8.sp,color=Muted)} }
                        Eyebrow("MI VIBRA")
                        Text("“${profile.biography}”",fontSize=11.sp,lineHeight=18.sp)
                        Row(horizontalArrangement=Arrangement.spacedBy(8.dp),verticalAlignment=Alignment.CenterVertically) {
                            PrimaryButton("Me interesa",{react(profile.id,Reaction.LIKE)},Modifier.weight(1.8f),enabled=!state.busy,mark=Mark.SPARK)
                            OutlineAction("Paso",{if(!state.busy) react(profile.id,Reaction.DISLIKE)},Modifier.weight(1f))
                            IconButton({bookmark(profile.id)},Modifier.size(44.dp).border(1.dp,if(profile.id in saved) Coral else Line,RoundedCornerShape(12.dp))) {Symbol(Mark.BOOKMARK,if(profile.id in saved) Coral else Muted,18.dp,"Guardar a ${profile.name}")}
                        }
                    }
            }
            }
        }
    }
}

@Composable
fun SparksScreen(matches: List<Match>,open: (Long)->Unit,premium: ()->Unit) {
    var filter by rememberSaveable {mutableIntStateOf(0)}
    val visible=matches.filter {it.status!=MatchStatus.BLOCKED && when(filter){1->it.profile.distanceKm?.let{d->d<=5}==true;2->it.profile.distanceKm?.let{d->d>5}==true;else->true}}
    LazyColumn(contentPadding=PaddingValues(20.dp),verticalArrangement=Arrangement.spacedBy(20.dp)) {
        item {
            Eyebrow("CONEXIONES MUTUAS")
            Row(Modifier.fillMaxWidth().padding(top=10.dp),verticalAlignment=Alignment.CenterVertically) {
                Text("Chispas",style=MaterialTheme.typography.headlineMedium,modifier=Modifier.weight(1f))
                Box(Modifier.size(28.dp).background(Coral,RoundedCornerShape(9.dp)),contentAlignment=Alignment.Center){Text(matches.count{it.status==MatchStatus.ACTIVE}.toString(),fontSize=12.sp,fontWeight=FontWeight.Bold)}
            }
            Row(Modifier.padding(top=18.dp),horizontalArrangement=Arrangement.spacedBy(8.dp)) {listOf("Todos","Cerca","Lejos").forEachIndexed {i,label -> Tag(label,filter==i,Modifier.weight(1f)){filter=i}}}
        }
        item {HorizontalDivider(color=Line);Eyebrow("LUMBRE ENCENDIDA",Modifier.padding(top=20.dp))}
        if(visible.isEmpty()) item {Text("Tu próxima conexión empieza con un interés mutuo. Explora Descubrir.",color=Muted,fontSize=12.sp)}
        items(visible,key={it.id}) {match -> MatchRow(match,{open(match.id)},true);HorizontalDivider(Modifier.padding(top=16.dp),color=Line.copy(alpha=.7f))}
        item {
            Column(Modifier.fillMaxWidth().background(Brush.linearGradient(listOf(Panel,Color(0xFF2E2237))),RoundedCornerShape(18.dp)).border(1.dp,Line,RoundedCornerShape(18.dp)).padding(16.dp),verticalArrangement=Arrangement.spacedBy(12.dp)) {
                Row(verticalAlignment=Alignment.CenterVertically) {Column(Modifier.weight(1f)){Eyebrow("TE DIERON CHISPA");Text("Descubre a quién le interesas",fontSize=14.sp)};Symbol(Mark.LOCK,Gold,20.dp)}
                PrimaryButton("Ver planes Plus y Pro",premium,mark=Mark.SPARK)
                Text("Si la chispa es mutua, el perfil se revelará automáticamente.",fontSize=8.sp,color=Faint)
                Text("Vista previa de planes · sin pagos activos",fontSize=8.sp,color=Faint)
            }
        }
    }
}

@Composable
private fun MatchRow(match: Match,open: ()->Unit,badge: Boolean=false) {
    Row(Modifier.fillMaxWidth().clickable(onClick=open),verticalAlignment=Alignment.CenterVertically) {
        Portrait(match.profile.photos.firstOrNull(),match.profile.name,Modifier.size(46.dp).clip(RoundedCornerShape(13.dp)))
        Column(Modifier.weight(1f).padding(start=12.dp)) {
            Text("${match.profile.name}, ${match.profile.age}",fontSize=12.sp,fontWeight=FontWeight.SemiBold)
            Text(if(match.status==MatchStatus.ACTIVE) match.profile.distanceKm?.let{"Aprox. $it km de ti"} ?: "Distancia no disponible" else "Match cerrado",fontSize=9.sp,color=Muted)
        }
        if(match.status==MatchStatus.ACTIVE) TextButton(onClick=open,contentPadding=PaddingValues(horizontal=8.dp,vertical=4.dp)) { Text("Chatear",fontSize=10.sp,color=Coral) }
        else if(badge) Text("Match cerrado",fontSize=8.sp,color=Muted)
        else Symbol(Mark.NEXT,Faint,16.dp)
    }
}

@Composable
fun ChatsScreen(matches: List<Match>,search: String,showSearch: Boolean,toggleSearch: ()->Unit,changeSearch: (String)->Unit,open: (Long)->Unit,all: ()->Unit) {
    val visible=matches.filter {it.status!=MatchStatus.BLOCKED && it.profile.name.contains(search,ignoreCase=true)}
    LazyColumn(contentPadding=PaddingValues(20.dp),verticalArrangement=Arrangement.spacedBy(20.dp)) {
        item {Eyebrow("TUS CONEXIONES");Row(Modifier.padding(top=10.dp).fillMaxWidth(),verticalAlignment=Alignment.CenterVertically){Text("Chats",style=MaterialTheme.typography.headlineMedium,modifier=Modifier.weight(1f));SmallIconButton(Mark.SEARCH,"Buscar conversaciones",toggleSearch)}}
        if(showSearch) item {OnboardField("Buscar",search,changeSearch,"Nombre de tu conexión",mark=Mark.SEARCH)}
        item {
            Row(Modifier.fillMaxWidth(),verticalAlignment=Alignment.CenterVertically){Text("Nuevas chispas",fontSize=11.sp,fontWeight=FontWeight.SemiBold,modifier=Modifier.weight(1f));TextButton(all){Text("Ver todas",color=Coral,fontSize=9.sp)}}
            if(visible.isNotEmpty()) LazyRow(horizontalArrangement=Arrangement.spacedBy(16.dp)) {items(visible.filter{it.status==MatchStatus.ACTIVE},key={it.id}){match -> Column(Modifier.clickable{open(match.id)},horizontalAlignment=Alignment.CenterHorizontally){Box(Modifier.size(58.dp).border(1.5.dp,Coral,CircleShape).padding(4.dp)){Portrait(match.profile.photos.firstOrNull(),match.profile.name,Modifier.fillMaxSize().clip(CircleShape))};Text(match.profile.name,fontSize=8.sp,color=Muted,modifier=Modifier.padding(top=5.dp))}}}
        }
        item {HorizontalDivider(color=Line);Eyebrow("MENSAJES",Modifier.padding(top=22.dp))}
        if(visible.isEmpty()) item {EmptyState("Aquí empiezan las conversaciones","Conecta con alguien en Descubrir para comenzar un chat.")}
        items(visible,key={it.id}) {match -> MatchRow(match,{open(match.id)});HorizontalDivider(Modifier.padding(top=18.dp),color=Line.copy(alpha=.6f))}
    }
}

@Composable
fun ConversationScreen(state: DatingUiState,match: Match,back: ()->Unit,send: (String,()->Unit)->Unit,sendImage: (String,String,()->Unit)->Unit,reactMessage: (Long,Long,MessageReaction?)->Unit,close: ()->Unit,block: ()->Unit) {
    var draft by rememberSaveable(match.id) {mutableStateOf("")}
    var showStickers by rememberSaveable(match.id) {mutableStateOf(false)}
    var cameraUri by remember(match.id) {mutableStateOf<Uri?>(null)}
    var photoError by remember {mutableStateOf<String?>(null)}
    var enlargedPhoto by remember {mutableStateOf<String?>(null)}
    val context=LocalContext.current
    val scope=rememberCoroutineScope()
    val application=context.applicationContext as pe.lumbre.citas.LumbreApplication
    fun uploadPhoto(uri: Uri) {
        scope.launch {
            photoError=null
            try {
                val encoded=withContext(Dispatchers.IO){application.container.encodeChatPhoto(uri)}
                sendImage(encoded,"Foto"){}
            } catch(error: Exception) { photoError=error.message ?: "No se pudo preparar la foto." }
        }
    }
    val gallery=rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri -> uri?.let(::uploadPhoto) }
    val camera=rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { success ->
        val capturedUri=cameraUri
        cameraUri=null
        if(success && capturedUri!=null) uploadPhoto(capturedUri)
        else if(!success) photoError="No se pudo tomar la foto. Inténtalo de nuevo."
    }
    val scroll=rememberLazyListState()
    LaunchedEffect(state.messages.size){if(state.messages.isNotEmpty()) scroll.animateScrollToItem(state.messages.lastIndex)}
    Column(Modifier.fillMaxSize().imePadding().padding(horizontal=20.dp)) {
        Row(Modifier.fillMaxWidth().padding(vertical=12.dp),verticalAlignment=Alignment.CenterVertically){IconButton(back){Symbol(Mark.BACK,Muted,20.dp,"Volver")};Portrait(match.profile.photos.firstOrNull(),match.profile.name,Modifier.size(38.dp).clip(CircleShape));Column(Modifier.padding(start=12.dp)){Text(match.profile.name,fontSize=14.sp,fontWeight=FontWeight.SemiBold);Text("Conexión mutua",fontSize=9.sp,color=Faint)}}
        Row{TextButton(close,enabled=!state.busy && match.status==MatchStatus.ACTIVE){Text("Cerrar match",fontSize=10.sp)};TextButton(block,enabled=!state.busy && match.status!=MatchStatus.BLOCKED){Text("Bloquear",fontSize=10.sp)}}
        HorizontalDivider(color=Line)
        LazyColumn(state=scroll,modifier=Modifier.weight(1f).fillMaxWidth(),contentPadding=PaddingValues(vertical=20.dp),verticalArrangement=Arrangement.spacedBy(12.dp)) {
            if(state.messages.isEmpty()) item {Text("Tienen una chispa en común. Un saludo puede ser el comienzo de algo bonito.",color=Muted,fontSize=12.sp)}
            items(state.messages,key={it.id}){message -> Row(Modifier.fillMaxWidth(),horizontalArrangement=if(message.fromMe) Arrangement.End else Arrangement.Start){
                val imagePath=message.imagePath
                Column(Modifier.widthIn(max=290.dp),horizontalAlignment=if(message.fromMe) Alignment.End else Alignment.Start,verticalArrangement=Arrangement.spacedBy(5.dp)) {
                    if(imagePath!=null) Column(Modifier.widthIn(max=280.dp).background(if(message.fromMe) Coral.copy(alpha=.14f) else Panel,RoundedCornerShape(16.dp)).padding(8.dp),verticalArrangement=Arrangement.spacedBy(6.dp)) {
                        ChatPhoto(imagePath,Modifier.widthIn(max=260.dp).heightIn(max=260.dp).clip(RoundedCornerShape(12.dp)).clickable { enlargedPhoto=imagePath })
                        if(message.text.isNotBlank() && message.text!="Foto") Text(message.text,fontSize=11.sp)
                    } else Text(message.text,Modifier.widthIn(max=280.dp).background(if(message.fromMe) Coral.copy(alpha=.2f) else Panel,RoundedCornerShape(16.dp)).padding(if(message.text in CHAT_STICKERS) 6.dp else 14.dp),fontSize=if(message.text in CHAT_STICKERS) 42.sp else 12.sp,lineHeight=if(message.text in CHAT_STICKERS) 48.sp else 20.sp)
                    Row(horizontalArrangement=Arrangement.spacedBy(3.dp)) {
                        MessageReaction.entries.forEach { reaction ->
                            val count=message.reactions[reaction] ?: 0
                            Text(text=reaction.emoji+(if(count>0) " $count" else ""),fontSize=if(message.myReaction==reaction) 14.sp else 12.sp,
                                modifier=Modifier.clip(CircleShape).background(if(message.myReaction==reaction) Coral.copy(alpha=.22f) else Panel.copy(alpha=.75f)).clickable(enabled=!state.busy && match.status==MatchStatus.ACTIVE) {
                                    reactMessage(match.id,message.id,if(message.myReaction==reaction) null else reaction)
                                }.padding(horizontal=5.dp,vertical=2.dp))
                        }
                    }
                }
            }}
        }
        if(match.status==MatchStatus.ACTIVE) {
            photoError?.let { Text(it,color=Coral,fontSize=10.sp,modifier=Modifier.padding(bottom=6.dp)) }
            Row(Modifier.fillMaxWidth().padding(bottom=8.dp),horizontalArrangement=Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick={gallery.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))},enabled=!state.busy,modifier=Modifier.weight(1f)) {
                    Symbol(Mark.IMAGE,Color.White,16.dp);Spacer(Modifier.width(6.dp));Text("Elegir de galería",fontSize=10.sp)
                }
                OutlinedButton(onClick={
                    if(!state.busy) runCatching {
                        val folder=File(context.cacheDir,"chat_camera").apply {mkdirs()}
                        val photo=File.createTempFile("chat_", ".jpg", folder)
                        val uri=FileProvider.getUriForFile(context,context.packageName+".files",photo)
                        cameraUri=uri
                        camera.launch(uri)
                    }.onFailure {photoError="No se pudo abrir la cámara de este dispositivo."}
                },enabled=!state.busy,modifier=Modifier.weight(1f)) {
                    Symbol(Mark.CAMERA,Color.White,16.dp);Spacer(Modifier.width(6.dp));Text("Tomar foto",fontSize=10.sp)
                }
            }
        }
        if(match.status==MatchStatus.ACTIVE) Row(Modifier.fillMaxWidth().padding(bottom=12.dp),verticalAlignment=Alignment.Bottom,horizontalArrangement=Arrangement.spacedBy(6.dp)) {
            OutlinedButton({showStickers=true},enabled=!state.busy,modifier=Modifier.size(42.dp),contentPadding=PaddingValues(0.dp),shape=CircleShape){Text("☺",fontSize=17.sp)}
            OnboardField("Mensaje",draft,{if(it.length<=2000) draft=it},"Escribe algo...",Modifier.weight(1f),maxLines=1)
            FilledIconButton({send(draft){draft=""}},enabled=draft.isNotBlank()&&!state.busy,modifier=Modifier.size(42.dp),shape=CircleShape,colors=IconButtonDefaults.filledIconButtonColors(containerColor=Coral,contentColor=Color.White)) { Symbol(Mark.SEND,Color.White,19.dp,"Enviar mensaje") }
        } else Text("Esta conversación está cerrada.",Modifier.padding(vertical=18.dp),color=Muted)
    }
    if(showStickers && match.status==MatchStatus.ACTIVE) AlertDialog(
        onDismissRequest={showStickers=false},
        title={Text("Elige un sticker")},
        text={Column(verticalArrangement=Arrangement.spacedBy(4.dp)){CHAT_STICKERS.chunked(4).forEach { row -> Row(horizontalArrangement=Arrangement.spacedBy(4.dp)){row.forEach { sticker -> TextButton(onClick={if(!state.busy) send(sticker){showStickers=false}},enabled=!state.busy,modifier=Modifier.weight(1f)){Text(sticker,fontSize=28.sp)} } } } }},
        confirmButton={TextButton({showStickers=false}){Text("Cerrar")}}
    )
    enlargedPhoto?.let { path -> Dialog(onDismissRequest={enlargedPhoto=null}) {
        Box(Modifier.fillMaxWidth().fillMaxHeight(.9f).background(Color.Black,RoundedCornerShape(16.dp)).clickable { enlargedPhoto=null },contentAlignment=Alignment.Center) {
            ChatPhoto(path,Modifier.fillMaxWidth().fillMaxHeight(.9f).padding(8.dp))
        }
    } }
}

@Composable
fun OwnProfileScreen(profile: OnboardingProfile,matches: List<Match>,savedCount: Int,edit: ()->Unit,logout: ()->Unit,deleteAccount: ()->Unit,busy: Boolean,premium: ()->Unit) {
    val display=profile
    val percentage=profile.completionPercentage
    LazyColumn(contentPadding=PaddingValues(20.dp),verticalArrangement=Arrangement.spacedBy(18.dp)) {
        item { Brand(true) }
        item {
            Column(Modifier.fillMaxWidth(),horizontalAlignment=Alignment.CenterHorizontally,verticalArrangement=Arrangement.spacedBy(12.dp)) {
                Box(Modifier.size(104.dp).clickable(onClick=edit)) {Portrait(display.photos.firstOrNull(),display.firstName,Modifier.fillMaxSize().clip(RoundedCornerShape(28.dp)));Box(Modifier.align(Alignment.BottomEnd).size(28.dp).background(Coral,RoundedCornerShape(9.dp)),contentAlignment=Alignment.Center){Symbol(Mark.CAMERA,Color.White,16.dp)}}
                Text("${display.firstName}, ${display.age}",style=MaterialTheme.typography.titleLarge)
                Text(profile.city.ifBlank{"Sin ciudad registrada"},color=Muted,fontSize=10.sp)
                OutlineAction("Editar perfil",edit,Modifier.width(150.dp))
            }
        }
        item {Row(Modifier.fillMaxWidth().background(Panel,RoundedCornerShape(16.dp)).border(1.dp,Line,RoundedCornerShape(16.dp)).padding(vertical=16.dp),horizontalArrangement=Arrangement.SpaceEvenly){listOf(savedCount.toString() to "Guardados",matches.count{it.status==MatchStatus.ACTIVE}.toString() to "Conexiones","$percentage%" to "Perfil").forEach {(value,label)->Column(horizontalAlignment=Alignment.CenterHorizontally){Text(value,fontWeight=FontWeight.Bold,fontSize=18.sp);Text(label,fontSize=8.sp,color=Faint)}}}}
        item {Column(Modifier.fillMaxWidth().background(Panel,RoundedCornerShape(16.dp)).border(1.dp,Line,RoundedCornerShape(16.dp)).padding(16.dp),verticalArrangement=Arrangement.spacedBy(14.dp)){Eyebrow("MI VIBRA");Text(display.biography.ifBlank{"Cuéntanos algo que te haga único."},fontSize=11.sp,lineHeight=18.sp);Row(horizontalArrangement=Arrangement.spacedBy(6.dp)){display.interests.take(4).forEach {Text(it,Modifier.background(Field,RoundedCornerShape(50)).padding(horizontal=9.dp,vertical=5.dp),fontSize=8.sp,color=Muted)}}}}
        item {
            Column(Modifier.fillMaxWidth().background(Brush.linearGradient(listOf(Color(0xFF45302E),Color(0xFF302239))),RoundedCornerShape(16.dp)).border(1.dp,Gold.copy(alpha=.35f),RoundedCornerShape(16.dp)).padding(18.dp),verticalArrangement=Arrangement.spacedBy(12.dp)) {
                Eyebrow("TU PLAN · LUMBRE GRATIS",color=Gold)
                Text("Dale más vida a tu chispa",style=MaterialTheme.typography.titleMedium)
                Text("Conoce Plus y Pro: likes y chats ilimitados, y nuevas formas de conectar.",fontSize=11.sp,color=Muted)
                PrimaryButton("Explorar planes",premium,mark=Mark.SPARK)
                Text("Vista previa · sin cobros",fontSize=9.sp,color=Faint)
            }
        }
        item {
            Column(Modifier.fillMaxWidth(), verticalArrangement=Arrangement.spacedBy(10.dp)) {
                OutlinedButton(logout, enabled=!busy, modifier=Modifier.fillMaxWidth(), shape=RoundedCornerShape(12.dp)) {
                    Text("Cerrar sesión", color=Color.White)
                }
                TextButton(deleteAccount, enabled=!busy, modifier=Modifier.fillMaxWidth()) {
                    Text("Eliminar cuenta", color=Coral)
                }
            }
        }
    }
}

@Composable fun EmptyState(title: String,description: String) {
    Column(Modifier.fillMaxWidth().padding(vertical=28.dp),verticalArrangement=Arrangement.spacedBy(12.dp)) {Text(title,style=MaterialTheme.typography.titleMedium);Text(description,color=Muted,style=MaterialTheme.typography.bodyMedium)}
}
