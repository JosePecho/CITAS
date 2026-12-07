package pe.lumbre.data.local

import java.io.File
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.test.runTest
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import pe.lumbre.domain.model.OnboardingProfile

class LocalProfileRepositoryTest {
    @get:Rule val folder=TemporaryFolder()
    @Test fun `perfil fotos y preferencias sobreviven a recrear el repositorio`() = runTest {
        val file=File(folder.root,"perfil.properties")
        val repository=LocalProfileRepository(file)
        assertFalse(repository.observeProfile().first().completed)
        val profile=OnboardingProfile(contact="ana@example.com",firstName="Ana",lastName="Prueba",gender="mujer",interests=listOf("Café","Música"),photos=listOf("content://fotos/1"),completed=true)
        repository.saveProfile(profile)
        assertEquals(profile,LocalProfileRepository(file).observeProfile().first())
    }
}
