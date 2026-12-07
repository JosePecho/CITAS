package pe.lumbre.citas.presentation

import android.graphics.BitmapFactory
import android.net.Uri
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.*
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.*
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.*
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

enum class Mark { SPARK, PIN, BOOKMARK, CHAT, PERSON, SETTINGS, FILTER, SEARCH, BACK, NEXT, MAIL, PHONE, SHIELD, CAMERA, IMAGE, LOCK, CHECK, HEART, PLUS, SEND }

@Composable
fun Symbol(mark: Mark, color: Color = Muted, size: Dp = 20.dp, description: String? = null) {
    Canvas(Modifier.size(size).semantics { if (description != null) contentDescription = description }) {
        val k = this.size.width / 24f
        fun line(a: Float, b: Float, c: Float, d: Float) = drawLine(color, Offset(a*k,b*k),Offset(c*k,d*k),1.6f*k,StrokeCap.Round)
        fun path(vararg points: Float, closed: Boolean = false, fill: Boolean = false) {
            val p = Path().apply { moveTo(points[0]*k,points[1]*k); for(i in 2 until points.size step 2) lineTo(points[i]*k,points[i+1]*k); if(closed) close() }
            drawPath(p,color,style = if(fill) androidx.compose.ui.graphics.drawscope.Fill else Stroke(1.5f*k,cap=StrokeCap.Round,join=StrokeJoin.Round))
        }
        when(mark) {
            Mark.SPARK -> { path(11f,2f,13f,8f,19f,10f,13f,12f,11f,18f,9f,12f,3f,10f,9f,8f,closed=true,fill=true); path(19f,14f,20f,17f,23f,18f,20f,19f,19f,22f,18f,19f,15f,18f,18f,17f,closed=true,fill=true) }
            Mark.PIN -> { drawCircle(color,5.8f*k,Offset(12*k,9*k),style=Stroke(1.5f*k)); drawCircle(color,2*k,Offset(12*k,9*k),style=Stroke(1.5f*k)); path(7f,13f,12f,21f,17f,13f) }
            Mark.BOOKMARK -> path(6f,3f,18f,3f,18f,21f,12f,17f,6f,21f,closed=true)
            Mark.CHAT -> path(4f,4f,20f,4f,20f,17f,10f,17f,4f,21f,closed=true)
            Mark.PERSON -> { drawCircle(color,4*k,Offset(12*k,7*k),style=Stroke(1.5f*k)); drawArc(color,180f,180f,false,Offset(4*k,13*k),androidx.compose.ui.geometry.Size(16*k,15*k),style=Stroke(1.5f*k)) }
            Mark.SEARCH -> { drawCircle(color,6.5f*k,Offset(10*k,10*k),style=Stroke(1.5f*k)); line(15f,15f,21f,21f) }
            Mark.SETTINGS -> { drawCircle(color,7.5f*k,Offset(12*k,12*k),style=Stroke(1.5f*k)); drawCircle(color,2.6f*k,Offset(12*k,12*k),style=Stroke(1.5f*k)); for(i in 0..7) { val a=i*Math.PI/4; line((12+7*kotlin.math.cos(a)).toFloat(),(12+7*kotlin.math.sin(a)).toFloat(),(12+10*kotlin.math.cos(a)).toFloat(),(12+10*kotlin.math.sin(a)).toFloat()) } }
            Mark.FILTER -> { line(4f,6f,20f,6f); line(7f,12f,17f,12f); line(10f,18f,14f,18f) }
            Mark.BACK -> { path(13f,5f,6f,12f,13f,19f); line(6f,12f,21f,12f) }
            Mark.NEXT -> { path(9f,5f,16f,12f,9f,19f); line(3f,12f,16f,12f) }
            Mark.MAIL -> { path(3f,5f,21f,5f,21f,19f,3f,19f,closed=true); path(3f,6f,12f,13f,21f,6f) }
            Mark.PHONE -> { path(7f,2f,17f,2f,17f,22f,7f,22f,closed=true); line(10f,18f,14f,18f) }
            Mark.SHIELD -> { path(12f,2f,20f,6f,19f,15f,12f,22f,5f,15f,4f,6f,closed=true); path(8f,11f,11f,14f,16f,8f) }
            Mark.CAMERA -> { path(3f,7f,8f,7f,10f,4f,15f,4f,17f,7f,21f,7f,21f,20f,3f,20f,closed=true); drawCircle(color,4*k,Offset(12*k,13*k),style=Stroke(1.5f*k)) }
            Mark.IMAGE -> { path(3f,3f,21f,3f,21f,21f,3f,21f,closed=true); path(4f,17f,9f,11f,14f,16f,17f,12f,21f,17f); drawCircle(color,1.6f*k,Offset(15*k,7*k)) }
            Mark.LOCK -> { path(5f,10f,19f,10f,19f,21f,5f,21f,closed=true); drawArc(color,180f,180f,false,Offset(8*k,2*k),androidx.compose.ui.geometry.Size(8*k,15*k),style=Stroke(1.5f*k)); line(12f,14f,12f,17f) }
            Mark.CHECK -> path(5f,12f,10f,17f,20f,6f)
            Mark.HEART -> { val p=Path().apply { moveTo(12*k,21*k); cubicTo(1*k,13*k,1*k,3*k,7*k,3*k); cubicTo(10*k,3*k,12*k,6*k,12*k,6*k); cubicTo(12*k,6*k,15*k,3*k,18*k,3*k); cubicTo(25*k,3*k,23*k,14*k,12*k,21*k) }; drawPath(p,color) }
            Mark.PLUS -> { line(12f,5f,12f,19f); line(5f,12f,19f,12f) }
            Mark.SEND -> { path(3f,4f,21f,12f,3f,20f,6f,12f,3f,4f,closed=true); line(6f,12f,21f,12f) }
        }
    }
}
@Composable fun Brand(compact: Boolean = false) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Box(Modifier.size(if(compact) 30.dp else 36.dp).background(Coral.copy(alpha=.12f),RoundedCornerShape(10.dp)).border(1.dp,Coral.copy(alpha=.35f),RoundedCornerShape(10.dp)),contentAlignment=Alignment.Center) { Symbol(Mark.SPARK,Coral,22.dp) }
        Text("lumbre",fontFamily=Poppins,fontWeight=FontWeight.Bold,fontSize=if(compact) 22.sp else 27.sp,letterSpacing=(-1).sp)
    }
}
@Composable fun Eyebrow(text: String, modifier: Modifier = Modifier, color: Color = Coral) {
    Text(text.uppercase(),modifier,color=color,fontSize=9.sp,fontFamily=Poppins,fontWeight=FontWeight.Bold,letterSpacing=1.5.sp)
}
@Composable fun PrimaryButton(text: String, onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true, mark: Mark? = Mark.NEXT) {
    Button(onClick,modifier.fillMaxWidth().heightIn(min=48.dp),enabled=enabled,shape=RoundedCornerShape(12.dp),colors=ButtonDefaults.buttonColors(containerColor=Coral,disabledContainerColor=Color(0xFF6B2943),disabledContentColor=Muted.copy(alpha=.4f))) {
        if(mark==Mark.SPARK) { Symbol(mark,Color.White,18.dp); Spacer(Modifier.width(8.dp)) }
        Text(text,fontWeight=FontWeight.SemiBold)
        if(mark!=null && mark!=Mark.SPARK) { Spacer(Modifier.width(12.dp)); Symbol(mark,Color.White,16.dp) }
    }
}
@Composable fun OutlineAction(text: String, onClick: () -> Unit, modifier: Modifier = Modifier, mark: Mark? = null) {
    OutlinedButton(onClick,modifier.heightIn(min=44.dp),shape=RoundedCornerShape(12.dp),border=BorderStroke(1.dp,Line),contentPadding=PaddingValues(horizontal=12.dp)) {
        if(mark!=null) { Symbol(mark,Color.White,16.dp); Spacer(Modifier.width(8.dp)) }; Text(text,color=Color.White,fontSize=11.sp)
    }
}
@Composable fun Tag(text: String, selected: Boolean = false, modifier: Modifier = Modifier, onClick: (() -> Unit)? = null) {
    Surface(modifier.then(if(onClick!=null) Modifier.clickable(onClick=onClick) else Modifier),shape=RoundedCornerShape(10.dp),color=if(selected) Coral.copy(alpha=.12f) else Panel,border=BorderStroke(1.dp,if(selected) Coral else Line)) {
        Text(text,Modifier.padding(horizontal=14.dp,vertical=10.dp),fontSize=11.sp,color=if(selected) Color.White else Muted,textAlign=androidx.compose.ui.text.style.TextAlign.Center)
    }
}
@Composable fun Portrait(uri: String?, name: String, modifier: Modifier = Modifier) {
    val context=LocalContext.current
    val bitmap by produceState<ImageBitmap?>(null,uri) {
        value = null
        value=if(uri==null) null else withContext(Dispatchers.IO) {
            runCatching {
                if (uri.startsWith("/fotos/")) {
                    val bytes = (context.applicationContext as pe.lumbre.citas.LumbreApplication).container.photo(uri)
                    return@runCatching BitmapFactory.decodeByteArray(bytes, 0, bytes.size)?.asImageBitmap()
                }
                val parsed=Uri.parse(uri)
                val bounds=BitmapFactory.Options().apply { inJustDecodeBounds=true }
                context.contentResolver.openInputStream(parsed)?.use { BitmapFactory.decodeStream(it,null,bounds) }
                val options=BitmapFactory.Options().apply { inSampleSize=(maxOf(bounds.outWidth,bounds.outHeight)/640).coerceAtLeast(1) }
                context.contentResolver.openInputStream(parsed)?.use { BitmapFactory.decodeStream(it,null,options)?.asImageBitmap() }
            }.getOrNull()
        }
    }
    Box(modifier.background(Brush.linearGradient(listOf(Field,Color(0xFF41263D)))),contentAlignment=Alignment.Center) {
        if(bitmap!=null) Image(bitmap!!,name,Modifier.fillMaxSize(),contentScale=ContentScale.Crop)
        else Symbol(Mark.PERSON,Muted.copy(alpha=.6f),36.dp)
    }
}
@Composable fun ChatPhoto(path: String, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val bitmap by produceState<ImageBitmap?>(null, path) {
        value = withContext(Dispatchers.IO) {
            runCatching {
                val bytes = (context.applicationContext as pe.lumbre.citas.LumbreApplication).container.messageImage(path)
                BitmapFactory.decodeByteArray(bytes, 0, bytes.size)?.asImageBitmap()
            }.getOrNull()
        }
    }
    if (bitmap != null) Image(bitmap!!, "Foto enviada en el chat", modifier, contentScale=ContentScale.Fit)
    else Box(modifier.heightIn(min=80.dp).background(Panel,RoundedCornerShape(12.dp)),contentAlignment=Alignment.Center) {
        CircularProgressIndicator(color=Coral,modifier=Modifier.size(22.dp),strokeWidth=2.dp)
    }
}
@Composable fun SmallIconButton(mark: Mark, label: String, onClick: () -> Unit) {
    IconButton(onClick,Modifier.size(44.dp).background(Panel,RoundedCornerShape(12.dp)).border(1.dp,Line,RoundedCornerShape(12.dp))) { Symbol(mark,Muted,19.dp,label) }
}

@Composable private fun RoundThumb() {
    Box(Modifier.size(19.dp).background(Coral,CircleShape).border(2.dp,Color.White,CircleShape))
}
@OptIn(ExperimentalMaterial3Api::class)
@Composable fun PrototypeSlider(value: Float,change: (Float)->Unit,range: ClosedFloatingPointRange<Float>,modifier: Modifier=Modifier,steps: Int=0) {
    Slider(value=value,onValueChange=change,valueRange=range,steps=steps,modifier=modifier.fillMaxWidth().height(36.dp),
        thumb={RoundThumb()},track={
            Canvas(Modifier.fillMaxWidth().height(3.dp)) {
                val fraction=((value-range.start)/(range.endInclusive-range.start)).coerceIn(0f,1f)
                drawLine(Line,Offset(0f,size.height/2),Offset(size.width,size.height/2),size.height,StrokeCap.Round)
                drawLine(Coral,Offset(0f,size.height/2),Offset(size.width*fraction,size.height/2),size.height,StrokeCap.Round)
            }
        })
}
@OptIn(ExperimentalMaterial3Api::class)
@Composable fun PrototypeRangeSlider(value: ClosedFloatingPointRange<Float>,change: (ClosedFloatingPointRange<Float>)->Unit,range: ClosedFloatingPointRange<Float>,steps: Int=0) {
    RangeSlider(value=value,onValueChange=change,valueRange=range,steps=steps,modifier=Modifier.fillMaxWidth().height(36.dp),startThumb={RoundThumb()},endThumb={RoundThumb()},track={
        Canvas(Modifier.fillMaxWidth().height(3.dp)) {
            val start=(value.start-range.start)/(range.endInclusive-range.start)
            val end=(value.endInclusive-range.start)/(range.endInclusive-range.start)
            drawLine(Line,Offset(0f,size.height/2),Offset(size.width,size.height/2),size.height,StrokeCap.Round)
            drawLine(Coral,Offset(size.width*start,size.height/2),Offset(size.width*end,size.height/2),size.height,StrokeCap.Round)
        }
    })
}
