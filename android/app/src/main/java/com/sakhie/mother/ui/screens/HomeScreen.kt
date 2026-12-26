package com.sakhie.mother.ui.screens

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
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
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.VolumeUp
import androidx.compose.material.icons.rounded.GraphicEq
import androidx.compose.material.icons.rounded.Mail
import androidx.compose.material.icons.rounded.Mic
import androidx.compose.material.icons.rounded.Stop
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.sakhie.mother.core.EmergencyStrings
import com.sakhie.mother.core.LocalizedStrings
import com.sakhie.mother.core.MusicStrings
import com.sakhie.mother.core.TravelStrings
import com.sakhie.mother.core.emergencyStringsFor
import com.sakhie.mother.data.model.SupportedLanguage
import com.sakhie.mother.data.model.VoiceStatus
import com.sakhie.mother.music.MusicPlaybackState
import com.sakhie.mother.ui.components.EmergencyAssistCard
import com.sakhie.mother.ui.components.MusicPlayerCard
import com.sakhie.mother.ui.components.TravelActionCard
import com.sakhie.mother.ui.components.TravelCardState
import com.sakhie.mother.ui.components.TrustedContactUi
import com.sakhie.mother.ui.theme.DeepEspresso
import com.sakhie.mother.ui.theme.ErrorSoft
import com.sakhie.mother.ui.theme.ListeningBlue
import com.sakhie.mother.ui.theme.SageGreen
import com.sakhie.mother.ui.theme.SageSoft
import com.sakhie.mother.ui.theme.Terracotta
import com.sakhie.mother.ui.theme.TerracottaSoft
import com.sakhie.mother.ui.theme.WarmBorder
import com.sakhie.mother.ui.theme.WarmMuted
import com.sakhie.mother.ui.theme.WarmSurface
import com.sakhie.mother.ui.viewmodel.MainUiState

@Composable
fun HomeScreen(
    state: MainUiState,
    strings: LocalizedStrings,
    onTalkClick: () -> Unit,
    onStopPlayback: () -> Unit,
    onOpenMessages: () -> Unit,
    onRequestPermission: () -> Unit,
    musicPlayback: MusicPlaybackState = MusicPlaybackState(),
    musicStrings: MusicStrings = MusicStrings.forLanguage(SupportedLanguage.KANNADA),
    onMusicTogglePlayPause: () -> Unit = {},
    onMusicPrevious: () -> Unit = {},
    onMusicNext: () -> Unit = {},
    onMusicStop: () -> Unit = {},
    travelState: TravelCardState? = null,
    travelStrings: TravelStrings = TravelStrings.forLanguage(SupportedLanguage.ENGLISH),
    onTravelConfirm: () -> Unit = {},
    onTravelReject: () -> Unit = {},
    onTravelCancel: () -> Unit = {},
    emergencyContacts: List<TrustedContactUi> = emptyList(),
    emergencyStatus: String? = null,
    emergencyStrings: EmergencyStrings = emergencyStringsFor("en-IN"),
    onEmergencyRequestHelp: () -> Unit = {},
    onEmergencyDialerOpened: (TrustedContactUi) -> Unit = {},
    onEmergencyCancel: () -> Unit = {}
) {
    val buttonColor by animateColorAsState(
        targetValue = when (state.voiceStatus) {
            VoiceStatus.RECORDING -> ListeningBlue
            VoiceStatus.PROCESSING -> WarmMuted
            VoiceStatus.PLAYING -> SageGreen
            VoiceStatus.IDLE, VoiceStatus.INTERRUPTED, VoiceStatus.ERROR -> Terracotta
        },
        label = "talk_button_color"
    )

    val pulseTransition = rememberInfiniteTransition(label = "mic_pulse")
    val pulseScale by pulseTransition.animateFloat(
        initialValue = 1f,
        targetValue = 1.07f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 750),
            repeatMode = RepeatMode.Reverse
        ),
        label = "pulse_scale"
    )
    val activeScale = if (state.voiceStatus == VoiceStatus.RECORDING) pulseScale else 1f

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 24.dp, vertical = 20.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Text(
            text = strings.greeting,
            style = MaterialTheme.typography.headlineLarge,
            textAlign = TextAlign.Center
        )

        if (state.isMockResponse) {
            Spacer(modifier = Modifier.height(6.dp))
            Text(
                text = strings.mockNotice,
                style = MaterialTheme.typography.labelLarge,
                color = WarmMuted
            )
        }

        // Unread voice message banner from son
        if (state.unreadCount > 0) {
            Spacer(modifier = Modifier.height(18.dp))
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .clickable { onOpenMessages() },
                shape = RoundedCornerShape(22.dp),
                colors = CardDefaults.cardColors(containerColor = SageSoft),
                border = BorderStroke(1.5.dp, SageGreen)
            ) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 20.dp, vertical = 18.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Box(
                        modifier = Modifier
                            .size(52.dp)
                            .background(SageGreen, CircleShape),
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(
                            imageVector = Icons.Rounded.Mail,
                            contentDescription = strings.navMessages,
                            tint = Color.White,
                            modifier = Modifier.size(28.dp)
                        )
                    }
                    Spacer(modifier = Modifier.width(16.dp))
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            text = strings.newMessageBannerTitle(state.unreadCount),
                            style = MaterialTheme.typography.titleMedium,
                            color = DeepEspresso
                        )
                        Text(
                            text = strings.newMessageBannerAction,
                            style = MaterialTheme.typography.bodyLarge,
                            color = SageGreen,
                            fontWeight = FontWeight.SemiBold
                        )
                    }
                }
            }
        }

        Spacer(modifier = Modifier.height(34.dp))

        val statusLabel = when (state.voiceStatus) {
            VoiceStatus.IDLE -> strings.tapToTalk
            VoiceStatus.RECORDING -> "${strings.listening}  •  ${strings.tapToStop}"
            VoiceStatus.PROCESSING -> strings.thinking
            VoiceStatus.PLAYING -> strings.speaking
            VoiceStatus.INTERRUPTED -> strings.interrupted
            VoiceStatus.ERROR -> strings.tapToTalk
        }
        // Extremely large primary voice button
        Box(
            modifier = Modifier
                .size(220.dp)
                .scale(activeScale)
                .background(buttonColor, CircleShape)
                .semantics {
                    role = Role.Button
                    contentDescription = statusLabel
                    stateDescription = statusLabel
                }
                .clickable(enabled = state.voiceStatus != VoiceStatus.PROCESSING) {
                    onTalkClick()
                },
            contentAlignment = Alignment.Center
        ) {
            when (state.voiceStatus) {
                VoiceStatus.PROCESSING -> CircularProgressIndicator(
                    color = Color.White,
                    strokeWidth = 6.dp,
                    modifier = Modifier.size(64.dp)
                )
                VoiceStatus.RECORDING -> Icon(
                    imageVector = Icons.Rounded.GraphicEq,
                    contentDescription = null,
                    tint = Color.White,
                    modifier = Modifier.size(92.dp)
                )
                VoiceStatus.PLAYING -> Icon(
                    imageVector = Icons.AutoMirrored.Rounded.VolumeUp,
                    contentDescription = null,
                    tint = Color.White,
                    modifier = Modifier.size(86.dp)
                )
                VoiceStatus.IDLE, VoiceStatus.INTERRUPTED, VoiceStatus.ERROR -> Icon(
                    imageVector = Icons.Rounded.Mic,
                    contentDescription = null,
                    tint = Color.White,
                    modifier = Modifier.size(92.dp)
                )
            }
        }

        Spacer(modifier = Modifier.height(22.dp))

        Text(
            text = statusLabel,
            style = MaterialTheme.typography.headlineMedium,
            textAlign = TextAlign.Center
        )

        if (state.voiceStatus == VoiceStatus.PLAYING) {
            Spacer(modifier = Modifier.height(16.dp))
            Button(
                onClick = onStopPlayback,
                colors = ButtonDefaults.buttonColors(containerColor = DeepEspresso),
                shape = RoundedCornerShape(18.dp),
                modifier = Modifier
                    .fillMaxWidth(0.75f)
                    .height(60.dp)
            ) {
                Icon(Icons.Rounded.Stop, contentDescription = null, modifier = Modifier.size(28.dp))
                Spacer(modifier = Modifier.width(10.dp))
                Text(strings.stopPlayback, fontSize = 20.sp, fontWeight = FontWeight.Bold)
            }
        }

        // Permission or error banner
        if (state.needsMicPermission) {
            Spacer(modifier = Modifier.height(20.dp))
            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(20.dp),
                colors = CardDefaults.cardColors(containerColor = TerracottaSoft)
            ) {
                Column(
                    modifier = Modifier.padding(20.dp),
                    horizontalAlignment = Alignment.CenterHorizontally
                ) {
                    Text(strings.permissionTitle, style = MaterialTheme.typography.titleLarge, textAlign = TextAlign.Center)
                    Spacer(modifier = Modifier.height(8.dp))
                    Text(strings.permissionBody, style = MaterialTheme.typography.bodyLarge, textAlign = TextAlign.Center)
                    Spacer(modifier = Modifier.height(14.dp))
                    Button(
                        onClick = onRequestPermission,
                        shape = RoundedCornerShape(16.dp),
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(56.dp)
                    ) {
                        Text(strings.permissionButton, fontSize = 19.sp, fontWeight = FontWeight.Bold)
                    }
                }
            }
        } else if (state.errorMessage != null) {
            Spacer(modifier = Modifier.height(20.dp))
            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(20.dp),
                colors = CardDefaults.cardColors(containerColor = ErrorSoft)
            ) {
                Text(
                    text = state.errorMessage,
                    style = MaterialTheme.typography.bodyLarge,
                    color = DeepEspresso,
                    textAlign = TextAlign.Center,
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(18.dp)
                )
            }
        }

        // Elderly-friendly local music playback controls
        if (musicPlayback.hasTrack || !musicPlayback.errorMessage.isNullOrBlank()) {
            Spacer(modifier = Modifier.height(20.dp))
            MusicPlayerCard(
                playback = musicPlayback,
                strings = musicStrings,
                onTogglePlayPause = onMusicTogglePlayPause,
                onPrevious = onMusicPrevious,
                onNext = onMusicNext,
                onStop = onMusicStop
            )
        }

        // Mother-facing travel discovery & explicit booking confirmation card
        if (travelState != null) {
            Spacer(modifier = Modifier.height(20.dp))
            TravelActionCard(
                travel = travelState,
                strings = travelStrings,
                onConfirm = onTravelConfirm,
                onReject = onTravelReject,
                onCancel = onTravelCancel
            )
        }

        // Mother-facing emergency assistance card (ACTION_DIAL only — never silently calls)
        if (emergencyContacts.isNotEmpty() || emergencyStatus != null) {
            Spacer(modifier = Modifier.height(20.dp))
            EmergencyAssistCard(
                strings = emergencyStrings,
                contacts = emergencyContacts,
                activeStatus = emergencyStatus,
                onRequestHelp = onEmergencyRequestHelp,
                onDialerOpened = onEmergencyDialerOpened,
                onCancel = onEmergencyCancel
            )
        }

        // Last conversation turn summary
        if (!state.lastReply.isNullOrBlank()) {
            Spacer(modifier = Modifier.height(24.dp))
            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(22.dp),
                colors = CardDefaults.cardColors(containerColor = WarmSurface),
                border = BorderStroke(1.dp, WarmBorder)
            ) {
                Column(modifier = Modifier.padding(20.dp)) {
                    if (!state.lastTranscript.isNullOrBlank()) {
                        Text(
                            text = strings.youSaid,
                            style = MaterialTheme.typography.labelLarge,
                            color = WarmMuted
                        )
                        Text(
                            text = state.lastTranscript,
                            style = MaterialTheme.typography.bodyLarge
                        )
                        Spacer(modifier = Modifier.height(14.dp))
                    }
                    Text(
                        text = strings.sakhieReply,
                        style = MaterialTheme.typography.labelLarge,
                        color = Terracotta
                    )
                    Text(
                        text = state.lastReply,
                        style = MaterialTheme.typography.titleMedium
                    )
                }
            }
        }
    }
}
