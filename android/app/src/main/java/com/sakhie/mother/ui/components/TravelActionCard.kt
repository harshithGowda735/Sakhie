package com.sakhie.mother.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.sakhie.mother.core.TravelStrings
import com.sakhie.mother.ui.theme.DeepEspresso
import com.sakhie.mother.ui.theme.SageGreen
import com.sakhie.mother.ui.theme.WarmBorder
import com.sakhie.mother.ui.theme.WarmMuted
import com.sakhie.mother.ui.theme.WarmSurface

data class TravelCardState(
    val actionId: String,
    val pickup: String?,
    val destination: String,
    val fareText: String?,
    val status: String,
    val errorMessage: String? = null
)

@Composable
fun TravelActionCard(
    travel: TravelCardState,
    strings: TravelStrings,
    onConfirm: () -> Unit,
    onReject: () -> Unit,
    onCancel: () -> Unit,
    modifier: Modifier = Modifier
) {
    Card(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(22.dp),
        colors = CardDefaults.cardColors(containerColor = WarmSurface),
        border = BorderStroke(1.5.dp, WarmBorder)
    ) {
        Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(strings.title, fontSize = 18.sp, fontWeight = FontWeight.Bold, color = DeepEspresso)
            if (!travel.pickup.isNullOrBlank()) {
                Text("${strings.pickupLabel}: ${travel.pickup}", fontSize = 15.sp, color = WarmMuted)
            }
            Text("${strings.destinationLabel}: ${travel.destination}", fontSize = 17.sp, fontWeight = FontWeight.SemiBold, color = DeepEspresso)
            if (!travel.fareText.isNullOrBlank()) {
                Text("${strings.estimateLabel}: ${travel.fareText}", fontSize = 16.sp, color = SageGreen, fontWeight = FontWeight.Bold)
            }
            if (!travel.errorMessage.isNullOrBlank()) {
                Text(travel.errorMessage, fontSize = 14.sp, color = Color(0xFFA63A3A))
            }
            Spacer(modifier = Modifier.height(4.dp))
            if (travel.status == "awaiting_confirmation") {
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                    Button(
                        onClick = onConfirm,
                        colors = ButtonDefaults.buttonColors(containerColor = SageGreen),
                        modifier = Modifier.weight(1f).height(54.dp)
                    ) { Text(strings.confirmButton, fontSize = 16.sp, fontWeight = FontWeight.Bold) }
                    OutlinedButton(
                        onClick = onReject,
                        modifier = Modifier.weight(1f).height(54.dp)
                    ) { Text(strings.rejectButton, fontSize = 16.sp) }
                }
            } else if (travel.status != "cancelled" && travel.status != "failed") {
                OutlinedButton(
                    onClick = onCancel,
                    modifier = Modifier.fillMaxWidth().height(50.dp)
                ) { Text(strings.cancelButton, fontSize = 16.sp) }
            }
        }
    }
}
