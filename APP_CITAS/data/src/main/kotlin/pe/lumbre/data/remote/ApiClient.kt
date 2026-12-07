package pe.lumbre.data.remote

import java.net.HttpURLConnection
import java.net.URI
import java.io.IOException
import org.json.JSONObject

class ApiClient(private val baseUrl: () -> String) {
    var token: String? = null
    fun photo(path: String): ByteArray {
        require(path.startsWith("/fotos/") && !path.contains(".."))
        val connection = URI(baseUrl().trimEnd('/') + "/api/v1" + path).toURL().openConnection() as HttpURLConnection
        try {
            connection.connectTimeout = 8_000
            connection.readTimeout = 15_000
            connection.instanceFollowRedirects = false
            connection.setRequestProperty("Authorization", "Bearer ${token ?: error("Inicia sesiÃ³n.")}")
            check(connection.responseCode == 200) { "Foto no disponible" }
            return connection.inputStream.use { it.readBytes() }
        } finally { connection.disconnect() }
    }
    fun messageImage(path: String): ByteArray {
        require(path.matches(Regex("/matches/[0-9]+/mensajes/[0-9]+/imagen")))
        val connection = URI(baseUrl().trimEnd('/') + "/api/v1" + path).toURL().openConnection() as HttpURLConnection
        try {
            connection.connectTimeout = 8_000
            connection.readTimeout = 20_000
            connection.setRequestProperty("Authorization", "Bearer ${token ?: error("Inicia sesión.")}")
            check(connection.responseCode == 200) { "No se pudo cargar la foto del chat." }
            return connection.inputStream.use { it.readBytes() }
        } finally { connection.disconnect() }
    }
    fun request(method: String, path: String, body: JSONObject? = null, authenticated: Boolean = true): String {
        val connection = URI(baseUrl().trimEnd('/') + "/api/v1" + path).toURL().openConnection() as HttpURLConnection
        try {
            connection.requestMethod = method
            connection.connectTimeout = 8_000
            connection.readTimeout = 15_000
            connection.setRequestProperty("Accept", "application/json")
            if (authenticated) connection.setRequestProperty("Authorization", "Bearer ${token ?: error("Inicia sesiÃ³n para consultar el servidor.")}")
            if (body != null) {
                connection.doOutput = true
                connection.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                connection.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            }
            val status = connection.responseCode
            val payload = (if (status in 200..299) connection.inputStream else connection.errorStream)
                ?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
            if (status !in 200..299) {
                val detail = runCatching { JSONObject(payload).optString("detail") }.getOrDefault("")
                val message = when {
                    status >= 500 -> "El servidor no pudo completar la operaciÃ³n."
                    detail.startsWith("[") -> "Revisa los datos ingresados."
                    detail.isNotBlank() -> detail
                    else -> "No se pudo completar la solicitud ($status)."
                }
                throw ApiException(status, message)
            }
            return payload
        } catch (error: IOException) {
            throw IOException("No se pudo conectar al backend. Revisa la direcciÃ³n y la conexiÃ³n del celular.", error)
        } finally {
            connection.disconnect()
        }
    }
}

class ApiException(val status: Int, message: String) : Exception(message)

