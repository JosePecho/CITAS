package pe.lumbre.citas.presentation

import android.content.Intent
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.*
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.*
import androidx.compose.ui.*
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.*
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.*
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.*
import androidx.core.content.FileProvider
import pe.lumbre.domain.model.OnboardingProfile
import pe.lumbre.domain.usecase.ValidateOnboardingStep
import java.io.File

private val draftSaver = listSaver<OnboardingProfile, Any>(
    save = { listOf(it.contact,it.phoneRegistration,it.firstName,it.lastName,it.age,it.gender,it.biography,it.interests.joinToString("|"),it.preference,it.minimumAge,it.maximumAge,it.photos.joinToString("|"),it.completed,it.birthDate,it.city,it.completionPercentage) },
    restore = { OnboardingProfile(it[0] as String,it[1] as Boolean,it[2] as String,it[3] as String,it[4] as Int,it[5] as String,it[6] as String,(it[7] as String).split('|').filter(String::isNotBlank),it[8] as String,it[9] as Int,it[10] as Int,(it[11] as String).split('|').filter(String::isNotBlank),it[12] as Boolean,it[13] as String,it[14] as String,it[15] as Int) },
)

private val PERU_DEPARTMENTS = listOf(
    "Amazonas", "Áncash", "Apurímac", "Arequipa", "Ayacucho", "Cajamarca", "Callao", "Cusco",
    "Huancavelica", "Huánuco", "Ica", "Junín", "La Libertad", "Lambayeque", "Lima", "Loreto",
    "Madre de Dios", "Moquegua", "Pasco", "Piura", "Puno", "San Martín", "Tacna", "Tumbes", "Ucayali",
)

@Composable
fun WelcomeScreen(create: () -> Unit, explore: () -> Unit, info: (String) -> Unit, login: () -> Unit, plans: () -> Unit, busy: Boolean, google: (String, String) -> Unit) {
    Box(Modifier.fillMaxSize().background(Brush.radialGradient(listOf(Color(0xFF412035),Night),radius=850f,center=androidx.compose.ui.geometry.Offset(950f,180f)))) {
        Column(Modifier.fillMaxSize().padding(horizontal=24.dp,vertical=20.dp)) {
            Row(verticalAlignment=Alignment.CenterVertically) {
                Brand(); Spacer(Modifier.width(4.dp)); Text("CONEXIONES CON INTENCIÓN",Modifier.weight(1f),fontSize=7.sp,letterSpacing=1.sp,color=Coral,fontWeight=FontWeight.Bold,maxLines=1)
            }
            Spacer(Modifier.height(64.dp))
            Text("Encuentra a\nalguien que valga\nla pena.",style=MaterialTheme.typography.headlineLarge)
            Spacer(Modifier.height(16.dp))
            Text("Menos juego. Más conversaciones que sí\nquieres continuar.",color=Muted,style=MaterialTheme.typography.bodyMedium)
            Spacer(Modifier.weight(1f))
            PrimaryButton("Crear cuenta",create,mark=Mark.BACK)
            Spacer(Modifier.height(10.dp))
            OutlineAction("Iniciar sesión",login,Modifier.fillMaxWidth())
            Row(Modifier.padding(vertical=18.dp),verticalAlignment=Alignment.CenterVertically) {
                HorizontalDivider(Modifier.weight(1f),color=Line); Text("o continúa con",Modifier.padding(horizontal=12.dp),fontSize=9.sp,color=Faint); HorizontalDivider(Modifier.weight(1f),color=Line)
            }
            Row(horizontalArrangement=Arrangement.spacedBy(10.dp)) {
                GoogleLoginButton(!busy, google, Modifier.weight(1f))
                OutlineAction("Apple",{ info("El acceso con Apple aún no está disponible en esta vista de prueba.") },Modifier.weight(1f))
            }
            Row(Modifier.align(Alignment.CenterHorizontally),horizontalArrangement=Arrangement.spacedBy(12.dp)) {
                TextButton(explore) { Text("Ver perfiles",fontSize=10.sp,color=Muted) }
                TextButton(plans) { Text("Ver planes",fontSize=10.sp,color=Gold) }
            }
            Text("Conectado al servidor",Modifier.align(Alignment.CenterHorizontally),fontSize=8.sp,color=Faint)
            Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.Center) {
                TextButton({info("Los términos de uso y la política de privacidad deben publicarse antes de habilitar cuentas reales.")}) { Text("Términos y Privacidad",fontSize=8.sp,color=Faint) }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun OnboardingScreen(initial: OnboardingProfile, busy: Boolean, back: () -> Unit, save: (OnboardingProfile) -> Unit) {
    var step by rememberSaveable { mutableIntStateOf(0) }
    var profile by rememberSaveable(stateSaver=draftSaver) { mutableStateOf(initial) }
    var extraInterest by rememberSaveable { mutableStateOf("") }
    var showInterest by rememberSaveable { mutableStateOf(false) }
    val labels=listOf("EMPECEMOS","TU IDENTIDAD","UN POCO SOBRE TI","TU VIBRA","TU BÚSQUEDA","ÚLTIMO PASO")
    val titles=listOf("¿Cómo prefieres\nregistrarte?","¿Cómo te llamas?","Cuéntanos sobre ti","Cuéntanos algo que te\nhaga único","Conoce nuevas\npersonas.","Ya casi terminas")
    val subtitles=listOf("Solo usaremos este dato para darte acceso y\nmantener tu cuenta segura.","Así te verán los demás. Usa el nombre que te\nrepresenta.","","","Dale una oportunidad a una nueva conexión.","Ponle cara a tu perfil para empezar a conectar.")
    androidx.activity.compose.BackHandler { if(step>0) step-- else back() }
    Column(Modifier.fillMaxSize().imePadding().padding(horizontal=24.dp)) {
        Row(Modifier.fillMaxWidth().padding(top=8.dp),verticalAlignment=Alignment.CenterVertically) {
            TextButton({if(step>0) step-- else back()},contentPadding=PaddingValues(0.dp)) { Symbol(Mark.BACK,Muted,14.dp); Text(" Atrás",color=Muted,fontSize=11.sp) }
            Spacer(Modifier.weight(1f)); Text("Paso ${step+1} de 6",fontSize=9.sp,color=Muted)
        }
        Row(Modifier.padding(top=4.dp,bottom=30.dp),horizontalArrangement=Arrangement.spacedBy(6.dp)) {
            repeat(6) { index -> Box(Modifier.weight(1f).height(3.dp).background(if(index<=step) Coral else Line,RoundedCornerShape(3.dp))) }
        }
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()),verticalArrangement=Arrangement.spacedBy(14.dp)) {
            Eyebrow(labels[step]); Text(titles[step],style=MaterialTheme.typography.headlineMedium)
            if(subtitles[step].isNotBlank()) Text(subtitles[step],color=Muted,style=MaterialTheme.typography.bodyMedium)
            Spacer(Modifier.height(4.dp))
            when(step) {
                0 -> {
                    Row(Modifier.fillMaxWidth().background(Panel,RoundedCornerShape(12.dp)).padding(4.dp)) {
                        listOf("Correo").forEachIndexed { i,label ->
                            Box(Modifier.weight(1f).background(if(profile.phoneRegistration==(i==1)) Field else Color.Transparent,RoundedCornerShape(10.dp)).clickable { profile=profile.copy(phoneRegistration=i==1,contact="") }.padding(vertical=12.dp),contentAlignment=Alignment.Center) {
                                Text(label,fontSize=11.sp,fontWeight=FontWeight.SemiBold,color=if(profile.phoneRegistration==(i==1)) Color.White else Muted)
                            }
                        }
                    }
                    OnboardField(if(profile.phoneRegistration) "Tu teléfono" else "Tu correo",profile.contact,{profile=profile.copy(contact=it)},if(profile.phoneRegistration) "+51 999 999 999" else "tu@correo.com",keyboardType=if(profile.phoneRegistration) KeyboardType.Phone else KeyboardType.Email,mark=if(profile.phoneRegistration) Mark.PHONE else Mark.MAIL)
                    Row(Modifier.padding(top=12.dp),horizontalArrangement=Arrangement.spacedBy(8.dp)) { Symbol(Mark.SHIELD,Faint,16.dp); Text("Tus datos nunca se muestran en tu perfil.",color=Faint,fontSize=10.sp) }
                }
                1 -> {
                    OnboardField("Nombre",profile.firstName,{if(it.length<=100) profile=profile.copy(firstName=it)},"Tu nombre")
                    OnboardField("Apellido",profile.lastName,{if(it.length<=100) profile=profile.copy(lastName=it)},"Tu apellido")
                    var departmentExpanded by rememberSaveable { mutableStateOf(false) }
                    ExposedDropdownMenuBox(expanded=departmentExpanded,onExpandedChange={departmentExpanded=it}) {
                        OutlinedTextField(
                            value=profile.city,
                            onValueChange={},
                            readOnly=true,
                            label={Text("Departamento")},
                            placeholder={Text("Elige tu departamento")},
                            trailingIcon={ExposedDropdownMenuDefaults.TrailingIcon(expanded=departmentExpanded)},
                            modifier=Modifier.menuAnchor().fillMaxWidth(),
                            singleLine=true,
                        )
                        ExposedDropdownMenu(expanded=departmentExpanded,onDismissRequest={departmentExpanded=false}) {
                            PERU_DEPARTMENTS.forEach { department ->
                                DropdownMenuItem(text={Text(department)},onClick={profile=profile.copy(city=department);departmentExpanded=false})
                            }
                        }
                    }
                    Text("La usaremos para mostrar una distancia aproximada entre ciudades. No pedimos tu ubicación exacta.",color=Faint,fontSize=10.sp)
                }
                2 -> {
                    OnboardField("Fecha de nacimiento",profile.birthDate,{ value ->
                        val age=runCatching { java.time.Period.between(java.time.LocalDate.parse(value),java.time.LocalDate.now(java.time.ZoneOffset.UTC)).years }.getOrDefault(0)
                        profile=profile.copy(birthDate=value,age=age)
                    },"AAAA-MM-DD")
                    Text("Tu edad",style=MaterialTheme.typography.labelMedium)
                    Row(verticalAlignment=Alignment.Bottom) { Text(profile.age.toString(),color=Coral,fontSize=48.sp,fontWeight=FontWeight.Bold); Text(" años",Modifier.padding(bottom=12.dp),color=Muted,fontSize=12.sp) }
                    Text("¿Cómo te identificas?",Modifier.padding(top=14.dp),style=MaterialTheme.typography.labelMedium)
                    val options=listOf("Mujer" to "mujer","Hombre" to "hombre","No binario" to "no_binario","Prefiero no decir" to "prefiero_no_decir")
                    options.chunked(2).forEach { row -> Row(horizontalArrangement=Arrangement.spacedBy(10.dp)) { row.forEach { (label,value) -> Tag(label,profile.gender==value,Modifier.weight(1f)) {profile=profile.copy(gender=value)} } } }
                    Text("Solo para mayores de 18 años. Puedes cambiar esta\ninformación más adelante.",Modifier.padding(top=16.dp),color=Faint,fontSize=10.sp)
                }
                3 -> {
                    OnboardField("Mi vibra",profile.biography,{if(it.length<=250) profile=profile.copy(biography=it)},"Domingos de mercado, cocinar para amigos y una playlist para cada momento...",maxLines=5)
                    Text("${profile.biography.length}/250",Modifier.align(Alignment.End),fontSize=9.sp,color=Faint)
                    Text("Elige al menos 2 intereses",style=MaterialTheme.typography.labelMedium)
                    FlowRow(horizontalArrangement=Arrangement.spacedBy(8.dp),verticalArrangement=Arrangement.spacedBy(8.dp)) {
                        (listOf("Café","Cine","Paseos","Música","Viajes","Mascotas","Cocina","Libros","Escapadas")+profile.interests).distinct().forEach { interest ->
                            Tag(interest,interest in profile.interests) { profile=profile.copy(interests=if(interest in profile.interests) profile.interests-interest else profile.interests+interest) }
                        }
                    }
                }
                4 -> {
                    Symbol(Mark.SPARK,Coral,48.dp)
                    Text("Descubre sin filtros",style=MaterialTheme.typography.titleLarge)
                    Text("Verás todos los perfiles adultos completos y activos, sin limitar por preferencias de edad, género o distancia.",color=Muted)
                    Text("Si ambos se dan Me interesa, se encenderá una chispa y podrán conversar.",color=Muted)
                }
                5 -> PhotoSection(profile.photos) {profile=profile.copy(photos=it)}
            }
            Spacer(Modifier.height(16.dp))
        }
        PrimaryButton(if(step==5) "Finalizar" else "Siguiente",{
            if(step<5) step++ else save(profile)
        },Modifier.padding(vertical=14.dp),enabled=!busy && ValidateOnboardingStep()(step,profile))
        if(step==5 && profile.photos.isEmpty()) TextButton({save(profile)},Modifier.align(Alignment.CenterHorizontally),enabled=!busy) { Text("Más tarde",color=Coral) }
    }
    if(showInterest) AlertDialog(onDismissRequest={showInterest=false},title={Text("Añadir interés")},text={OnboardField("Interés",extraInterest,{if(it.length<=50) extraInterest=it},"Algo que te guste")},confirmButton={TextButton({if(extraInterest.isNotBlank()) profile=profile.copy(interests=(profile.interests+extraInterest.trim()).distinct());extraInterest="";showInterest=false},enabled=extraInterest.isNotBlank()){Text("Añadir")}},dismissButton={TextButton({showInterest=false}){Text("Cancelar")}})
}

@Composable
fun OnboardField(label: String,value: String,change: (String)->Unit,hint: String="",modifier: Modifier=Modifier,maxLines: Int=1,keyboardType: KeyboardType=KeyboardType.Text,mark: Mark?=null) {
    Column(modifier.fillMaxWidth(),verticalArrangement=Arrangement.spacedBy(8.dp)) {
        Text(label,style=MaterialTheme.typography.labelMedium,color=Color(0xFFD7D3EE))
        BasicTextField(value,change,Modifier.fillMaxWidth().heightIn(min=if(maxLines>1) 110.dp else 48.dp).background(Field,RoundedCornerShape(12.dp)).padding(14.dp).semantics { contentDescription=label },
            textStyle=TextStyle(color=Color.White,fontFamily=Poppins,fontSize=12.sp,lineHeight=20.sp),cursorBrush=SolidColor(Coral),singleLine=maxLines==1,maxLines=maxLines,keyboardOptions=KeyboardOptions(keyboardType=keyboardType),
            decorationBox={inner -> Row(verticalAlignment=if(maxLines>1) Alignment.Top else Alignment.CenterVertically) {
                if(mark!=null) { Symbol(mark,Faint,18.dp); Spacer(Modifier.width(10.dp)) }
                Box { if(value.isEmpty()) Text(hint,color=Faint,fontSize=12.sp,lineHeight=20.sp); inner() }
            } })
    }
}

@Composable
fun PhotoSection(photos: List<String>,change: (List<String>)->Unit) {
    val context=LocalContext.current
    var cameraUri by rememberSaveable { mutableStateOf<String?>(null) }
    var error by remember { mutableStateOf<String?>(null) }
    val gallery=rememberLauncherForActivityResult(ActivityResultContracts.PickMultipleVisualMedia(6)) { uris ->
        uris.forEach { uri -> runCatching {context.contentResolver.takePersistableUriPermission(uri,Intent.FLAG_GRANT_READ_URI_PERMISSION)} }
        change((photos+uris.map(Uri::toString)).distinct().take(6))
    }
    val camera=rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { success -> if(success) cameraUri?.let {change((photos+it).take(6))} }
    Column(Modifier.fillMaxWidth(),horizontalAlignment=Alignment.CenterHorizontally,verticalArrangement=Arrangement.spacedBy(16.dp)) {
        Box(Modifier.size(150.dp).background(Coral.copy(alpha=.12f),CircleShape).border(1.dp,Coral.copy(alpha=.55f),CircleShape),contentAlignment=Alignment.Center) {
            if(photos.isNotEmpty()) Portrait(photos.first(),"Foto principal",Modifier.fillMaxSize().clip(CircleShape))
            else Column(horizontalAlignment=Alignment.CenterHorizontally,verticalArrangement=Arrangement.spacedBy(12.dp)) { Symbol(Mark.IMAGE,Coral,28.dp); Text("Añadir foto",fontSize=10.sp,color=Muted) }
        }
        Row(horizontalArrangement=Arrangement.spacedBy(8.dp)) {
            OutlineAction("Subir desde galería",{gallery.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))},Modifier.weight(1f),Mark.IMAGE)
            OutlineAction("Tomar una foto",{
                if(photos.size>=6) {error="Puedes añadir hasta seis fotos."} else runCatching {
                    val folder=File(context.filesDir,"photos").apply {mkdirs()}
                    val uri=FileProvider.getUriForFile(context,context.packageName+".files",File(folder,"photo_${System.nanoTime()}.jpg"))
                    cameraUri=uri.toString();camera.launch(uri)
                }.onFailure {error="No se pudo abrir la cámara de este dispositivo."}
            },Modifier.weight(1f),Mark.CAMERA)
        }
        Row(horizontalArrangement=Arrangement.spacedBy(6.dp)) {
            repeat(6) { index ->
                if(index<photos.size) Box { Portrait(photos[index],"Foto ${index+1}",Modifier.size(38.dp).clip(RoundedCornerShape(9.dp)).clickable {change(photos.filterIndexed {i,_ -> i!=index})}) }
                else Box(Modifier.size(38.dp).background(Panel,RoundedCornerShape(9.dp)).border(1.dp,Line,RoundedCornerShape(9.dp)),contentAlignment=Alignment.Center) {Text("${index+1}",fontSize=9.sp,color=Faint)}
            }
        }
        Text("La primera foto será tu imagen principal en Descubrir, Chispas y Chat.",fontSize=9.sp,color=Faint)
        if(photos.isNotEmpty()) Text("Toca una miniatura para quitarla.",fontSize=9.sp,color=Faint)
    }
    error?.let {text -> AlertDialog(onDismissRequest={error=null},text={Text(text)},confirmButton={TextButton({error=null}){Text("Entendido")}}) }
}
