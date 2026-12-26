package com.sakhie.mother.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.CheckCircle
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.sakhie.mother.core.LocalizedStrings
import com.sakhie.mother.data.model.SupportedLanguage
import com.sakhie.mother.ui.theme.SageGreen
import com.sakhie.mother.ui.theme.SageSoft
import com.sakhie.mother.ui.theme.WarmBorder
import com.sakhie.mother.ui.theme.WarmMuted
import com.sakhie.mother.ui.theme.WarmSurface

@Composable
fun LanguageScreen(
    selectedLanguage: SupportedLanguage,
    strings: LocalizedStrings,
    onSelectLanguage: (SupportedLanguage) -> Unit
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = 24.dp, vertical = 22.dp)
    ) {
        Text(text = strings.languageTitle, style = MaterialTheme.typography.headlineMedium)
        Spacer(modifier = Modifier.height(8.dp))
        Text(text = strings.languageSubtitle, style = MaterialTheme.typography.bodyLarge, color = WarmMuted)
        Spacer(modifier = Modifier.height(26.dp))

        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            SupportedLanguage.entries.forEach { lang ->
                val isSelected = lang == selectedLanguage
                Card(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clickable { onSelectLanguage(lang) },
                    shape = RoundedCornerShape(22.dp),
                    colors = CardDefaults.cardColors(
                        containerColor = if (isSelected) SageSoft else WarmSurface
                    ),
                    border = BorderStroke(
                        width = if (isSelected) 2.5.dp else 1.dp,
                        color = if (isSelected) SageGreen else WarmBorder
                    )
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 24.dp, vertical = 24.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Column {
                            Text(
                                text = lang.nativeLabel,
                                style = MaterialTheme.typography.headlineMedium
                            )
                            Text(
                                text = lang.englishLabel,
                                style = MaterialTheme.typography.bodyLarge,
                                color = WarmMuted
                            )
                        }
                        if (isSelected) {
                            Icon(
                                imageVector = Icons.Rounded.CheckCircle,
                                contentDescription = strings.selectedBadge,
                                tint = SageGreen,
                                modifier = Modifier.size(36.dp)
                            )
                        }
                    }
                }
            }
        }
    }
}
