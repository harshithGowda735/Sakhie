package com.sakhie.mother.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.PlayArrow
import androidx.compose.material.icons.rounded.Refresh
import androidx.compose.material.icons.rounded.Replay
import androidx.compose.material.icons.rounded.Stop
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.sakhie.mother.core.LocalizedStrings
import com.sakhie.mother.data.model.FamilyMessageItem
import com.sakhie.mother.ui.theme.DeepEspresso
import com.sakhie.mother.ui.theme.ErrorSoft
import com.sakhie.mother.ui.theme.SageGreen
import com.sakhie.mother.ui.theme.SageSoft
import com.sakhie.mother.ui.theme.Terracotta
import com.sakhie.mother.ui.theme.TerracottaSoft
import com.sakhie.mother.ui.theme.WarmBorder
import com.sakhie.mother.ui.theme.WarmMuted
import com.sakhie.mother.ui.theme.WarmSurface
import com.sakhie.mother.ui.viewmodel.MainUiState
import kotlin.math.roundToInt

@Composable
fun MessagesScreen(
    state: MainUiState,
    strings: LocalizedStrings,
    onRefresh: () -> Unit,
    onPlayMessage: (FamilyMessageItem) -> Unit
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = 20.dp, vertical = 18.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            Text(
                text = strings.messagesTitle,
                style = MaterialTheme.typography.headlineMedium,
                modifier = Modifier.weight(1f)
            )
            OutlinedButton(
                onClick = onRefresh,
                shape = RoundedCornerShape(14.dp),
                modifier = Modifier.height(50.dp)
            ) {
                Icon(Icons.Rounded.Refresh, contentDescription = null)
                Spacer(modifier = Modifier.width(6.dp))
                Text(strings.messagesRefresh, fontSize = 16.sp)
            }
        }

        Spacer(modifier = Modifier.height(16.dp))

        if (state.messagesError != null) {
            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(18.dp),
                colors = CardDefaults.cardColors(containerColor = ErrorSoft)
            ) {
                Text(
                    text = state.messagesError,
                    style = MaterialTheme.typography.bodyLarge,
                    modifier = Modifier.padding(16.dp)
                )
            }
            Spacer(modifier = Modifier.height(12.dp))
        }

        when {
            state.isLoadingMessages && state.messages.isEmpty() -> {
                Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        CircularProgressIndicator(color = Terracotta, modifier = Modifier.size(48.dp))
                        Spacer(modifier = Modifier.height(14.dp))
                        Text(strings.loadingMessages, style = MaterialTheme.typography.titleMedium)
                    }
                }
            }
            state.messages.isEmpty() -> {
                Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                    Text(
                        text = strings.messagesEmpty,
                        style = MaterialTheme.typography.titleLarge,
                        color = WarmMuted,
                        textAlign = TextAlign.Center
                    )
                }
            }
            else -> {
                LazyColumn(
                    verticalArrangement = Arrangement.spacedBy(14.dp),
                    modifier = Modifier.fillMaxSize()
                ) {
                    items(state.messages, key = { it.id }) { item ->
                        MessageCard(
                            item = item,
                            isDownloading = state.downloadingMessageId == item.id,
                            isPlaying = state.playingMessageId == item.id,
                            strings = strings,
                            onPlayClick = { onPlayMessage(item) }
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun MessageCard(
    item: FamilyMessageItem,
    isDownloading: Boolean,
    isPlaying: Boolean,
    strings: LocalizedStrings,
    onPlayClick: () -> Unit
) {
    val badgeBg = if (item.isPlayed) SageSoft else TerracottaSoft
    val badgeText = if (item.isPlayed) SageGreen else Terracotta
    val badgeLabel = if (item.isPlayed) strings.statusPlayed else strings.statusNew

    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(22.dp),
        colors = CardDefaults.cardColors(containerColor = WarmSurface),
        border = BorderStroke(
            width = if (item.isPlayed) 1.dp else 2.dp,
            color = if (item.isPlayed) WarmBorder else Terracotta
        )
    ) {
        Column(modifier = Modifier.padding(20.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Box(
                    modifier = Modifier
                        .background(badgeBg, RoundedCornerShape(10.dp))
                        .padding(horizontal = 12.dp, vertical = 6.dp)
                ) {
                    Text(
                        text = badgeLabel,
                        color = badgeText,
                        fontWeight = FontWeight.Bold,
                        fontSize = 15.sp
                    )
                }
                item.durationSeconds?.let { sec ->
                    Text(
                        text = "${sec.roundToInt().coerceAtLeast(1)} ${strings.secondsUnit}",
                        style = MaterialTheme.typography.titleMedium,
                        color = WarmMuted
                    )
                }
            }

            Spacer(modifier = Modifier.height(14.dp))

            val btnColor = when {
                isPlaying -> DeepEspresso
                item.isPlayed -> SageGreen
                else -> Terracotta
            }
            val btnIcon = when {
                isPlaying -> Icons.Rounded.Stop
                item.isPlayed -> Icons.Rounded.Replay
                else -> Icons.Rounded.PlayArrow
            }
            val btnLabel = when {
                isDownloading -> strings.downloadingAudio
                isPlaying -> strings.actionStop
                item.isPlayed -> strings.actionReplay
                else -> strings.actionPlay
            }

            Button(
                onClick = onPlayClick,
                enabled = !isDownloading,
                colors = ButtonDefaults.buttonColors(containerColor = btnColor),
                shape = RoundedCornerShape(18.dp),
                modifier = Modifier
                    .fillMaxWidth()
                    .height(64.dp)
            ) {
                if (isDownloading) {
                    CircularProgressIndicator(
                        color = Color.White,
                        strokeWidth = 3.dp,
                        modifier = Modifier.size(26.dp)
                    )
                } else {
                    Icon(btnIcon, contentDescription = null, modifier = Modifier.size(30.dp), tint = Color.White)
                }
                Spacer(modifier = Modifier.width(10.dp))
                Text(btnLabel, fontSize = 21.sp, fontWeight = FontWeight.Bold, color = Color.White)
            }
        }
    }
}
