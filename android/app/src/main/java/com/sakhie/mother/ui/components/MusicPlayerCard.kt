package com.sakhie.mother.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Pause
import androidx.compose.material.icons.rounded.PlayArrow
import androidx.compose.material.icons.rounded.SkipNext
import androidx.compose.material.icons.rounded.SkipPrevious
import androidx.compose.material.icons.rounded.Stop
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilledIconButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButtonDefaults
import androidx.compose.material3.OutlinedIconButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.sakhie.mother.core.MusicStrings
import com.sakhie.mother.music.MusicPlaybackState
import com.sakhie.mother.ui.theme.DeepEspresso
import com.sakhie.mother.ui.theme.SageGreen
import com.sakhie.mother.ui.theme.WarmBorder
import com.sakhie.mother.ui.theme.WarmMuted
import com.sakhie.mother.ui.theme.WarmSurface

@Composable
fun MusicPlayerCard(
    playback: MusicPlaybackState,
    strings: MusicStrings,
    onTogglePlayPause: () -> Unit,
    onPrevious: () -> Unit,
    onNext: () -> Unit,
    onStop: () -> Unit,
    modifier: Modifier = Modifier
) {
    if (!playback.hasTrack && playback.errorMessage.isNullOrBlank()) return

    Card(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(22.dp),
        colors = CardDefaults.cardColors(containerColor = WarmSurface),
        border = BorderStroke(1.5.dp, WarmBorder)
    ) {
        Column(modifier = Modifier.padding(18.dp)) {
            if (!playback.errorMessage.isNullOrBlank()) {
                Text(
                    text = playback.errorMessage,
                    color = Color(0xFFA63A3A),
                    fontSize = 16.sp,
                    fontWeight = FontWeight.SemiBold
                )
            } else {
                Text(
                    text = if (playback.isPlaying) strings.nowPlaying else strings.paused,
                    color = SageGreen,
                    fontSize = 14.sp,
                    fontWeight = FontWeight.Bold
                )
                Spacer(modifier = Modifier.height(4.dp))
                Text(
                    text = playback.trackTitle ?: "",
                    color = DeepEspresso,
                    fontSize = 20.sp,
                    fontWeight = FontWeight.Bold,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
                Text(
                    text = playback.artist ?: strings.unknownArtist,
                    color = WarmMuted,
                    fontSize = 16.sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
                Spacer(modifier = Modifier.height(14.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceEvenly,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    OutlinedIconButton(onClick = onPrevious, modifier = Modifier.size(56.dp)) {
                        Icon(Icons.Rounded.SkipPrevious, contentDescription = strings.previous, modifier = Modifier.size(30.dp))
                    }
                    FilledIconButton(
                        onClick = onTogglePlayPause,
                        modifier = Modifier.size(68.dp),
                        colors = IconButtonDefaults.filledIconButtonColors(containerColor = SageGreen)
                    ) {
                        Icon(
                            if (playback.isPlaying) Icons.Rounded.Pause else Icons.Rounded.PlayArrow,
                            contentDescription = if (playback.isPlaying) strings.pause else strings.play,
                            tint = Color.White,
                            modifier = Modifier.size(36.dp)
                        )
                    }
                    OutlinedIconButton(onClick = onNext, modifier = Modifier.size(56.dp)) {
                        Icon(Icons.Rounded.SkipNext, contentDescription = strings.next, modifier = Modifier.size(30.dp))
                    }
                    OutlinedIconButton(onClick = onStop, modifier = Modifier.size(56.dp)) {
                        Icon(Icons.Rounded.Stop, contentDescription = strings.stop, modifier = Modifier.size(28.dp))
                    }
                }
            }
        }
    }
}
