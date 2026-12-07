package pe.lumbre.domain.usecase

import org.junit.Assert.*
import org.junit.Test
import pe.lumbre.domain.model.OnboardingProfile

class OnboardingValidationTest {
    private val validate=ValidateOnboardingStep()
    @Test fun `correo telefono identidad e intereses se validan por paso`() {
        val profile=OnboardingProfile(contact="persona@example.com",firstName="Ana",lastName="Prueba",gender="mujer",interests=listOf("Café","Cine"),birthDate="2000-01-01")
        assertTrue((0..5).all{validate(it,profile)})
        assertFalse(validate(0,profile.copy(contact="incorrecto")))
        assertTrue(validate(0,profile.copy(phoneRegistration=true,contact="+51 999 999 999")))
        assertFalse(validate(1,profile.copy(firstName="   ")))
        assertFalse(validate(2,profile.copy(birthDate=java.time.LocalDate.now().minusYears(17).toString())))
        assertFalse(validate(2,profile.copy(birthDate="")))
        assertFalse(validate(2,profile.copy(gender="")))
        assertFalse(validate(3,profile.copy(interests=listOf("Café","Café"))))
        assertFalse(validate(3,profile.copy(biography="x".repeat(251))))
    }
    @Test fun `rangos ordenados y seis fotos como maximo`() {
        val profile=OnboardingProfile()
        assertFalse(validate(4,profile.copy(minimumAge=40,maximumAge=30)))
        assertFalse(validate(4,profile.copy(minimumAge=17)))
        assertTrue(validate(4,profile.copy(preference="no_binario")))
        assertTrue(validate(5,profile.copy(photos=List(6){"foto-$it"})))
        assertFalse(validate(5,profile.copy(photos=List(7){"foto-$it"})))
    }
}
