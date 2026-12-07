package pe.lumbre.citas.presentation

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.*
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.*
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import pe.lumbre.domain.model.*

@Composable
fun LumbreApp(viewModel: DatingViewModel) = LumbreTheme {
    val state by viewModel.state.collectAsStateWithLifecycle()
    val ownProfile by viewModel.ownProfile.collectAsStateWithLifecycle()
    var route by rememberSaveable {mutableStateOf("welcome")}
    var tab by rememberSaveable {mutableIntStateOf(0)}
    var info by rememberSaveable {mutableStateOf<String?>(null)}
    var confirmation by rememberSaveable {mutableStateOf<String?>(null)}
    var savedIds by rememberSaveable {mutableStateOf(longArrayOf())}
    var search by rememberSaveable {mutableStateOf("")}
    var showSearch by rememberSaveable {mutableStateOf(false)}
    var showSaved by rememberSaveable {mutableStateOf(false)}
    var premium by rememberSaveable {mutableStateOf(false)}
    var confirmDelete by rememberSaveable {mutableStateOf(false)}
    val google: (String,String) -> Unit = { token,email ->
        viewModel.google(token,email,onDone={completed ->
            route=if(completed) "home" else "onboarding"
        })
    }
    val exitAccount: (Boolean) -> Unit = { delete ->
        viewModel.endSession(delete) {
            route="login";tab=0;savedIds=longArrayOf();search="";showSearch=false;showSaved=false
            premium=false;info=null;confirmation=null;confirmDelete=false
        }
    }
    val snackbar=remember {SnackbarHostState()}
    val chat=state.matches.firstOrNull {it.id==state.selectedMatchId}
    LaunchedEffect(ownProfile.completed) {if(ownProfile.completed && route=="welcome") route="home"}
    LaunchedEffect(route) {
        if(route=="home") while(true) {
            viewModel.refresh()
            kotlinx.coroutines.delay(30_000)
        }
    }
    LaunchedEffect(state.notice) {state.notice?.let {snackbar.showSnackbar(it);viewModel.clearNotice()}}
    BackHandler(route=="home" && chat!=null && !premium) {viewModel.selectChat(null)}
    BackHandler(route=="home" && chat==null && tab!=0 && !premium) {tab=0}
    Scaffold(
        containerColor=Night,
        snackbarHost={SnackbarHost(snackbar)},
        bottomBar={if(route=="home" && !premium) {
            Column(Modifier.background(Night).navigationBarsPadding()) {
                HorizontalDivider(color=Line.copy(alpha=.7f))
                Row(Modifier.fillMaxWidth().height(66.dp)) {
                    val labels=listOf("Descubrir","Personas","Chispas","Chat","Perfil")
                    val marks=listOf(Mark.SPARK,Mark.PIN,Mark.BOOKMARK,Mark.CHAT,Mark.PERSON)
                    labels.forEachIndexed {i,label ->
                        Column(Modifier.weight(1f).fillMaxHeight().clickable {tab=i;viewModel.selectChat(null);if(i==2)viewModel.refresh()}.padding(top=14.dp),horizontalAlignment=Alignment.CenterHorizontally,verticalArrangement=Arrangement.spacedBy(5.dp)) {
                            Symbol(marks[i],if(i==tab) Coral else Faint,19.dp)
                            Text(label,fontSize=8.sp,color=if(i==tab) Coral else Faint)
                        }
                    }
                }
            }
        }},
    ) {padding ->
        Box(Modifier.padding(padding).consumeWindowInsets(padding).fillMaxSize()) {
            if(premium) PlansScreen {premium=false}
            else when(route) {
                "welcome" -> WelcomeScreen({route="register"},{route="login"},{info=it},{route="login"},{premium=true},state.busy,google)
                "register","login" -> AuthScreen(route=="register",state.busy,{route="welcome"},google) {email,password ->
                    viewModel.authenticate(email,password,route=="register") {completed -> route=if(completed) "home" else "onboarding"}
                }
                "onboarding","edit" -> OnboardingScreen(
                    initial=ownProfile,
                    busy=state.busy,back={route=if(route=="edit") "home" else "welcome"},
                    save={profile -> val destination=if(route=="edit") 4 else 0;viewModel.saveProfile(profile){tab=destination;route="home"}},
                )
                else -> if(state.loading) Box(Modifier.fillMaxSize(),contentAlignment=Alignment.Center){CircularProgressIndicator(color=Coral)}
                else if(chat!=null) ConversationScreen(state,chat,{viewModel.selectChat(null)},viewModel::send,viewModel::sendImage,viewModel::reactToMessage,{confirmation="close"},{confirmation="block"})
                else when(tab) {
                    0 -> DiscoverScreen(state,savedIds.toSet(),showSaved,{showSaved=!showSaved},
                        {id -> savedIds=if(id in savedIds) savedIds.filter {it!=id}.toLongArray() else savedIds+id},viewModel::react,{viewModel.refresh()})
                    1 -> MapScreen(state.profiles,{profile -> tab=0;info="${profile.name}, ${profile.age} · ${profile.city}"})
                    2 -> SparksScreen(state.matches,{viewModel.selectChat(it);tab=3},{premium=true})
                    3 -> ChatsScreen(state.matches,search,showSearch,{showSearch=!showSearch},{search=it},viewModel::selectChat,{tab=2})
                    else -> OwnProfileScreen(ownProfile,state.matches,savedIds.size,{route="edit"},{exitAccount(false)},{confirmDelete=true},state.busy,{premium=true})
                }
            }
        }
    }
    info?.let {text -> AlertDialog(onDismissRequest={info=null},text={Text(text)},confirmButton={TextButton({info=null}){Text("Entendido")}}) }
    if(confirmDelete) AlertDialog(
        onDismissRequest={if(!state.busy) confirmDelete=false},
        title={Text("¿Eliminar tu cuenta?")},
        text={Text("Tu perfil dejará de estar disponible, se cerrarán tus conexiones y todas tus sesiones. No podrás volver a entrar con esta cuenta. Esta acción no se puede deshacer desde la app.")},
        confirmButton={TextButton({exitAccount(true)},enabled=!state.busy){Text(if(state.busy) "Eliminando…" else "Eliminar cuenta",color=Coral)}},
        dismissButton={TextButton({confirmDelete=false},enabled=!state.busy){Text("Cancelar")}},
    )
    if(confirmation!=null && chat!=null) AlertDialog(onDismissRequest={confirmation=null},title={Text(if(confirmation=="block") "¿Bloquear a ${chat.profile.name}?" else "¿Cerrar este match?")},text={Text("La conversación dejará de aceptar mensajes.")},confirmButton={TextButton({if(confirmation=="block") viewModel.block(chat.id) else viewModel.close(chat.id);confirmation=null}){Text("Confirmar")}},dismissButton={TextButton({confirmation=null}){Text("Cancelar")}})
}
