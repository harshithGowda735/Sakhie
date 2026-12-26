package com.sakhie.mother.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

val WarmIvory = Color(0xFFFAF6F0)
val WarmSurface = Color(0xFFFFFDF9)
val WarmBorder = Color(0xFFE7DCD0)
val DeepEspresso = Color(0xFF2B1F1A)
val WarmMuted = Color(0xFF6B584E)
val Terracotta = Color(0xFFC25A3C)
val TerracottaSoft = Color(0xFFF6E3DC)
val ListeningBlue = Color(0xFF2E6E8E)
val ListeningSoft = Color(0xFFE1F0F6)
val SageGreen = Color(0xFF4C7A63)
val SageSoft = Color(0xFFE4F0EA)
val ErrorRose = Color(0xFFB33A3A)
val ErrorSoft = Color(0xFFFAE6E6)

private val SakhieLightColors = lightColorScheme(
    primary = Terracotta,
    onPrimary = Color.White,
    primaryContainer = TerracottaSoft,
    onPrimaryContainer = DeepEspresso,
    secondary = SageGreen,
    onSecondary = Color.White,
    secondaryContainer = SageSoft,
    onSecondaryContainer = DeepEspresso,
    background = WarmIvory,
    onBackground = DeepEspresso,
    surface = WarmSurface,
    onSurface = DeepEspresso,
    surfaceVariant = WarmIvory,
    onSurfaceVariant = WarmMuted,
    error = ErrorRose,
    errorContainer = ErrorSoft,
    onErrorContainer = DeepEspresso,
    outline = WarmBorder
)

private val SakhieTypography = Typography(
    headlineLarge = TextStyle(
        fontSize = 32.sp,
        lineHeight = 40.sp,
        fontWeight = FontWeight.Bold,
        color = DeepEspresso
    ),
    headlineMedium = TextStyle(
        fontSize = 26.sp,
        lineHeight = 34.sp,
        fontWeight = FontWeight.Bold,
        color = DeepEspresso
    ),
    titleLarge = TextStyle(
        fontSize = 22.sp,
        lineHeight = 30.sp,
        fontWeight = FontWeight.SemiBold,
        color = DeepEspresso
    ),
    titleMedium = TextStyle(
        fontSize = 19.sp,
        lineHeight = 26.sp,
        fontWeight = FontWeight.SemiBold,
        color = DeepEspresso
    ),
    bodyLarge = TextStyle(
        fontSize = 18.sp,
        lineHeight = 26.sp,
        fontWeight = FontWeight.Normal,
        color = DeepEspresso
    ),
    labelLarge = TextStyle(
        fontSize = 17.sp,
        lineHeight = 22.sp,
        fontWeight = FontWeight.SemiBold
    )
)

@Composable
fun SakhieTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = SakhieLightColors,
        typography = SakhieTypography,
        content = content
    )
}
